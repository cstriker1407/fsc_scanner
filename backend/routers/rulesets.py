from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from database import get_db

router = APIRouter()


class RulesetCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    content: str


class RulesetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None


@router.get("")
async def list_rulesets(db=Depends(get_db)):
    async with db.execute("SELECT id, name, description, is_default, is_builtin, created_at FROM misra_rulesets ORDER BY id") as cur:
        rows = await cur.fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
async def create_ruleset(body: RulesetCreate, db=Depends(get_db)):
    cur = await db.execute(
        "INSERT INTO misra_rulesets (name, description, content, is_default, is_builtin) VALUES (?,?,?,0,0)",
        (body.name, body.description, body.content),
    )
    await db.commit()
    return {"id": cur.lastrowid}


@router.post("/upload", status_code=201)
async def upload_ruleset(name: str, file: UploadFile = File(...), db=Depends(get_db)):
    content = (await file.read()).decode("utf-8", errors="replace")
    cur = await db.execute(
        "INSERT INTO misra_rulesets (name, description, content, is_default, is_builtin) VALUES (?,?,?,0,0)",
        (name, f"Uploaded from {file.filename}", content),
    )
    await db.commit()
    return {"id": cur.lastrowid}


@router.get("/{ruleset_id}")
async def get_ruleset(ruleset_id: int, db=Depends(get_db)):
    async with db.execute("SELECT * FROM misra_rulesets WHERE id=?", (ruleset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Ruleset not found")
    return dict(row)


@router.put("/{ruleset_id}")
async def update_ruleset(ruleset_id: int, body: RulesetUpdate, db=Depends(get_db)):
    async with db.execute("SELECT is_builtin FROM misra_rulesets WHERE id=?", (ruleset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Ruleset not found")

    fields, values = [], []
    for f in ["name", "description", "content"]:
        v = getattr(body, f, None)
        if v is not None:
            fields.append(f"{f}=?")
            values.append(v)
    if fields:
        values.append(ruleset_id)
        await db.execute(f"UPDATE misra_rulesets SET {', '.join(fields)} WHERE id=?", values)
        await db.commit()
    return {"ok": True}


@router.delete("/{ruleset_id}", status_code=204)
async def delete_ruleset(ruleset_id: int, db=Depends(get_db)):
    async with db.execute("SELECT is_builtin FROM misra_rulesets WHERE id=?", (ruleset_id,)) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Ruleset not found")
    if row["is_builtin"]:
        raise HTTPException(status_code=400, detail="Cannot delete built-in ruleset")
    await db.execute("DELETE FROM misra_rulesets WHERE id=?", (ruleset_id,))
    await db.commit()
