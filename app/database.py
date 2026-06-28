"""SQLite database operations."""

import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "stats.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS usage_snapshots (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_at TEXT NOT NULL,
    total_bytes INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_usage_snapshot_at ON usage_snapshots(snapshot_at);

CREATE TABLE IF NOT EXISTS usage_file_stats (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_id     INTEGER NOT NULL REFERENCES usage_snapshots(id) ON DELETE CASCADE,
    file_path       TEXT NOT NULL,
    yesterday_bytes INTEGER DEFAULT 0,
    monthly_bytes   INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_usage_file_stats_snapshot ON usage_file_stats(snapshot_id);

CREATE TABLE IF NOT EXISTS traffic_snapshots (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_at       TEXT NOT NULL,
    total_visits      INTEGER DEFAULT 0,
    total_uniques     INTEGER DEFAULT 0,
    total_connections INTEGER DEFAULT 0,
    root_visits       INTEGER DEFAULT 0,
    created_at        TEXT DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_traffic_snapshot_at ON traffic_snapshots(snapshot_at);
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    return db


async def init_db() -> None:
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        await db.commit()
    finally:
        await db.close()


# ── Import helpers ──────────────────────────────────────────────────────────


async def import_usage(rows: list[dict]) -> int:
    """Insert a list of usage snapshots. Each row: {snapshot_at, files, total_monthly}.

    Returns number of snapshots inserted (0 if already exists).
    """
    db = await get_db()
    count = 0
    try:
        for row in rows:
            exists = await db.execute(
                "SELECT 1 FROM usage_snapshots WHERE snapshot_at = ?", (row["snapshot_at"],)
            )
            if await exists.fetchone():
                continue

            cur = await db.execute(
                "INSERT INTO usage_snapshots (snapshot_at, total_bytes) VALUES (?, ?)",
                (row["snapshot_at"], row.get("total_monthly", 0)),
            )
            sid = cur.lastrowid

            for f in row.get("files", []):
                await db.execute(
                    "INSERT INTO usage_file_stats (snapshot_id, file_path, yesterday_bytes, monthly_bytes) "
                    "VALUES (?, ?, ?, ?)",
                    (sid, f["file_path"], f["yesterday_bytes"], f["monthly_bytes"]),
                )
            count += 1
        await db.commit()
    finally:
        await db.close()
    return count


async def import_traffic(rows: list[dict]) -> int:
    """Insert a list of traffic snapshots."""
    db = await get_db()
    count = 0
    try:
        for row in rows:
            exists = await db.execute(
                "SELECT 1 FROM traffic_snapshots WHERE snapshot_at = ?", (row["snapshot_at"],)
            )
            if await exists.fetchone():
                continue

            await db.execute(
                "INSERT INTO traffic_snapshots (snapshot_at, total_visits, total_uniques, total_connections, root_visits) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    row["snapshot_at"],
                    row.get("total_visits", 0),
                    row.get("total_uniques", 0),
                    row.get("total_connections", 0),
                    row.get("root_visits", 0),
                ),
            )
            count += 1
        await db.commit()
    finally:
        await db.close()
    return count


# ── Query helpers ────────────────────────────────────────────────────────────


async def get_usage_daily() -> list[dict]:
    """Daily-aggregated total bandwidth."""
    db = await get_db()
    try:
        rows = await db.execute(
            """SELECT date(snapshot_at) AS day,
                      avg(total_bytes) AS total_bytes
               FROM usage_snapshots
               GROUP BY day
               ORDER BY day"""
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def get_usage_file_history(file_path: str) -> list[dict]:
    """Daily per-file bandwidth."""
    db = await get_db()
    try:
        rows = await db.execute(
            """SELECT date(u.snapshot_at) AS day,
                      avg(f.yesterday_bytes) AS yesterday_bytes,
                      avg(f.monthly_bytes) AS monthly_bytes
               FROM usage_file_stats f
               JOIN usage_snapshots u ON u.id = f.snapshot_id
               WHERE f.file_path = ?
               GROUP BY day
               ORDER BY day""",
            (file_path,),
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()


async def get_usage_top_files(limit: int = 20) -> list[dict]:
    """Top files by monthly bytes from the latest snapshot."""
    db = await get_db()
    try:
        row = await db.execute("SELECT MAX(id) AS mid FROM usage_snapshots")
        r = await row.fetchone()
        if not r or not r["mid"]:
            return []
        rows = await db.execute(
            """SELECT file_path, yesterday_bytes, monthly_bytes
               FROM usage_file_stats
               WHERE snapshot_id = ?
               ORDER BY monthly_bytes DESC
               LIMIT ?""",
            (r["mid"], limit),
        )
        return [dict(r2) for r2 in await rows.fetchall()]
    finally:
        await db.close()


async def get_traffic_daily() -> list[dict]:
    """Daily traffic stats."""
    db = await get_db()
    try:
        rows = await db.execute(
            """SELECT date(snapshot_at) AS day,
                      total_visits,
                      total_uniques,
                      root_visits
               FROM traffic_snapshots
               ORDER BY snapshot_at"""
        )
        return [dict(r) for r in await rows.fetchall()]
    finally:
        await db.close()
