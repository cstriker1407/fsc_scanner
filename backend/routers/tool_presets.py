from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db

router = APIRouter()

VALID_TOOL_TYPES = {"cppcheck", "binwalk", "firmwalker", "flawfinder", "detect_secrets", "checksec", "trufflehog"}


class PresetCreate(BaseModel):
    name: str
    tool_type: str
    parameters: str = ""
    description: Optional[str] = ""


class PresetUpdate(BaseModel):
    name: Optional[str] = None
    parameters: Optional[str] = None
    description: Optional[str] = None


@router.get("")
async def list_presets(tool_type: Optional[str] = None, db=Depends(get_db)):
    if tool_type:
        async with db.execute(
            "SELECT * FROM tool_presets WHERE tool_type=? ORDER BY is_default DESC, id",
            (tool_type,),
        ) as cur:
            rows = await cur.fetchall()
    else:
        async with db.execute(
            "SELECT * FROM tool_presets ORDER BY tool_type, is_default DESC, id"
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
async def create_preset(body: PresetCreate, db=Depends(get_db)):
    if body.tool_type not in VALID_TOOL_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid tool_type. Valid: {sorted(VALID_TOOL_TYPES)}")
    cur = await db.execute(
        "INSERT INTO tool_presets (name, tool_type, parameters, description, is_default, is_builtin) VALUES (?,?,?,?,0,0)",
        (body.name, body.tool_type, body.parameters, body.description),
    )
    await db.commit()
    return {"id": cur.lastrowid}


@router.get("/{preset_id}")
async def get_preset(preset_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM tool_presets WHERE id=?", (preset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Preset not found")
    return dict(row)


@router.put("/{preset_id}")
async def update_preset(preset_id: int, body: PresetUpdate, db=Depends(get_db)):
    async with db.execute("SELECT is_builtin FROM tool_presets WHERE id=?", (preset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Preset not found")

    fields, values = [], []
    for f in ["name", "parameters", "description"]:
        v = getattr(body, f, None)
        if v is not None:
            fields.append(f"{f}=?")
            values.append(v)
    if fields:
        values.append(preset_id)
        await db.execute(f"UPDATE tool_presets SET {', '.join(fields)} WHERE id=?", values)
        await db.commit()
    return {"ok": True}


@router.delete("/{preset_id}", status_code=204)
async def delete_preset(preset_id: int, db=Depends(get_db)):
    async with db.execute("SELECT is_builtin FROM tool_presets WHERE id=?", (preset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Preset not found")
    if row["is_builtin"]:
        raise HTTPException(status_code=400, detail="Cannot delete built-in preset")
    await db.execute("DELETE FROM tool_presets WHERE id=?", (preset_id,))
    await db.commit()
