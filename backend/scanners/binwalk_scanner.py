import subprocess
import os
from pathlib import Path
from typing import List, Dict, Tuple
from config import EXTRACT_DIR, SCAN_TIMEOUT, BINWALK_TIMEOUT, LARGE_FW_THRESHOLD, BINWALK_SIG_LIMIT


def run_binwalk(firmware_path: str, params: str = "-e -M -r") -> Tuple[List[Dict], Dict, str]:
    """Run binwalk signature scan, then extraction if file is small enough.

    For files larger than LARGE_FW_THRESHOLD the signature scan is limited to the
    first BINWALK_SIG_LIMIT bytes (50 MB) — all meaningful headers appear at the
    start of a firmware image.  Extraction is always skipped for large files.
    """
    findings = []
    firmware_info = {}
    extract_dir = ""

    file_size = Path(firmware_path).stat().st_size if Path(firmware_path).exists() else 0
    large_file = file_size > LARGE_FW_THRESHOLD

    try:
        # Build signature scan command — apply --length limit for large files
        sig_cmd = ["binwalk", "--signature", "--term"]
        if large_file:
            sig_cmd += [f"--length={BINWALK_SIG_LIMIT}"]
        sig_cmd.append(firmware_path)

        sig_result = subprocess.run(
            sig_cmd, capture_output=True, text=True, timeout=BINWALK_TIMEOUT,
        )
        sig_output = sig_result.stdout
        firmware_info = _parse_firmware_info(firmware_path, sig_output)
        findings.extend(_parse_signature_output(sig_output))

        if large_file:
            findings.append({
                "tool": "binwalk", "category": "component", "severity": "info",
                "file_path": firmware_path, "line_number": 0,
                "content": (
                    f"Large file ({file_size // 1024 // 1024} MB) — "
                    f"signature scan limited to first {BINWALK_SIG_LIMIT // 1024 // 1024} MB; "
                    "extraction skipped"
                ),
                "raw_output": "",
            })
        else:
            # Extract only if small enough and params request it
            want_extract = "-e" in params or "--extract" in params
            if want_extract:
                fw_path = Path(firmware_path)
                artifact_extract = EXTRACT_DIR / "firmware" / fw_path.parent.name
                artifact_extract.mkdir(parents=True, exist_ok=True)
                extract_args = ["binwalk"] + params.split() + ["-C", str(artifact_extract), firmware_path]
                try:
                    subprocess.run(extract_args, capture_output=True, timeout=SCAN_TIMEOUT)
                    extract_dir = str(artifact_extract)
                except subprocess.TimeoutExpired:
                    findings.append({
                        "tool": "binwalk", "category": "component", "severity": "info",
                        "file_path": firmware_path, "line_number": 0,
                        "content": f"binwalk extraction timed out after {SCAN_TIMEOUT}s — signature results retained",
                        "raw_output": "",
                    })

    except FileNotFoundError:
        findings.append({
            "tool": "binwalk", "category": "component", "severity": "info",
            "file_path": "", "line_number": 0,
            "content": "binwalk not found in PATH", "raw_output": "",
        })
    except subprocess.TimeoutExpired:
        scanned_mb = (BINWALK_SIG_LIMIT if large_file else file_size) // 1024 // 1024
        findings.append({
            "tool": "binwalk", "category": "component", "severity": "info",
            "file_path": "", "line_number": 0,
            "content": (
                f"binwalk signature scan timed out after {BINWALK_TIMEOUT}s "
                f"(scanned up to {scanned_mb} MB)"
            ),
            "raw_output": "",
        })
    except Exception as e:
        findings.append({
            "tool": "binwalk", "category": "component", "severity": "info",
            "file_path": "", "line_number": 0,
            "content": f"binwalk error: {e}", "raw_output": "",
        })

    return findings, firmware_info, extract_dir


def _parse_firmware_info(firmware_path: str, sig_output: str) -> Dict:
    p = Path(firmware_path)
    info = {
        "filename": p.name,
        "size": p.stat().st_size if p.exists() else 0,
        "file_type": p.suffix.lstrip(".").upper() or "BIN",
        "components": [],
    }
    for line in sig_output.splitlines():
        line = line.strip()
        if line and not line.startswith("DECIMAL") and not line.startswith("-"):
            parts = line.split(None, 3)
            if len(parts) >= 3:
                info["components"].append(parts[-1] if len(parts) > 3 else line)
    return info


def _parse_signature_output(output: str) -> List[Dict]:
    findings = []
    header_passed = False
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("DECIMAL"):
            header_passed = True
            continue
        if line.startswith("-"):
            continue
        if not header_passed or not line:
            continue
        parts = line.split(None, 3)
        if len(parts) >= 3:
            try:
                offset = int(parts[0])
            except ValueError:
                continue
            description = parts[3] if len(parts) > 3 else parts[2]
            severity = "info"
            if any(k in description.lower() for k in ["executable", "elf", "kernel", "bootloader"]):
                severity = "medium"
            elif any(k in description.lower() for k in ["password", "private", "certificate", "key"]):
                severity = "high"
            findings.append({
                "tool": "binwalk", "category": "component", "severity": severity,
                "file_path": f"offset:{offset}", "line_number": 0,
                "content": description, "raw_output": line,
            })
    return findings
