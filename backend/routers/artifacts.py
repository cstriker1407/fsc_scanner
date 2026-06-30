import shutil
import zipfile
import tarfile
import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from typing import List
from database import get_db
from config import UPLOAD_DIR, EXTRACT_DIR

router = APIRouter()


def _safe_extract(src: Path, dest: Path):
    """Extract archive to dest, guarding against path-traversal (zip slip)."""
    dest.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest.resolve()
    name = src.name.lower()
    if name.endswith(".zip"):
        with zipfile.ZipFile(src) as zf:
            for member in zf.infolist():
                target = (dest / member.filename).resolve()
                if not str(target).startswith(str(dest_resolved)):
                    continue  # skip traversal paths
                zf.extract(member, dest)
    elif name.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar")):
        with tarfile.open(src) as tf:
            tf.extractall(dest, filter="data")  # Python 3.12+ safe mode
    else:
        shutil.copy2(src, dest / src.name)


# ─── Code artifacts ───────────────────────────────────────────────────────────

@router.post("/versions/{version_id}/code/upload", status_code=201)
async def upload_code(version_id: int, files: List[UploadFile] = File(...), db=Depends(get_db)):
    """Upload one or more source files/archives. All files are extracted into the same directory."""
    async with db.execute("SELECT id FROM project_versions WHERE id=?", (version_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Version not found")

    version_upload_dir = UPLOAD_DIR / "code" / str(version_id)
    version_upload_dir.mkdir(parents=True, exist_ok=True)
    extract_dest = EXTRACT_DIR / "code" / str(version_id)
    # Do NOT clear — uploads are additive (append to existing code)

    added = []
    for file in files:
        dest = version_upload_dir / file.filename
        size = 0
        with open(dest, "wb") as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)
                size += len(chunk)

        _safe_extract(dest, extract_dest)

        # Upsert: if this filename was already uploaded, update size; else insert
        async with db.execute(
            "SELECT id FROM code_artifacts WHERE version_id=? AND original_filename=?",
            (version_id, file.filename),
        ) as cur:
            existing = await cur.fetchone()

        if existing:
            await db.execute(
                "UPDATE code_artifacts SET file_size=? WHERE id=?",
                (size, existing["id"]),
            )
            added.append({"id": existing["id"], "filename": file.filename, "size": size})
        else:
            cur = await db.execute(
                "INSERT INTO code_artifacts (version_id, original_filename, stored_path, file_size) VALUES (?,?,?,?)",
                (version_id, file.filename, str(dest), size),
            )
            added.append({"id": cur.lastrowid, "filename": file.filename, "size": size})

    await db.commit()
    return {"uploaded": len(added), "files": added}


@router.delete("/versions/{version_id}/code", status_code=204)
async def delete_all_code(version_id: int, db=Depends(get_db)):
    """Remove all code artifacts for a version."""
    async with db.execute(
        "SELECT stored_path FROM code_artifacts WHERE version_id=?", (version_id,)
    ) as cur:
        rows = await cur.fetchall()
    for row in rows:
        p = Path(row["stored_path"])
        if p.exists():
            p.unlink()
    extract_dest = EXTRACT_DIR / "code" / str(version_id)
    if extract_dest.exists():
        shutil.rmtree(extract_dest)
    await db.execute("DELETE FROM code_artifacts WHERE version_id=?", (version_id,))
    await db.commit()


@router.get("/versions/{version_id}/code/tree")
async def get_code_tree(version_id: int):
    """Return the extracted file tree for a version's code."""
    extract_dest = EXTRACT_DIR / "code" / str(version_id)
    if not extract_dest.exists():
        return {"tree": [], "total_files": 0, "total_dirs": 0}

    total_files = 0
    total_dirs = 0

    def _build_tree(path: Path, max_depth: int = 5, depth: int = 0):
        nonlocal total_files, total_dirs
        if depth > max_depth:
            return []
        items = []
        try:
            entries = sorted(path.iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
        except PermissionError:
            return []
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                total_dirs += 1
                children = _build_tree(entry, max_depth, depth + 1)
                items.append({"name": entry.name, "type": "dir", "children": children})
            else:
                total_files += 1
                items.append({"name": entry.name, "type": "file", "size": entry.stat().st_size})
        return items

    tree = _build_tree(extract_dest)
    return {"tree": tree, "total_files": total_files, "total_dirs": total_dirs}


# ─── Firmware artifacts ───────────────────────────────────────────────────────

@router.post("/versions/{version_id}/firmware/upload", status_code=201)
async def upload_firmware(version_id: int, files: List[UploadFile] = File(...), db=Depends(get_db)):
    """Upload one or more firmware files. Each accumulates independently."""
    async with db.execute("SELECT id FROM project_versions WHERE id=?", (version_id,)) as cur:
        if not await cur.fetchone():
            raise HTTPException(status_code=404, detail="Version not found")

    _EXT_TYPE = {
        '.elf': 'elf', '.axf': 'elf',
        '.hex': 'hex',
        '.srec': 'srec', '.mot': 'srec', '.s19': 'srec', '.s28': 'srec', '.s37': 'srec',
    }
    fw_upload_dir = UPLOAD_DIR / "firmware" / str(version_id)
    fw_upload_dir.mkdir(parents=True, exist_ok=True)

    added = []
    for file in files:
        file_type = _EXT_TYPE.get(Path(file.filename.lower()).suffix, 'bin')
        dest = fw_upload_dir / file.filename
        size = 0
        with open(dest, "wb") as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)
                size += len(chunk)

        cur = await db.execute(
            "INSERT INTO firmware_artifacts (version_id, original_filename, file_type, stored_path, file_size) VALUES (?,?,?,?,?)",
            (version_id, file.filename, file_type, str(dest), size),
        )
        added.append({"id": cur.lastrowid, "filename": file.filename, "size": size, "file_type": file_type})

    await db.commit()
    return {"uploaded": len(added), "files": added}


@router.delete("/artifacts/firmware/{artifact_id}", status_code=204)
async def delete_firmware_artifact(artifact_id: int, db=Depends(get_db)):
    """Delete a specific firmware artifact by ID."""
    async with db.execute("SELECT stored_path FROM firmware_artifacts WHERE id=?", (artifact_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Firmware artifact not found")
    p = Path(row["stored_path"])
    if p.exists():
        p.unlink()
    await db.execute("DELETE FROM firmware_artifacts WHERE id=?", (artifact_id,))
    await db.commit()


@router.delete("/versions/{version_id}/firmware", status_code=204)
async def delete_all_firmware(version_id: int, db=Depends(get_db)):
    """Delete all firmware artifacts for a version."""
    async with db.execute(
        "SELECT stored_path FROM firmware_artifacts WHERE version_id=?", (version_id,)
    ) as cur:
        rows = await cur.fetchall()
    for row in rows:
        p = Path(row["stored_path"])
        if p.exists():
            p.unlink()
    extract_dest = EXTRACT_DIR / "firmware" / str(version_id)
    if extract_dest.exists():
        shutil.rmtree(extract_dest)
    await db.execute("DELETE FROM firmware_artifacts WHERE version_id=?", (version_id,))
    await db.commit()
