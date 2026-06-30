from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db

router = APIRouter()


class VersionCreate(BaseModel):
    version_name: str
    description: Optional[str] = ""


@router.get("/projects/{project_id}/versions")
async def list_versions(project_id: int, db=Depends(get_db)):
    async with db.execute(
        "SELECT * FROM project_versions WHERE project_id=? ORDER BY created_at DESC",
        (project_id,),
    ) as cur:
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


@router.post("/projects/{project_id}/versions", status_code=201)
async def create_version(project_id: int, body: VersionCreate, db=Depends(get_db)):
    async with db.execute("SELECT id FROM projects WHERE id=?", (project_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Project not found")
    cur = await db.execute(
        "INSERT INTO project_versions (project_id, version_name, description) VALUES (?,?,?)",
        (project_id, body.version_name, body.description),
    )
    await db.commit()
    return {"id": cur.lastrowid}


@router.get("/versions/{version_id}")
async def get_version(version_id: int, db=Depends(get_db)):
    async with db.execute(
        """SELECT pv.*, p.name as project_name
           FROM project_versions pv
           JOIN projects p ON pv.project_id = p.id
           WHERE pv.id=?""",
        (version_id,),
    ) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Version not found")
    version = dict(row)

    # All code artifacts (may be multiple after multi-upload)
    async with db.execute(
        "SELECT * FROM code_artifacts WHERE version_id=? ORDER BY uploaded_at",
        (version_id,),
    ) as cur:
        version["code_artifacts"] = [dict(r) for r in await cur.fetchall()]

    # All firmware artifacts — include latest scan status for each
    async with db.execute(
        "SELECT * FROM firmware_artifacts WHERE version_id=? ORDER BY uploaded_at",
        (version_id,),
    ) as cur:
        fw_arts = [dict(r) for r in await cur.fetchall()]

    for fa in fw_arts:
        async with db.execute(
            "SELECT id, status, total_findings, started_at, finished_at FROM firmware_scans WHERE artifact_id=? ORDER BY created_at DESC LIMIT 1",
            (fa["id"],),
        ) as cur:
            latest = await cur.fetchone()
        fa["latest_scan"] = dict(latest) if latest else None

    version["firmware_artifacts"] = fw_arts

    # All code scans for this version
    async with db.execute(
        """SELECT cs.*, ca.original_filename
           FROM code_scans cs
           JOIN code_artifacts ca ON cs.artifact_id=ca.id
           WHERE ca.version_id=? ORDER BY cs.created_at DESC""",
        (version_id,),
    ) as cur:
        version["code_scans"] = [dict(r) for r in await cur.fetchall()]

    # All firmware scans for this version (all artifacts combined)
    async with db.execute(
        """SELECT fs.*, fa.original_filename, fa.file_type
           FROM firmware_scans fs
           JOIN firmware_artifacts fa ON fs.artifact_id=fa.id
           WHERE fa.version_id=? ORDER BY fs.created_at DESC""",
        (version_id,),
    ) as cur:
        version["firmware_scans"] = [dict(r) for r in await cur.fetchall()]

    return version


@router.put("/versions/{version_id}")
async def update_version(version_id: int, body: VersionCreate, db=Depends(get_db)):
    async with db.execute("SELECT id FROM project_versions WHERE id=?", (version_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Version not found")
    await db.execute(
        "UPDATE project_versions SET version_name=?, description=? WHERE id=?",
        (body.version_name, body.description, version_id),
    )
    await db.commit()
    return {"ok": True}


@router.delete("/versions/{version_id}", status_code=204)
async def delete_version(version_id: int, db=Depends(get_db)):
    async with db.execute("SELECT id FROM project_versions WHERE id=?", (version_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Version not found")

    # Block delete while any scan is running
    async with db.execute(
        """SELECT COUNT(*) FROM code_scans cs
           JOIN code_artifacts ca ON cs.artifact_id = ca.id
           WHERE ca.version_id = ? AND cs.status IN ('running', 'pending')""",
        (version_id,),
    ) as cur:
        if (await cur.fetchone())[0] > 0:
            raise HTTPException(status_code=409, detail="扫描进行中，无法删除版本")
    async with db.execute(
        """SELECT COUNT(*) FROM firmware_scans fs
           JOIN firmware_artifacts fa ON fs.artifact_id = fa.id
           WHERE fa.version_id = ? AND fs.status IN ('running', 'pending')""",
        (version_id,),
    ) as cur:
        if (await cur.fetchone())[0] > 0:
            raise HTTPException(status_code=409, detail="扫描进行中，无法删除版本")

    await db.execute("DELETE FROM project_versions WHERE id=?", (version_id,))
    await db.commit()
