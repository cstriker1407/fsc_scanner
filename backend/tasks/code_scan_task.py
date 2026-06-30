import asyncio
import aiosqlite
from datetime import datetime
from pathlib import Path
from config import DB_PATH, EXTRACT_DIR
from scanners.cppcheck_scanner import run_cppcheck, run_misra
from scanners.flawfinder_scanner import run_flawfinder
from scanners.detect_secrets_scanner import run_detect_secrets
from reports.code_report import generate_code_report


def run_code_scan(scan_id: int, artifact: dict, misra_content: str,
                  cppcheck_params: str, flawfinder_params: str, detect_secrets_params: str):
    asyncio.run(_async_code_scan(
        scan_id, artifact, misra_content,
        cppcheck_params, flawfinder_params, detect_secrets_params,
    ))


async def _log(db, scan_id: int, msg: str):
    ts = datetime.utcnow().strftime("%H:%M:%S")
    await db.execute(
        "UPDATE code_scans SET progress_log = progress_log || ? WHERE id=?",
        (f"[{ts}] {msg}\n", scan_id),
    )
    await db.commit()


async def _async_code_scan(scan_id: int, artifact: dict, misra_content: str,
                            cppcheck_params: str, flawfinder_params: str,
                            detect_secrets_params: str):
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys=ON")

    try:
        await db.execute(
            "UPDATE code_scans SET status='running', started_at=?, progress_log='' WHERE id=?",
            (datetime.utcnow().isoformat(), scan_id),
        )
        await db.commit()

        version_id = artifact.get("version_id")
        extract_path = EXTRACT_DIR / "code" / str(version_id)
        source_path = str(extract_path) if extract_path.exists() else artifact.get("stored_path", "")

        await _log(db, scan_id, f"扫描目录: {source_path}")
        all_findings = []

        # --- cppcheck ---
        await _log(db, scan_id, "运行 cppcheck ...")
        cppcheck_findings = run_cppcheck(source_path, cppcheck_params)
        real_cpp = [f for f in cppcheck_findings if f.get("rule_id") not in ("tool_not_found", "timeout")]
        infra_cpp = [f for f in cppcheck_findings if f.get("rule_id") in ("tool_not_found", "timeout")]
        all_findings.extend(real_cpp)
        all_findings.extend(infra_cpp)
        await _log(db, scan_id, f"cppcheck 完成: {len(real_cpp)} 个发现")

        # --- MISRA (via cppcheck dump) ---
        if misra_content.strip():
            await _log(db, scan_id, "运行 MISRA C 检查 (cppcheck-misra) ...")
            misra_findings = run_misra(source_path, misra_content, cppcheck_params)
            real_misra = [f for f in misra_findings if f.get("rule_id") not in ("tool_not_found", "timeout", "error")]
            all_findings.extend(misra_findings)
            await _log(db, scan_id, f"MISRA 完成: {len(real_misra)} 个发现")

        # --- flawfinder ---
        if flawfinder_params is not None:
            await _log(db, scan_id, "运行 flawfinder ...")
            fw_findings = run_flawfinder(source_path, flawfinder_params or "--minlevel=1 --csv")
            real_fw = [f for f in fw_findings if f.get("rule_id") not in ("tool_not_found", "timeout")]
            all_findings.extend(fw_findings)
            if real_fw:
                await _log(db, scan_id, f"flawfinder 完成: {len(real_fw)} 个发现")
            else:
                await _log(db, scan_id, "flawfinder 完成 (0 个发现 或 工具未安装)")

        # --- detect-secrets ---
        if detect_secrets_params is not None:
            await _log(db, scan_id, "运行 detect-secrets ...")
            ds_findings = run_detect_secrets(source_path, detect_secrets_params or "")
            real_ds = [f for f in ds_findings if f.get("rule_id") not in ("tool_not_found", "timeout")]
            all_findings.extend(ds_findings)
            if real_ds:
                await _log(db, scan_id, f"detect-secrets 完成: {len(real_ds)} 个发现")
            else:
                await _log(db, scan_id, "detect-secrets 完成 (0 个发现 或 工具未安装)")

        severity_counts = {"error": 0, "warning": 0, "style": 0, "performance": 0, "information": 0}
        for f in all_findings:
            sev = f.get("severity", "information")
            if sev in severity_counts:
                severity_counts[sev] += 1
            else:
                severity_counts["information"] += 1

        await _log(db, scan_id, f"保存 {len(all_findings)} 条记录到数据库 ...")
        for f in all_findings:
            await db.execute(
                """INSERT INTO code_findings
                   (scan_id, tool, file_path, line_number, severity, rule_id, message, context)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (scan_id, f.get("tool", ""), f.get("file_path", ""),
                 f.get("line_number", 0), f.get("severity", "information"),
                 f.get("rule_id", ""), f.get("message", ""), f.get("context", "")),
            )

        await db.execute(
            """UPDATE code_scans SET
               status='done', finished_at=?,
               total_findings=?, error_count=?, warning_count=?,
               style_count=?, performance_count=?, information_count=?
               WHERE id=?""",
            (datetime.utcnow().isoformat(), len(all_findings),
             severity_counts["error"], severity_counts["warning"],
             severity_counts["style"], severity_counts["performance"],
             severity_counts["information"], scan_id),
        )
        await db.commit()
        await _log(db, scan_id, "生成 HTML 报告 ...")

        async with db.execute("SELECT * FROM code_scans WHERE id=?", (scan_id,)) as cur:
            scan = dict(await cur.fetchone())
        async with db.execute(
            "SELECT * FROM code_findings WHERE scan_id=? ORDER BY severity, file_path, line_number",
            (scan_id,),
        ) as cur:
            findings_rows = [dict(r) for r in await cur.fetchall()]

        async with db.execute(
            "SELECT ca.*, pv.project_id FROM code_artifacts ca JOIN project_versions pv ON ca.version_id=pv.id WHERE ca.id=?",
            (artifact["id"],),
        ) as cur:
            art_row = await cur.fetchone()

        project_name = ""
        if art_row:
            async with db.execute("SELECT name FROM projects WHERE id=?", (art_row["project_id"],)) as cur:
                pr = await cur.fetchone()
                project_name = pr["name"] if pr else ""

        generate_code_report(scan_id, scan, findings_rows, artifact, project_name)
        await _log(db, scan_id, "✓ 扫描完成")

    except Exception as e:
        await db.execute(
            "UPDATE code_scans SET status='failed', error_message=?, finished_at=? WHERE id=?",
            (str(e), datetime.utcnow().isoformat(), scan_id),
        )
        await db.commit()
        try:
            await _log(db, scan_id, f"✗ 扫描失败: {e}")
        except Exception:
            pass
    finally:
        await db.close()
