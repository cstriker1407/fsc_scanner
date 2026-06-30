import asyncio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from database import get_db

router = APIRouter()


class ScanCreate(BaseModel):
    artifact_id: int


@router.post("", status_code=201)
async def start_code_scan(body: ScanCreate, request: Request, db=Depends(get_db)):
    async with db.execute(
        "SELECT ca.*, pv.project_id FROM code_artifacts ca JOIN project_versions pv ON ca.version_id=pv.id WHERE ca.id=?",
        (body.artifact_id,),
    ) as cur:
        artifact = await cur.fetchone()
    if not artifact:
        raise HTTPException(status_code=404, detail="Code artifact not found")

    project_id = artifact["project_id"]
    async with db.execute("SELECT * FROM projects WHERE id=?", (project_id,)) as cur:
        project = await cur.fetchone()

    misra_content = ""
    if project and project["misra_ruleset_id"]:
        async with db.execute("SELECT content FROM misra_rulesets WHERE id=?", (project["misra_ruleset_id"],)) as cur:
            r = await cur.fetchone()
            if r:
                misra_content = r["content"]

    cppcheck_params = "--enable=warning,style,performance --std=c99 --force"
    flawfinder_params = None
    detect_secrets_params = None

    if project and project["cppcheck_preset_id"]:
        async with db.execute("SELECT parameters FROM tool_presets WHERE id=?", (project["cppcheck_preset_id"],)) as cur:
            r = await cur.fetchone()
            if r:
                cppcheck_params = r["parameters"]

    if project and project["flawfinder_preset_id"]:
        async with db.execute("SELECT parameters FROM tool_presets WHERE id=?", (project["flawfinder_preset_id"],)) as cur:
            r = await cur.fetchone()
            flawfinder_params = r["parameters"] if r else "--minlevel=1 --csv"

    if project and project["detect_secrets_preset_id"]:
        async with db.execute("SELECT parameters FROM tool_presets WHERE id=?", (project["detect_secrets_preset_id"],)) as cur:
            r = await cur.fetchone()
            detect_secrets_params = r["parameters"] if r else ""

    cur2 = await db.execute(
        """INSERT INTO code_scans
           (artifact_id, version_id, project_id, status, misra_ruleset_snapshot,
            cppcheck_params_snapshot, flawfinder_params_snapshot, detect_secrets_params_snapshot)
           VALUES (?,?,?,'pending',?,?,?,?)""",
        (body.artifact_id, artifact["version_id"], project_id,
         misra_content, cppcheck_params, flawfinder_params or "", detect_secrets_params or ""),
    )
    scan_id = cur2.lastrowid
    await db.commit()

    executor = request.app.state.executor
    loop = asyncio.get_running_loop()
    from tasks.code_scan_task import run_code_scan
    loop.run_in_executor(executor, run_code_scan, scan_id, dict(artifact), misra_content,
                         cppcheck_params, flawfinder_params, detect_secrets_params)

    return {"id": scan_id}


@router.get("/{scan_id}/status")
async def get_code_scan_status(scan_id: int, db=Depends(get_db)):
    """Lightweight status poll — returns status + progress_log without all findings."""
    async with db.execute(
        "SELECT id, status, progress_log, total_findings, error_count, warning_count, style_count, "
        "performance_count, information_count, error_message, started_at, finished_at FROM code_scans WHERE id=?",
        (scan_id,),
    ) as cur:
        scan = await cur.fetchone()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return dict(scan)


@router.get("/{scan_id}")
async def get_code_scan(scan_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM code_scans WHERE id=?", (scan_id,)) as cur:
        scan = await cur.fetchone()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    result = dict(scan)

    async with db.execute(
        "SELECT * FROM code_findings WHERE scan_id=? ORDER BY severity, file_path, line_number",
        (scan_id,),
    ) as cur:
        result["findings"] = [dict(r) for r in await cur.fetchall()]
    return result


@router.get("/{scan_id}/report", response_class=HTMLResponse)
async def get_code_report(scan_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM code_scans WHERE id=?", (scan_id,)) as cur:
        scan = await cur.fetchone()
    if not scan or scan["status"] != "done":
        raise HTTPException(status_code=404, detail="Report not generated yet")

    async with db.execute("SELECT * FROM code_artifacts WHERE id=?", (scan["artifact_id"],)) as cur:
        artifact = await cur.fetchone()
    async with db.execute("SELECT name FROM projects WHERE id=?", (scan["project_id"],)) as cur:
        project = await cur.fetchone()
    async with db.execute("SELECT version_name FROM project_versions WHERE id=?", (scan["version_id"],)) as cur:
        version = await cur.fetchone()
    async with db.execute("SELECT * FROM code_artifacts WHERE version_id=?", (scan["version_id"],)) as cur:
        all_artifacts = [dict(r) for r in await cur.fetchall()]
    async with db.execute(
        "SELECT * FROM code_findings WHERE scan_id=? ORDER BY severity, file_path, line_number",
        (scan_id,),
    ) as cur:
        findings = [dict(r) for r in await cur.fetchall()]

    from reports.code_report import render_code_report
    html = render_code_report(
        dict(scan), findings, dict(artifact) if artifact else {},
        project["name"] if project else "",
        version["version_name"] if version else "",
        all_artifacts,
    )
    return HTMLResponse(content=html)


@router.get("")
async def list_code_scans(artifact_id: int, db=Depends(get_db)):
    async with db.execute(
        "SELECT * FROM code_scans WHERE artifact_id=? ORDER BY created_at DESC",
        (artifact_id,),
    ) as cur:
        rows = await cur.fetchall()
    return [dict(r) for r in rows]
