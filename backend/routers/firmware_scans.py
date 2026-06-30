import asyncio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from database import get_db

router = APIRouter()


class FirmwareScanCreate(BaseModel):
    artifact_id: int


@router.post("", status_code=201)
async def start_firmware_scan(body: FirmwareScanCreate, request: Request, db=Depends(get_db)):
    async with db.execute(
        "SELECT fa.*, pv.project_id FROM firmware_artifacts fa JOIN project_versions pv ON fa.version_id=pv.id WHERE fa.id=?",
        (body.artifact_id,),
    ) as cur:
        artifact = await cur.fetchone()
    if not artifact:
        raise HTTPException(status_code=404, detail="Firmware artifact not found")

    project_id = artifact["project_id"]
    async with db.execute("SELECT * FROM projects WHERE id=?", (project_id,)) as cur:
        project = await cur.fetchone()

    binwalk_params = "-e -M -r"
    firmwalker_params = ""
    checksec_params = "--output=json"
    trufflehog_params = "--no-update"

    if project:
        for pid_field, default_val, target_var in [
            ("binwalk_preset_id", "-e -M -r", "binwalk_params"),
            ("firmwalker_preset_id", "", "firmwalker_params"),
            ("checksec_preset_id", "--output=json", "checksec_params"),
            ("trufflehog_preset_id", "--no-update", "trufflehog_params"),
        ]:
            pid = project[pid_field] if project[pid_field] else None
            if pid:
                async with db.execute("SELECT parameters FROM tool_presets WHERE id=?", (pid,)) as cur:
                    r = await cur.fetchone()
                    if r:
                        val = r["parameters"]
                        if target_var == "binwalk_params":
                            binwalk_params = val
                        elif target_var == "firmwalker_params":
                            firmwalker_params = val
                        elif target_var == "checksec_params":
                            checksec_params = val
                        elif target_var == "trufflehog_params":
                            trufflehog_params = val

    cur2 = await db.execute(
        """INSERT INTO firmware_scans
           (artifact_id, version_id, project_id, status,
            binwalk_params_snapshot, firmwalker_params_snapshot,
            checksec_params_snapshot, trufflehog_params_snapshot)
           VALUES (?,?,?,'pending',?,?,?,?)""",
        (body.artifact_id, artifact["version_id"], project_id,
         binwalk_params, firmwalker_params, checksec_params, trufflehog_params),
    )
    scan_id = cur2.lastrowid
    await db.commit()

    executor = request.app.state.executor
    loop = asyncio.get_running_loop()
    from tasks.firmware_scan_task import run_firmware_scan
    loop.run_in_executor(
        executor, run_firmware_scan, scan_id, dict(artifact),
        binwalk_params, firmwalker_params, checksec_params, trufflehog_params,
    )
    return {"id": scan_id}


@router.get("/{scan_id}/status")
async def get_firmware_scan_status(scan_id: int, db=Depends(get_db)):
    """Lightweight status poll — returns status + progress_log without all findings."""
    async with db.execute(
        "SELECT id, status, progress_log, total_findings, error_message, started_at, finished_at FROM firmware_scans WHERE id=?",
        (scan_id,),
    ) as cur:
        scan = await cur.fetchone()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return dict(scan)


@router.get("/{scan_id}")
async def get_firmware_scan(scan_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM firmware_scans WHERE id=?", (scan_id,)) as cur:
        scan = await cur.fetchone()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    result = dict(scan)

    async with db.execute(
        "SELECT * FROM firmware_findings WHERE scan_id=? ORDER BY severity, tool, category",
        (scan_id,),
    ) as cur:
        result["findings"] = [dict(r) for r in await cur.fetchall()]
    return result


@router.get("/{scan_id}/report", response_class=HTMLResponse)
async def get_firmware_report(scan_id: int, db=Depends(get_db)):
    import json as _json
    async with db.execute("SELECT * FROM firmware_scans WHERE id=?", (scan_id,)) as cur:
        scan = await cur.fetchone()
    if not scan or scan["status"] != "done":
        raise HTTPException(status_code=404, detail="Report not generated yet")

    async with db.execute("SELECT * FROM firmware_artifacts WHERE id=?", (scan["artifact_id"],)) as cur:
        artifact = await cur.fetchone()
    async with db.execute("SELECT name FROM projects WHERE id=?", (scan["project_id"],)) as cur:
        project = await cur.fetchone()
    async with db.execute(
        "SELECT * FROM firmware_findings WHERE scan_id=? ORDER BY severity, tool, category",
        (scan_id,),
    ) as cur:
        findings = [dict(r) for r in await cur.fetchall()]

    firmware_info = _json.loads(scan["firmware_info"] or "{}")
    from reports.firmware_report import render_firmware_report
    html = render_firmware_report(
        dict(scan), findings, dict(artifact) if artifact else {},
        firmware_info, project["name"] if project else "",
    )
    return HTMLResponse(content=html)


@router.get("")
async def list_firmware_scans(artifact_id: int, db=Depends(get_db)):
    async with db.execute(
        "SELECT * FROM firmware_scans WHERE artifact_id=? ORDER BY created_at DESC",
        (artifact_id,),
    ) as cur:
        rows = await cur.fetchall()
    return [dict(r) for r in rows]
