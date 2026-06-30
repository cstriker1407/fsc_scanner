import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
UPLOAD_DIR = DATA_DIR / "uploads"
REPORT_DIR = DATA_DIR / "reports"
RULES_DIR = DATA_DIR / "rules"
EXTRACT_DIR = DATA_DIR / "extracts"
DB_PATH = DATA_DIR / "fsc.db"

MAX_UPLOAD_SIZE = 512 * 1024 * 1024  # 512 MB
SCAN_TIMEOUT = 600  # seconds — general timeout for most tools
BINWALK_TIMEOUT = 120  # seconds — binwalk gets its own shorter timeout
LARGE_FW_THRESHOLD = 30 * 1024 * 1024    # 30 MB — skip binwalk extraction above this
BINWALK_SIG_LIMIT  = 50 * 1024 * 1024   # 50 MB — limit signature scan length for large files

MISRA_ADDON_PATHS = [
    "/usr/share/cppcheck/addons/misra.py",
    "/usr/local/share/cppcheck/addons/misra.py",
]

FIRMWALKER_PATHS = [
    "/opt/firmwalker/firmwalker.sh",
    "/usr/local/bin/firmwalker.sh",
]

DEFAULT_TOOL_PRESETS = [
    {
        "name": "cppcheck Default",
        "tool_type": "cppcheck",
        "parameters": "--enable=warning,style,performance --std=c99 --force",
        "description": "Standard cppcheck analysis for C99 code",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "cppcheck Strict",
        "tool_type": "cppcheck",
        "parameters": "--enable=all --std=c99 --force --inconclusive",
        "description": "Strict cppcheck with all checks enabled",
        "is_default": 0,
        "is_builtin": 1,
    },
    {
        "name": "binwalk Default",
        "tool_type": "binwalk",
        "parameters": "-e -M -r",
        "description": "Extract and recursively scan firmware",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "binwalk Signature Only",
        "tool_type": "binwalk",
        "parameters": "--signature",
        "description": "Signature scan only, no extraction",
        "is_default": 0,
        "is_builtin": 1,
    },
    {
        "name": "firmwalker Default",
        "tool_type": "firmwalker",
        "parameters": "",
        "description": "Default firmwalker sensitive data scan",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "flawfinder Default",
        "tool_type": "flawfinder",
        "parameters": "--minlevel=1 --csv",
        "description": "Scan for dangerous C/C++ function calls (level 1+)",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "flawfinder High Risk Only",
        "tool_type": "flawfinder",
        "parameters": "--minlevel=4 --csv",
        "description": "Only report high-risk dangerous functions (level 4+)",
        "is_default": 0,
        "is_builtin": 1,
    },
    {
        "name": "detect-secrets Default",
        "tool_type": "detect_secrets",
        "parameters": "",
        "description": "Scan for hardcoded secrets and credentials",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "checksec Default",
        "tool_type": "checksec",
        "parameters": "--output=json",
        "description": "Check ELF binary security hardening options",
        "is_default": 1,
        "is_builtin": 1,
    },
    {
        "name": "trufflehog Default",
        "tool_type": "trufflehog",
        "parameters": "--no-update",
        "description": "Scan for leaked credentials and secrets",
        "is_default": 1,
        "is_builtin": 1,
    },
]
