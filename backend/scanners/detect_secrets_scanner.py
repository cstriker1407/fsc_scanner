import subprocess
import json
from typing import List, Dict
from config import SCAN_TIMEOUT

SECRET_SEVERITY = {
    "ArtifactoryDetector": "high",
    "AWSKeyDetector": "critical",
    "AzureStorageKeyDetector": "critical",
    "BasicAuthDetector": "high",
    "CloudantDetector": "high",
    "GitHubTokenDetector": "critical",
    "HexHighEntropyString": "medium",
    "IbmCloudIamDetector": "high",
    "IbmCosHmacDetector": "high",
    "JwtTokenDetector": "high",
    "KeywordDetector": "high",
    "MailchimpDetector": "high",
    "NpmDetector": "high",
    "PrivateKeyDetector": "critical",
    "SendGridDetector": "high",
    "SlackDetector": "high",
    "SoftlayerDetector": "high",
    "SquareOAuthDetector": "high",
    "StripeDetector": "high",
    "TwilioKeyDetector": "high",
}

_SEV_MAP = {"critical": "error", "high": "warning", "medium": "style", "low": "information"}


def run_detect_secrets(source_path: str, params: str = "") -> List[Dict]:
    findings = []
    extra = params.split() if params else []

    # detect-secrets scan does NOT support directory arguments — use --all-files with cwd instead
    for args in (
        ["detect-secrets", "scan", "--all-files"] + extra,
        ["python3", "-m", "detect_secrets", "scan", "--all-files"] + extra,
    ):
        try:
            result = subprocess.run(
                args, capture_output=True, text=True,
                timeout=SCAN_TIMEOUT, cwd=source_path,
            )
            if result.returncode == 0 and result.stdout.strip():
                findings.extend(_parse_output(result.stdout))
                return findings
            if result.returncode == 0:
                return findings  # ran OK, found nothing
        except FileNotFoundError:
            continue
        except subprocess.TimeoutExpired:
            findings.append({
                "tool": "detect_secrets", "file_path": "", "line_number": 0,
                "severity": "error", "rule_id": "timeout",
                "message": f"detect-secrets timed out after {SCAN_TIMEOUT}s", "context": "",
            })
            return findings

    findings.append({
        "tool": "detect_secrets", "file_path": "", "line_number": 0,
        "severity": "information", "rule_id": "tool_not_found",
        "message": "detect-secrets not found — install with: pip install detect-secrets",
        "context": "",
    })
    return findings


def _parse_output(json_text: str) -> List[Dict]:
    findings = []
    try:
        data = json.loads(json_text)
        for file_path, secrets in data.get("results", {}).items():
            for secret in secrets:
                secret_type = secret.get("type", "Unknown")
                severity = _SEV_MAP.get(SECRET_SEVERITY.get(secret_type, "medium"), "warning")
                findings.append({
                    "tool": "detect_secrets",
                    "file_path": file_path,
                    "line_number": secret.get("line_number", 0),
                    "severity": severity,
                    "rule_id": f"secret-{secret_type.lower().replace(' ', '_')}",
                    "message": f"Potential secret detected: {secret_type}",
                    "context": f"is_verified: {secret.get('is_verified', False)}",
                })
    except Exception:
        pass
    return findings
