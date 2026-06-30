from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from config import REPORT_DIR

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"
env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True, auto_reload=True)

SEVERITY_ORDER = ["error", "warning", "style", "performance", "information"]


def _build_context(scan: dict, findings: list, artifact: dict, project_name: str,
                   version_name: str = "", all_artifacts: list = None) -> dict:
    by_severity = {}
    by_tool = {}
    for f in findings:
        sev = f.get("severity", "information")
        by_severity.setdefault(sev, []).append(f)
        by_tool.setdefault(f.get("tool", "unknown"), []).append(f)

    sorted_findings = []
    for sev in SEVERITY_ORDER:
        sorted_findings.extend(by_severity.get(sev, []))

    counts = {sev: len(by_severity.get(sev, [])) for sev in SEVERITY_ORDER}
    return dict(
        scan=scan,
        findings=sorted_findings,
        by_severity=by_severity,
        by_tool=by_tool,
        artifact=artifact,
        all_artifacts=all_artifacts if all_artifacts is not None else ([artifact] if artifact else []),
        project_name=project_name,
        version_name=version_name,
        severity_order=SEVERITY_ORDER,
        total=len(findings),
        counts=counts,
    )


def render_code_report(scan: dict, findings: list, artifact: dict, project_name: str,
                       version_name: str = "", all_artifacts: list = None) -> str:
    template = env.get_template("code_report.html")
    return template.render(**_build_context(scan, findings, artifact, project_name, version_name, all_artifacts))


def generate_code_report(scan_id: int, scan: dict, findings: list, artifact: dict, project_name: str):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    html = render_code_report(scan, findings, artifact, project_name)
    out = REPORT_DIR / f"code_scan_{scan_id}.html"
    out.write_text(html, encoding="utf-8")
