import subprocess
import json
from typing import List, Dict
from config import SCAN_TIMEOUT


def run_trufflehog(path: str, params: str = "--no-update") -> List[Dict]:
    findings = []
    args = ["trufflehog", "filesystem"] + params.split() + ["--json", path]

    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=SCAN_TIMEOUT)
        findings.extend(_parse_trufflehog_output(result.stdout))
    except FileNotFoundError:
        findings.append({
            "tool": "trufflehog", "category": "credential", "severity": "info",
            "file_path": "", "line_number": 0,
            "content": "trufflehog not found - install with: pip install trufflehog",
            "raw_output": "",
        })
    except subprocess.TimeoutExpired:
        findings.append({
            "tool": "trufflehog", "category": "credential", "severity": "info",
            "file_path": "", "line_number": 0,
            "content": f"trufflehog timed out after {SCAN_TIMEOUT}s", "raw_output": "",
        })
    return findings


def _parse_trufflehog_output(output: str) -> List[Dict]:
    findings = []
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
            detector = item.get("DetectorName", item.get("detector_name", "Unknown"))
            source = item.get("SourceMetadata", {})
            file_path = ""
            line_num = 0
            if "Data" in source:
                data = source["Data"]
                file_path = data.get("Filesystem", {}).get("file", "") or data.get("file", "")
                line_num = data.get("line", 0)

            verified = item.get("Verified", item.get("verified", False))
            severity = "error" if verified else "warning"

            findings.append({
                "tool": "trufflehog", "category": "credential", "severity": severity,
                "file_path": file_path, "line_number": line_num,
                "content": f"{'[VERIFIED] ' if verified else ''}Secret detected by {detector}",
                "raw_output": line[:500],
            })
        except json.JSONDecodeError:
            continue
    return findings
