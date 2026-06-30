from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from config import REPORT_DIR

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"
env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True, auto_reload=True)

SEVERITY_ORDER = ["critical", "error", "high", "warning", "medium", "low", "info"]
CATEGORY_LABELS = {
    "component": "Firmware Components",
    "credential": "Credentials & Passwords",
    "private_key": "Private Keys",
    "certificate": "Certificates",
    "ip_address": "IP Addresses",
    "url": "URLs",
    "config_file": "Sensitive Config Files",
    "binary_hardening": "Binary Hardening",
    "info": "Information",
}


def _build_fw_context(scan: dict, findings: list, artifact: dict,
                      firmware_info: dict, project_name: str) -> dict:
    by_category = {}
    by_tool = {}
    by_severity = {}
    for f in findings:
        by_category.setdefault(f.get("category", "info"), []).append(f)
        by_tool.setdefault(f.get("tool", "unknown"), []).append(f)
        by_severity.setdefault(f.get("severity", "info"), []).append(f)

    return dict(
        scan=scan,
        findings=findings,
        by_category=by_category,
        by_tool=by_tool,
        by_severity=by_severity,
        firmware_info=firmware_info,
        artifact=artifact,
        project_name=project_name,
        total=len(findings),
        category_labels=CATEGORY_LABELS,
        severity_order=SEVERITY_ORDER,
        critical_count=sum(len(by_severity.get(s, [])) for s in ["critical", "error"]),
        high_count=sum(len(by_severity.get(s, [])) for s in ["high", "warning"]),
        medium_count=sum(len(by_severity.get(s, [])) for s in ["medium"]),
        low_count=sum(len(by_severity.get(s, [])) for s in ["low", "info"]),
    )


def render_firmware_report(scan: dict, findings: list, artifact: dict,
                            firmware_info: dict, project_name: str) -> str:
    template = env.get_template("firmware_report.html")
    return template.render(**_build_fw_context(scan, findings, artifact, firmware_info, project_name))


def generate_firmware_report(scan_id: int, scan: dict, findings: list,
                              artifact: dict, firmware_info: dict, project_name: str):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    html = render_firmware_report(scan, findings, artifact, firmware_info, project_name)
    out = REPORT_DIR / f"firmware_scan_{scan_id}.html"
    out.write_text(html, encoding="utf-8")
