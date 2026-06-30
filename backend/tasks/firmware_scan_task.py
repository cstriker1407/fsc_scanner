import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

import aiosqlite

from config import DB_PATH, EXTRACT_DIR, LARGE_FW_THRESHOLD
from scanners.binwalk_scanner import run_binwalk
from scanners.checksec_scanner import run_checksec
from scanners.converters import HEX_EXTENSIONS, SREC_EXTENSIONS, convert_to_bin
from scanners.firmwalker_scanner import run_firmwalker
from scanners.readelf_scanner import run_readelf
from scanners.strings_scanner import run_strings
from scanners.trufflehog_scanner import run_trufflehog
from reports.firmware_report import generate_firmware_report

# File types that carry ELF structure (checksec + readelf apply)
_ELF_TYPES = {'elf', 'axf'}
# File types that need conversion to raw bin before scanning
_CONVERT_TYPES = HEX_EXTENSIONS | SREC_EXTENSIONS  # sets of dot-prefixed extensions


def run_firmware_scan(scan_id: int, artifact: dict, binwalk_params: str,
                      firmwalker_params: str, checksec_params: str, trufflehog_params: str):
    asyncio.run(_async_firmware_scan(
        scan_id, artifact, binwalk_params, firmwalker_params, checksec_params, trufflehog_params,
    ))


async def _log(db, scan_id: int, msg: str):
    ts = datetime.utcnow().strftime("%H:%M:%S")
    await db.execute(
        "UPDATE firmware_scans SET progress_log = progress_log || ? WHERE id=?",
        (f"[{ts}] {msg}\n", scan_id),
    )
    await db.commit()


