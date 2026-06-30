import subprocess
import csv
import io
from typing import List, Dict
from config import SCAN_TIMEOUT

LEVEL_SEVERITY = {
    "0": "information", "1": "information", "2": "style",
    "3": "warning", "4": "warning", "5": "error",
}


def run_flawfinder(source_path: str, params: str = "--minlevel=1 --csv") -> List[Dict]:
    findings = []
    cmd_params = params.split()

    # Try CLI binary first, fall back to python -m
    for args in (
        ["flawfinder"] + cmd_params + [source_path],
        ["python3", "-m", "flawfinder"] + cmd_params + [source_path],
    ):
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=SCAN_TIMEOUT)
            parsed = _parse_flawfinder_csv(result.stdout)
            if parsed or result.returncode == 0:
                findings.extend(parsed)
                return findings
        except FileNotFoundError:
            continue
        except subprocess.TimeoutExpired:
            findings.append({
                "tool": "flawfinder", "file_path": "", "line_number": 0,
                "severity": "error", "rule_id": "timeout",
                "message": f"flawfinder timed out after {SCAN_TIMEOUT}s", "context": "",
            })
            return findings

    findings.append({
        "tool": "flawfinder", "file_path": "", "line_number": 0,
        "severity": "information", "rule_id": "tool_not_found",
        "message": "flawfinder not found — install with: pip install flawfinder",
        "context": "",
    })
    return findings


def _parse_flawfinder_csv(csv_text: str) -> List[Dict]:
    findings = []
    try:
        reader = csv.DictReader(io.StringIO(csv_text))
        for row in reader:
            # Normalize keys to lowercase — flawfinder 2.x uses capitalized headers
            r = {k.lower(): v for k, v in row.items()}
            level = r.get("level", "1")
            severity = LEVEL_SEVERITY.get(level, "warning")
            # "warning" column contains the actual finding message
            msg = r.get("warning", r.get("defaultwarning", ""))
            findings.append({
                "tool": "flawfinder",
                "file_path": r.get("file", r.get("filename", "")),
                "line_number": int(r.get("line", 0) or 0),
                "severity": severity,
                "rule_id": f"flawfinder-level{level}",
                "message": f"[Level {level}] {msg}",
                "context": r.get("context", ""),
            })
    except Exception:
        pass
    return findings
