import subprocess
import re
from typing import List, Dict
from config import SCAN_TIMEOUT

_URL_RE = re.compile(r'https?://[^\s<>"\']{5,}|ftp://[^\s<>"\']{5,}')
_IP_RE = re.compile(r'\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b')
_CRED_RE = re.compile(
    r'(?i)(?:password|passwd|secret|token|api[_\-]?key|credential|private[_\s]key|auth[_\s]?key)\s*[=:]\s*\S{4,}'
)
_KEY_HEADERS = [
    'BEGIN PRIVATE KEY', 'BEGIN RSA PRIVATE KEY', 'BEGIN EC PRIVATE KEY',
    'BEGIN DSA PRIVATE KEY', 'BEGIN PGP PRIVATE KEY', 'BEGIN CERTIFICATE',
]
_SKIP_IPS = {'0.0.0.0', '127.0.0.1', '255.255.255.255', '224.0.0.0', '239.255.255.250'}


def run_strings(firmware_path: str) -> List[Dict]:
    try:
        result = subprocess.run(
            ['strings', '-n', '10', firmware_path],
            capture_output=True, text=True, timeout=SCAN_TIMEOUT, errors='replace',
        )
        lines = result.stdout.splitlines()
    except FileNotFoundError:
        return [_info(firmware_path, 'strings not found (install binutils)')]
    except subprocess.TimeoutExpired:
        return [_info(firmware_path, 'strings scan timed out')]
    except Exception as e:
        return [_info(firmware_path, f'strings error: {e}')]

    findings = []
    seen: set = set()

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Private key material
        for kh in _KEY_HEADERS:
            if kh in line:
                key = ('secret', line[:80])
                if key not in seen:
                    seen.add(key)
                    findings.append({
                        'tool': 'strings', 'category': 'secret', 'severity': 'critical',
                        'file_path': firmware_path, 'line_number': 0,
                        'content': f'私钥/证书: {line[:200]}', 'raw_output': line[:500],
                    })

        # Hardcoded credentials
        m = _CRED_RE.search(line)
        if m:
            key = ('cred', m.group(0)[:60])
            if key not in seen:
                seen.add(key)
                findings.append({
                    'tool': 'strings', 'category': 'credential', 'severity': 'warning',
                    'file_path': firmware_path, 'line_number': 0,
                    'content': line[:200], 'raw_output': line[:500],
                })

        # URLs — deduplicate by URL value
        for url in _URL_RE.findall(line):
            uk = ('url', url[:80])
            if uk not in seen:
                seen.add(uk)
                findings.append({
                    'tool': 'strings', 'category': 'url', 'severity': 'info',
                    'file_path': firmware_path, 'line_number': 0,
                    'content': url[:300], 'raw_output': line[:500],
                })

        # IP addresses (only when no URL on same line)
        if not _URL_RE.search(line):
            for ip in _IP_RE.findall(line):
                if ip not in _SKIP_IPS and not ip.startswith('255.') and not ip.startswith('0.'):
                    ik = ('ip', ip)
                    if ik not in seen:
                        seen.add(ik)
                        findings.append({
                            'tool': 'strings', 'category': 'ip_address', 'severity': 'info',
                            'file_path': firmware_path, 'line_number': 0,
                            'content': f'{ip}  ←  {line[:150]}', 'raw_output': line[:500],
                        })

    return findings


def _info(fp: str, msg: str) -> Dict:
    return {
        'tool': 'strings', 'category': 'info', 'severity': 'info',
        'file_path': fp, 'line_number': 0, 'content': msg, 'raw_output': '',
    }
