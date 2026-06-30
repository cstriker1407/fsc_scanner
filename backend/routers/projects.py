import shutil
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db
from config import UPLOAD_DIR, EXTRACT_DIR, REPORT_DIR

router = APIRouter()


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    misra_ruleset_id: Optional[int] = None
    cppcheck_preset_id: Optional[int] = None
    binwalk_preset_id: Optional[int] = None
    firmwalker_preset_id: Optional[int] = None
    flawfinder_preset_id: Optional[int] = None
    detect_secrets_preset_id: Optional[int] = None
    checksec_preset_id: Optional[int] = None
    trufflehog_preset_id: Optional[int] = None


class ProjectUpdate(ProjectCreate):
    name: Optional[str] = None


@router.get("")
async def list_projects(db=Depends(get_db)):
    async with db.execute(
        """SELECT p.*,
           mr.name as misra_ruleset_name,
           (SELECT COUNT(*) FROM project_versions WHERE project_id = p.id) as version_count
           FROM projects p
           LEFT JOIN misra_rulesets mr ON p.misra_ruleset_id = mr.id
           ORDER BY p.created_at DESC"""
    ) as cur:
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
async def create_project(body: ProjectCreate, db=Depends(get_db)):
    cur = await db.execute(
        """INSERT INTO projects
           (name, description, misra_ruleset_id, cppcheck_preset_id, binwalk_preset_id,
            firmwalker_preset_id, flawfinder_preset_id, detect_secrets_preset_id,
            checksec_preset_id, trufflehog_preset_id)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (body.name, body.description, body.misra_ruleset_id, body.cppcheck_preset_id,
         body.binwalk_preset_id, body.firmwalker_preset_id, body.flawfinder_preset_id,
         body.detect_secrets_preset_id, body.checksec_preset_id, body.trufflehog_preset_id),
    )
    await db.commit()
    return {"id": cur.lastrowid}


@router.get("/{project_id}")
async def get_project(project_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM projects WHERE id=?", (project_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")
    project = dict(row)

    async with db.execute(
        """SELECT pv.*,
           (SELECT COUNT(*) FROM code_scans cs
            JOIN code_artifacts ca ON cs.artifact_id=ca.id
            WHERE ca.version_id=pv.id) as code_scan_count,
           (SELECT COUNT(*) FROM firmware_scans fs
            JOIN firmware_artifacts fa ON fs.artifact_id=fa.id
            WHERE fa.version_id=pv.id) as firmware_scan_count
           FROM project_versions pv WHERE pv.project_id=? ORDER BY pv.created_at DESC""",
        (project_id,),
    ) as cur:
        versions = await cur.fetchall()
    project["versions"] = [dict(v) for v in versions]
    return project


@router.put("/{project_id}")
async def update_project(project_id: int, body: ProjectUpdate, db=Depends(get_db)):
    async with db.execute("SELECT id FROM projects WHERE id=?", (project_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Project not found")

    fields, values = [], []
    for field in ["name", "description", "misra_ruleset_id", "cppcheck_preset_id",
                  "binwalk_preset_id", "firmwalker_preset_id", "flawfinder_preset_id",
                  "detect_secrets_preset_id", "checksec_preset_id", "trufflehog_preset_id"]:
        val = getattr(body, field, None)
        if val is not None or field in ["description"]:
            fields.append(f"{field}=?")
            values.append(val)

    if fields:
        fields.append("updated_at=datetime('now')")
        values.append(project_id)
        await db.execute(f"UPDATE projects SET {', '.join(fields)} WHERE id=?", values)
        await db.commit()
    return {"ok": True}


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: int, db=Depends(get_db)):
    async with db.execute("SELECT id FROM projects WHERE id=?", (project_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Project not found")

    # Block delete while any scan is running
    async with db.execute(
        """SELECT COUNT(*) FROM code_scans cs
           JOIN code_artifacts ca ON cs.artifact_id = ca.id
           JOIN project_versions pv ON ca.version_id = pv.id
           WHERE pv.project_id = ? AND cs.status IN ('running', 'pending')""",
        (project_id,),
    ) as cur:
        if (await cur.fetchone())[0] > 0:
            raise HTTPException(status_code=409, detail="扫描进行中，无法删除项目")
    async with db.execute(
        """SELECT COUNT(*) FROM firmware_scans fs
           JOIN firmware_artifacts fa ON fs.artifact_id = fa.id
           JOIN project_versions pv ON fa.version_id = pv.id
           WHERE pv.project_id = ? AND fs.status IN ('running', 'pending')""",
        (project_id,),
    ) as cur:
        if (await cur.fetchone())[0] > 0:
            raise HTTPException(status_code=409, detail="扫描进行中，无法删除项目")

    # Collect version IDs before cascade wipes them
    async with db.execute(
        "SELECT id FROM project_versions WHERE project_id=?", (project_id,)
    ) as cur:
        version_ids = [r["id"] for r in await cur.fetchall()]

    # Collect scan IDs before cascade wipes them
    code_scan_ids, fw_scan_ids = [], []
    for vid in version_ids:
        async with db.execute(
            "SELECT cs.id FROM code_scans cs JOIN code_artifacts ca ON cs.artifact_id=ca.id WHERE ca.version_id=?",
            (vid,),
        ) as cur:
            code_scan_ids.extend(r["id"] for r in await cur.fetchall())
        async with db.execute(
            "SELECT fs.id FROM firmware_scans fs JOIN firmware_artifacts fa ON fs.artifact_id=fa.id WHERE fa.version_id=?",
            (vid,),
        ) as cur:
            fw_scan_ids.extend(r["id"] for r in await cur.fetchall())

    # Delete from DB — CASCADE removes versions, artifacts, scans, findings
    await db.execute("DELETE FROM projects WHERE id=?", (project_id,))
    await db.commit()

    # Delete filesystem artifacts
    def _rmdir(p):
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)

    def _rmfile(p):
        if p.exists():
            p.unlink(missing_ok=True)

    for vid in version_ids:
        _rmdir(UPLOAD_DIR  / "code"     / str(vid))
        _rmdir(EXTRACT_DIR / "code"     / str(vid))
        _rmdir(UPLOAD_DIR  / "firmware" / str(vid))
        _rmdir(EXTRACT_DIR / "firmware" / str(vid))

    for sid in code_scan_ids:
        _rmfile(REPORT_DIR / f"code_scan_{sid}.html")

    for sid in fw_scan_ids:
        _rmfile(REPORT_DIR / f"firmware_scan_{sid}.html")
