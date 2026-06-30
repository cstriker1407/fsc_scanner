import aiosqlite
from pathlib import Path
from config import DB_PATH, UPLOAD_DIR, REPORT_DIR, RULES_DIR, EXTRACT_DIR, DEFAULT_TOOL_PRESETS

_db: aiosqlite.Connection | None = None

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS misra_rulesets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    is_default INTEGER DEFAULT 0,
    is_builtin INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tool_presets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    tool_type TEXT NOT NULL,
    parameters TEXT NOT NULL DEFAULT '',
    description TEXT DEFAULT '',
    is_default INTEGER DEFAULT 0,
    is_builtin INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    misra_ruleset_id INTEGER REFERENCES misra_rulesets(id) ON DELETE SET NULL,
    cppcheck_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    binwalk_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    firmwalker_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    flawfinder_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    detect_secrets_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    checksec_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    trufflehog_preset_id INTEGER REFERENCES tool_presets(id) ON DELETE SET NULL,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS project_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    version_name TEXT NOT NULL,
    description TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS code_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_id INTEGER NOT NULL REFERENCES project_versions(id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    file_size INTEGER DEFAULT 0,
    uploaded_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS firmware_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_id INTEGER NOT NULL REFERENCES project_versions(id) ON DELETE CASCADE,
    original_filename TEXT NOT NULL,
    file_type TEXT DEFAULT 'bin',
    stored_path TEXT NOT NULL,
    file_size INTEGER DEFAULT 0,
    uploaded_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS code_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    artifact_id INTEGER NOT NULL REFERENCES code_artifacts(id) ON DELETE CASCADE,
    version_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending',
    progress_log TEXT DEFAULT '',
    misra_ruleset_snapshot TEXT DEFAULT '',
    cppcheck_params_snapshot TEXT DEFAULT '',
    flawfinder_params_snapshot TEXT DEFAULT '',
    detect_secrets_params_snapshot TEXT DEFAULT '',
    total_findings INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    warning_count INTEGER DEFAULT 0,
    style_count INTEGER DEFAULT 0,
    performance_count INTEGER DEFAULT 0,
    information_count INTEGER DEFAULT 0,
    error_message TEXT DEFAULT '',
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS code_findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES code_scans(id) ON DELETE CASCADE,
    tool TEXT NOT NULL,
    file_path TEXT DEFAULT '',
    line_number INTEGER DEFAULT 0,
    severity TEXT DEFAULT 'information',
    rule_id TEXT DEFAULT '',
    message TEXT NOT NULL,
    context TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS firmware_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    artifact_id INTEGER NOT NULL REFERENCES firmware_artifacts(id) ON DELETE CASCADE,
    version_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending',
    progress_log TEXT DEFAULT '',
    binwalk_params_snapshot TEXT DEFAULT '',
    firmwalker_params_snapshot TEXT DEFAULT '',
    checksec_params_snapshot TEXT DEFAULT '',
    trufflehog_params_snapshot TEXT DEFAULT '',
    total_findings INTEGER DEFAULT 0,
    error_message TEXT DEFAULT '',
    firmware_info TEXT DEFAULT '{}',
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS firmware_findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL REFERENCES firmware_scans(id) ON DELETE CASCADE,
    tool TEXT NOT NULL,
    category TEXT DEFAULT 'info',
    severity TEXT DEFAULT 'info',
    file_path TEXT DEFAULT '',
    line_number INTEGER DEFAULT 0,
    content TEXT DEFAULT '',
    raw_output TEXT DEFAULT ''
);
"""


async def get_db() -> aiosqlite.Connection:
    return _db


async def init_db():
    global _db
    for d in [UPLOAD_DIR, REPORT_DIR, RULES_DIR, EXTRACT_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    _db = await aiosqlite.connect(str(DB_PATH))
    _db.row_factory = aiosqlite.Row
    await _db.executescript(SCHEMA)
    await _db.commit()
    await _migrate_db()
    await _seed_defaults()


async def close_db():
    global _db
    if _db:
        await _db.close()


async def _migrate_db():
    """Add columns to existing tables that were added after initial release."""
    async with _db.execute("PRAGMA table_info(code_scans)") as cur:
        cols = {r["name"] for r in await cur.fetchall()}
    if "progress_log" not in cols:
        await _db.execute("ALTER TABLE code_scans ADD COLUMN progress_log TEXT DEFAULT ''")

    async with _db.execute("PRAGMA table_info(firmware_scans)") as cur:
        cols = {r["name"] for r in await cur.fetchall()}
    if "progress_log" not in cols:
        await _db.execute("ALTER TABLE firmware_scans ADD COLUMN progress_log TEXT DEFAULT ''")

    await _db.commit()


async def _seed_defaults():
    async with _db.execute("SELECT COUNT(*) FROM misra_rulesets") as cur:
        count = (await cur.fetchone())[0]

    if count == 0:
        default_misra_path = Path(__file__).parent / "data" / "default_misra.cfg"
        content = default_misra_path.read_text(encoding="utf-8") if default_misra_path.exists() else ""
        await _db.execute(
            "INSERT INTO misra_rulesets (name, description, content, is_default, is_builtin) VALUES (?,?,?,1,1)",
            ("MISRA C 2012 (Community)", "Community-sourced MISRA C 2012 ruleset", content),
        )

    async with _db.execute("SELECT COUNT(*) FROM tool_presets") as cur:
        count = (await cur.fetchone())[0]

    if count == 0:
        for p in DEFAULT_TOOL_PRESETS:
            await _db.execute(
                """INSERT INTO tool_presets
                   (name, tool_type, parameters, description, is_default, is_builtin)
                   VALUES (?,?,?,?,?,?)""",
                (p["name"], p["tool_type"], p["parameters"],
                 p["description"], p["is_default"], p["is_builtin"]),
            )

    await _db.commit()
