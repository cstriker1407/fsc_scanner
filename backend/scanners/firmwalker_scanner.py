import subprocess
import re
from pathlib import Path
from typing import List, Dict
from config import FIRMWALKER_PATHS, SCAN_TIMEOUT

SENSITIVE_PATTERNS = [
    (r"(?i)password\s*[=:]\s*\S+", "credential", "high", "Possible hardcoded password"),
    (r"(?i)passwd\s*[=:]\s*\S+", "credential", "high", "Possible hardcoded passwd"),
    (r"(?i)(secret|token|api_key|apikey)\s*[=:]\s*\S+", "credential", "high", "Possible hardcoded secret/token"),
    (r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----", "private_key", "critical", "Private key found"),
    (r"-----BEGIN CERTIFICATE-----", "certificate", "medium", "Certificate found"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "ip_address", "low", "IP address found"),
    (r"https?://[^\s\"']+", "url", "low", "URL found"),
    (r"(?i)(shadow|passwd|group|sudoers|ssh_host|authorized_keys)", "config_file", "high", "Sensitive config file"),
]

IGNORE_EXTENSIONS = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg",
                     ".mp3", ".mp4", ".so", ".o", ".a", ".lib"}


def _find_firmwalker() -> str | None:
    for p in FIRMWALKER_PATHS:
        if Path(p).exists():
            return p
    return None


def run_firmwalker(extract_dir: str, params: str = "") -> List[Dict]:
    findings = []
    if not extract_dir or not Path(extract_dir).exists():
        return findings

    firmwalker = _find_firmwalker()
    if firmwalker:
        findings.extend(_run_firmwalker_script(firmwalker, extract_dir))
    else:
        findings.extend(_run_builtin_scan(extract_dir))

    return findings


def _run_firmwalker_script(script_path: str, extract_dir: str) -> List[Dict]:
    findings = []
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as f:
            output_file = f.name

        result = subprocess.run(
            ["bash", script_path, extract_dir, output_file],
            capture_output=True, text=True, timeout=SCAN_TIMEOUT,
        )
        output = result.stdout + result.stderr
        if Path(output_file).exists():
            output += Path(output_file).read_text(encoding="utf-8", errors="replace")
            Path(output_file).unlink()

        findings.extend(_parse_firmwalker_output(output))
    except Exception as e:
        findings.extend(_run_builtin_scan(extract_dir))
    return findings


def _run_builtin_scan(extract_dir: str) -> List[Dict]:
    findings = []
    root = Path(extract_dir)
    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() in IGNORE_EXTENSIONS:
            continue
        if file_path.stat().st_size > 10 * 1024 * 1024:
            continue

        rel_path = str(file_path.relative_to(root))

        for pattern, category, severity, description in SENSITIVE_PATTERNS:
            if category == "config_file" and re.search(pattern, rel_path, re.IGNORECASE):
                findings.append({
                    "tool": "firmwalker", "category": category, "severity": severity,
                    "file_path": rel_path, "line_number": 0,
                    "content": f"{description}: {file_path.name}",
                    "raw_output": rel_path,
                })
                break

        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            for line_num, line in enumerate(content.splitlines(), 1):
                for pattern, category, severity, description in SENSITIVE_PATTERNS:
                    if category == "config_file":
                        continue
                    if re.search(pattern, line):
                        snippet = line.strip()[:200]
                        if category == "ip_address" and any(
                            x in snippet for x in ["127.0.0.1", "0.0.0.0", "255.255.255"]
                        ):
                            severity = "info"
                        findings.append({
                            "tool": "firmwalker", "category": category, "severity": severity,
                            "file_path": rel_path, "line_number": line_num,
                            "content": f"{description}: {snippet}",
                            "raw_output": line.strip()[:500],
                        })
        except Exception:
            pass

    return findings


def _parse_firmwalker_output(output: str) -> List[Dict]:
    findings = []
    current_category = "info"
    category_map = {
        "password": ("credential", "high"),
        "shadow": ("credential", "critical"),
        "ssh": ("credential", "high"),
        "ssl": ("certificate", "medium"),
        "certificate": ("certificate", "medium"),
        "private key": ("private_key", "critical"),
        "ip address": ("ip_address", "low"),
        "url": ("url", "low"),
    }
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for kw, (cat, sev) in category_map.items():
            if kw in line.lower():
                current_category = cat
                break
        if "/" in line or "\\" in line:
            findings.append({
                "tool": "firmwalker", "category": current_category, "severity": "medium",
                "file_path": line, "line_number": 0,
                "content": line, "raw_output": line,
            })
    return findings
