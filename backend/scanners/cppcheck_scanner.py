import subprocess
import tempfile
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict
from config import MISRA_ADDON_PATHS, SCAN_TIMEOUT

# misra.py output format (cppcheck addon):
# /path/file.c:10: [MISRA 2012 Rule 14.4 required]: ...
# or: /path/file.c:10:0: style: [misra-c2012-14.4]: ...
_MISRA_LINE_RE = re.compile(
    r"^([^:]+):(\d+)(?::\d+)?:\s*(?:style|warning|error|information)?\s*:?\s*\[?(misra[^\]]*)\]?\s*:?\s*(.*)",
    re.IGNORECASE,
)
_MISRA_ALT_RE = re.compile(
    r"^([^:]+):(\d+)\s*:\s*\[?(?:MISRA[^\]]*Rule\s*[\d.]+[^\]]*)\]?\s*:?\s*(.*)",
    re.IGNORECASE,
)


def _find_misra_addon() -> str | None:
    for p in MISRA_ADDON_PATHS:
        if os.path.exists(p):
            return p
    try:
        result = subprocess.run(["find", "/usr", "-name", "misra.py", "-type", "f"],
                                capture_output=True, text=True, timeout=10)
        for line in result.stdout.splitlines():
            if "misra.py" in line:
                return line.strip()
    except Exception:
        pass
    return None


def run_cppcheck(source_path: str, params: str = "") -> List[Dict]:
    findings = []
    args = ["cppcheck", "--xml", "--xml-version=2"]
    if params:
        args.extend(params.split())
    args.append(source_path)

    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=SCAN_TIMEOUT)
        findings.extend(_parse_cppcheck_xml(result.stderr, "cppcheck"))
    except subprocess.TimeoutExpired:
        findings.append({
            "tool": "cppcheck", "file_path": "", "line_number": 0,
            "severity": "error", "rule_id": "timeout",
            "message": f"cppcheck timed out after {SCAN_TIMEOUT}s", "context": "",
        })
    except FileNotFoundError:
        findings.append({
            "tool": "cppcheck", "file_path": "", "line_number": 0,
            "severity": "information", "rule_id": "tool_not_found",
            "message": "cppcheck not found in PATH", "context": "",
        })
    return findings


def run_misra(source_path: str, ruleset_content: str, params: str = "") -> List[Dict]:
    findings = []
    if not ruleset_content.strip():
        return findings

    misra_py = _find_misra_addon()
    if not misra_py:
        return [{
            "tool": "cppcheck-misra", "file_path": "", "line_number": 0,
            "severity": "information", "rule_id": "tool_not_found",
            "message": "MISRA addon (misra.py) not found — cppcheck may not have addons installed", "context": "",
        }]

    with tempfile.NamedTemporaryFile(mode="w", suffix=".cfg", delete=False) as rf:
        rf.write(ruleset_content)
        rule_file = rf.name

    try:
        with tempfile.TemporaryDirectory() as dump_dir:
            # Step 1: generate .dump files
            dump_args = ["cppcheck", "--dump", f"--output-file={os.path.join(dump_dir, 'out.txt')}"]
            if params:
                extra = [p for p in params.split() if not p.startswith("--xml")]
                dump_args.extend(extra)
            dump_args.append(source_path)
            subprocess.run(dump_args, capture_output=True, timeout=SCAN_TIMEOUT)

            # Find dump files (cppcheck writes .dump next to source files)
            dump_files = list(Path(source_path if Path(source_path).is_dir() else Path(source_path).parent).rglob("*.dump"))
            if not dump_files:
                dump_files = list(Path(dump_dir).rglob("*.dump"))

            for dump_file in dump_files:
                try:
                    misra_result = subprocess.run(
                        ["python3", misra_py, f"--rule-text={rule_file}", str(dump_file)],
                        capture_output=True, text=True, timeout=120,
                    )
                    findings.extend(_parse_misra_output(misra_result.stdout + misra_result.stderr))
                except Exception:
                    pass

            # Clean up .dump files left in source tree
            for dump_file in Path(source_path if Path(source_path).is_dir() else Path(source_path).parent).rglob("*.dump"):
                try:
                    dump_file.unlink()
                except Exception:
                    pass

    except subprocess.TimeoutExpired:
        findings.append({
            "tool": "cppcheck-misra", "file_path": "", "line_number": 0,
            "severity": "error", "rule_id": "timeout",
            "message": "MISRA check timed out", "context": "",
        })
    except Exception as e:
        findings.append({
            "tool": "cppcheck-misra", "file_path": "", "line_number": 0,
            "severity": "information", "rule_id": "error",
            "message": f"MISRA check error: {e}", "context": "",
        })
    finally:
        try:
            os.unlink(rule_file)
        except Exception:
            pass

    return findings


def _parse_cppcheck_xml(xml_text: str, tool: str) -> List[Dict]:
    findings = []
    try:
        root = ET.fromstring(xml_text)
        for error in root.iter("error"):
            severity = error.get("severity", "information")
            severity_map = {"error": "error", "warning": "warning", "style": "style",
                            "performance": "performance", "information": "information",
                            "portability": "information"}
            severity = severity_map.get(severity, "information")

            rule_id = error.get("id", "")
            message = error.get("msg", error.get("verbose", ""))
            location = error.find("location")
            file_path = location.get("file", "") if location is not None else ""
            line_number = int(location.get("line", 0)) if location is not None else 0

            findings.append({
                "tool": tool, "file_path": file_path, "line_number": line_number,
                "severity": severity, "rule_id": rule_id, "message": message, "context": "",
            })
    except ET.ParseError:
        pass
    return findings


def _parse_misra_output(text: str) -> List[Dict]:
    findings = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("Checking") or line.startswith("cppcheck"):
            continue

        # Primary pattern: file:line:col: style: [misra-c2012-X.Y]: message
        m = _MISRA_LINE_RE.match(line)
        if m:
            file_path = m.group(1).strip()
            try:
                line_num = int(m.group(2))
            except ValueError:
                line_num = 0
            rule_id = m.group(3).strip() if m.group(3) else "misra"
            message = m.group(4).strip()
            if message:
                findings.append({
                    "tool": "cppcheck-misra", "file_path": file_path, "line_number": line_num,
                    "severity": "warning", "rule_id": rule_id, "message": message, "context": "",
                })
            continue

        # Alternate pattern: file:line: [MISRA C 2012 Rule X.Y ...]: message
        m2 = _MISRA_ALT_RE.match(line)
        if m2:
            file_path = m2.group(1).strip()
            try:
                line_num = int(m2.group(2))
            except ValueError:
                line_num = 0
            message = m2.group(3).strip()
            # Extract rule ID from full line
            rule_match = re.search(r"Rule\s+([\d.]+)", line, re.IGNORECASE)
            rule_id = f"misra-c2012-{rule_match.group(1)}" if rule_match else "misra"
            if message:
                findings.append({
                    "tool": "cppcheck-misra", "file_path": file_path, "line_number": line_num,
                    "severity": "warning", "rule_id": rule_id, "message": message, "context": "",
                })

    return findings
