import subprocess
import json
from typing import List, Dict
from config import SCAN_TIMEOUT


def run_checksec(firmware_path: str, params: str = "--output=json") -> List[Dict]:
    findings = []
    args = ["checksec"] + params.split() + [f"--file={firmware_path}"]

    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=60)
        findings.extend(_parse_checksec_output(result.stdout or result.stderr, firmware_path))
    except FileNotFoundError:
        try:
            result = subprocess.run(
                ["python3", "-m", "checksec", "--file", firmware_path, "--json"],
                capture_output=True, text=True, timeout=60,
            )
            findings.extend(_parse_checksec_output(result.stdout, firmware_path))
        except FileNotFoundError:
            findings.append({
                "tool": "checksec", "category": "binary_hardening", "severity": "info",
                "file_path": firmware_path, "line_number": 0,
                "content": "checksec not found - install with: pip install checksec",
                "raw_output": "",
            })
    except subprocess.TimeoutExpired:
        findings.append({
            "tool": "checksec", "category": "binary_hardening", "severity": "info",
            "file_path": firmware_path, "line_number": 0,
            "content": "checksec timed out", "raw_output": "",
        })
    return findings


def _parse_checksec_output(output: str, firmware_path: str) -> List[Dict]:
    findings = []
    try:
        data = json.loads(output)
        if isinstance(data, dict):
            for filepath, props in data.items():
                findings.extend(_evaluate_binary_props(filepath or firmware_path, props))
    except json.JSONDecodeError:
        findings.extend(_parse_checksec_text(output, firmware_path))
    return findings


def _evaluate_binary_props(filepath: str, props: Dict) -> List[Dict]:
    findings = []
    checks = [
        ("nx", "NX (Non-Executable Stack)", "critical"),
        ("pie", "PIE (Position Independent Executable)", "high"),
        ("canary", "Stack Canary", "high"),
        ("relro", "RELRO (Read-Only Relocations)", "medium"),
        ("fortify_source", "FORTIFY_SOURCE", "medium"),
        ("stripped", "Debug Symbols Stripped", "low"),
    ]
    for key, name, risk_level in checks:
        value = props.get(key, "")
        enabled = str(value).lower() not in ("no", "none", "false", "0", "disabled", "partial")
        if not enabled:
            findings.append({
                "tool": "checksec", "category": "binary_hardening",
                "severity": risk_level if risk_level != "critical" else "error",
                "file_path": filepath, "line_number": 0,
                "content": f"Security mitigation DISABLED: {name} = {value}",
                "raw_output": json.dumps(props),
            })
        else:
            findings.append({
                "tool": "checksec", "category": "binary_hardening", "severity": "info",
                "file_path": filepath, "line_number": 0,
                "content": f"Security mitigation ENABLED: {name} = {value}",
                "raw_output": json.dumps(props),
            })
    return findings


def _parse_checksec_text(output: str, firmware_path: str) -> List[Dict]:
    findings = []
    import re
    checks_map = {
        r"NX\s+(enabled|disabled)": ("NX (Non-Executable Stack)", "critical"),
        r"PIE\s+(enabled|disabled|pie)": ("PIE", "high"),
        r"Canary\s+(found|not found)": ("Stack Canary", "high"),
        r"RELRO\s+(\w+\s*RELRO|No RELRO)": ("RELRO", "medium"),
    }
    for pattern, (name, risk) in checks_map.items():
        m = re.search(pattern, output, re.IGNORECASE)
        if m:
            value = m.group(1)
            disabled = any(x in value.lower() for x in ["disabled", "not found", "no "])
            findings.append({
                "tool": "checksec", "category": "binary_hardening",
                "severity": "error" if disabled and risk == "critical" else ("warning" if disabled else "info"),
                "file_path": firmware_path, "line_number": 0,
                "content": f"{name}: {value}",
                "raw_output": output[:500],
            })
    if not findings:
        findings.append({
            "tool": "checksec", "category": "binary_hardening", "severity": "info",
            "file_path": firmware_path, "line_number": 0,
            "content": output.strip()[:500] or "checksec produced no output",
            "raw_output": output[:1000],
        })
    return findings