async def _async_firmware_scan(scan_id: int, artifact: dict, binwalk_params: str,
                                firmwalker_params: str, checksec_params: str, trufflehog_params: str):
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys=ON")

    converted_bin: str | None = None  # temp file to clean up

    try:
        await db.execute(
            "UPDATE firmware_scans SET status='running', started_at=?, progress_log='' WHERE id=?",
            (datetime.utcnow().isoformat(), scan_id),
        )
        await db.commit()

        firmware_path = artifact.get("stored_path", "")
        file_type = artifact.get("file_type", "bin")   # elf / axf / hex / srec / bin
        file_ext = Path(firmware_path).suffix.lower()
        file_size = Path(firmware_path).stat().st_size if Path(firmware_path).exists() else 0
        size_mb = file_size / 1024 / 1024

        is_elf = file_type in _ELF_TYPES
        needs_convert = file_ext in _CONVERT_TYPES

        await _log(db, scan_id, f"固件: {Path(firmware_path).name} ({size_mb:.1f} MB, {file_type.upper()})")

        all_findings = []
        firmware_info = {}
        extract_dir = ""

        # ── Step 0: Convert HEX/SREC to raw BIN ─────────────────────────────
        scan_path = firmware_path  # the path actually passed to scanners
        if needs_convert:
            await _log(db, scan_id, f"转换 {file_type.upper()} → BIN (使用 objcopy) ...")
            converted_bin = convert_to_bin(firmware_path)
            if converted_bin:
                conv_size = Path(converted_bin).stat().st_size / 1024 / 1024
                await _log(db, scan_id, f"转换成功: {conv_size:.1f} MB 原始 BIN")
                scan_path = converted_bin
            else:
                await _log(db, scan_id, "转换失败，使用原始文件扫描")

        # ── Step 1: checksec (ELF only — reads headers, very fast) ──────────
        if is_elf and checksec_params is not None:
            await _log(db, scan_id, "运行 checksec (二进制安全加固检查) ...")
            cs_findings = run_checksec(firmware_path, checksec_params or "--output=json")
            real = [f for f in cs_findings if "not found" not in f.get("content", "").lower()]
            all_findings.extend(cs_findings)
            await _log(db, scan_id, f"checksec 完成: {len(real)} 项结果")

        # ── Step 2: readelf (ELF only — arch info + debug + dangerous funcs) ─
        if is_elf:
            await _log(db, scan_id, "运行 readelf (ELF 结构分析) ...")
            re_findings = run_readelf(firmware_path)
            all_findings.extend(re_findings)
            await _log(db, scan_id, f"readelf 完成: {len(re_findings)} 条记录")

        # ── Step 3: strings (all types — find credentials, IPs, URLs) ────────
        await _log(db, scan_id, "运行 strings (字符串提取与凭据检测) ...")
        st_findings = run_strings(scan_path)
        creds = [f for f in st_findings if f.get("severity") in ("critical", "warning")]
        all_findings.extend(st_findings)
        await _log(db, scan_id, f"strings 完成: {len(st_findings)} 条 (其中 {len(creds)} 条凭据/密钥)")

        # ── Step 4: binwalk signature scan + conditional extraction ──────────
        # For HEX/SREC (MCU firmware), skip extraction — no filesystem to unpack
        # For large files (>30MB), skip extraction regardless
        if needs_convert:
            bw_params_effective = "--signature"  # sig only for MCU hex/srec
            await _log(db, scan_id, "运行 binwalk 签名扫描 (HEX/SREC 跳过提取) ...")
        elif file_size > LARGE_FW_THRESHOLD:
            bw_params_effective = "--signature"
            await _log(db, scan_id, f"运行 binwalk 签名扫描 (文件 {size_mb:.0f}MB > 30MB，跳过提取) ...")
        else:
            bw_params_effective = binwalk_params
            await _log(db, scan_id, "运行 binwalk 签名扫描 + 固件提取 ...")

        bw_findings, firmware_info, extract_dir = run_binwalk(scan_path, bw_params_effective)
        real_bw = [f for f in bw_findings if "not found" not in f.get("content", "").lower()]
        all_findings.extend(bw_findings)
        await _log(db, scan_id,
                   f"binwalk 完成: {len(real_bw)} 个组件" +
                   (f" | 提取: {extract_dir}" if extract_dir else ""))

        # ── Step 5: firmwalker (on extracted filesystem only) ─────────────────
        if extract_dir:
            await _log(db, scan_id, "运行 firmwalker (敏感数据扫描) ...")
            fw_findings = run_firmwalker(extract_dir, firmwalker_params)
            all_findings.extend(fw_findings)
            await _log(db, scan_id, f"firmwalker 完成: {len(fw_findings)} 个发现")
        else:
            await _log(db, scan_id, "firmwalker 跳过 (无提取目录)")

        # ── Step 6: trufflehog (on extracted filesystem only) ─────────────────
        if extract_dir and trufflehog_params is not None:
            await _log(db, scan_id, "运行 trufflehog (凭据泄露扫描) ...")
            th_findings = run_trufflehog(extract_dir, trufflehog_params or "--no-update")
            real_th = [f for f in th_findings
                       if f.get("category") != "info" or "not found" not in f.get("content", "").lower()]
            all_findings.extend(th_findings)
            await _log(db, scan_id,
                       f"trufflehog 完成: {len(real_th)} 个发现" if real_th else "trufflehog 完成 (0 发现或未安装)")

        # ── Save findings ──────────────────────────────────────────────────────
        await _log(db, scan_id, f"保存 {len(all_findings)} 条记录 ...")
        for f in all_findings:
            await db.execute(
                """INSERT INTO firmware_findings
                   (scan_id, tool, category, severity, file_path, line_number, content, raw_output)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (scan_id, f.get("tool", ""), f.get("category", "info"),
                 f.get("severity", "info"), f.get("file_path", ""),
                 f.get("line_number", 0), f.get("content", ""), f.get("raw_output", "")),
            )

        await db.execute(
            """UPDATE firmware_scans SET
               status='done', finished_at=?,
               total_findings=?, firmware_info=?
               WHERE id=?""",
            (datetime.utcnow().isoformat(), len(all_findings),
             json.dumps(firmware_info), scan_id),
        )
        await db.commit()
        await _log(db, scan_id, "生成 HTML 报告 ...")

        async with db.execute("SELECT * FROM firmware_scans WHERE id=?", (scan_id,)) as cur:
            scan = dict(await cur.fetchone())
        async with db.execute(
            "SELECT * FROM firmware_findings WHERE scan_id=? ORDER BY severity, tool, category",
            (scan_id,),
        ) as cur:
            findings_rows = [dict(r) for r in await cur.fetchall()]

        async with db.execute(
            "SELECT fa.*, pv.project_id FROM firmware_artifacts fa "
            "JOIN project_versions pv ON fa.version_id=pv.id WHERE fa.id=?",
            (artifact["id"],),
        ) as cur:
            art_row = await cur.fetchone()
        project_name = ""
        if art_row:
            async with db.execute("SELECT name FROM projects WHERE id=?", (art_row["project_id"],)) as cur:
                pr = await cur.fetchone()
                project_name = pr["name"] if pr else ""

        generate_firmware_report(scan_id, scan, findings_rows, artifact, firmware_info, project_name)
        await _log(db, scan_id, "✓ 扫描完成")

    except Exception as e:
        await db.execute(
            "UPDATE firmware_scans SET status='failed', error_message=?, finished_at=? WHERE id=?",
            (str(e), datetime.utcnow().isoformat(), scan_id),
        )
        await db.commit()
        try:
            await _log(db, scan_id, f"✗ 扫描失败: {e}")
        except Exception:
            pass
    finally:
        await db.close()
        # Clean up temporary converted BIN file
        if converted_bin:
            try:
                os.unlink(converted_bin)
            except Exception:
                pass
