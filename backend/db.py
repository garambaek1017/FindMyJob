import hashlib
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone

from config import DB_PATH
from deadlines import deadline_sort_value, is_expired_deadline


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint TEXT NOT NULL UNIQUE,
                source TEXT NOT NULL,
                source_id TEXT,
                title TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                experience TEXT NOT NULL DEFAULT '경력 무관',
                deadline TEXT,
                deadline_sort TEXT,
                url TEXT NOT NULL,
                matched_keywords TEXT NOT NULL DEFAULT '[]',
                collected_at TEXT NOT NULL,
                is_favorite INTEGER NOT NULL DEFAULT 0,
                application_status TEXT NOT NULL DEFAULT 'not_applied'
            );
            CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source);
            CREATE INDEX IF NOT EXISTS idx_jobs_collected ON jobs(collected_at DESC);
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(jobs)").fetchall()}
        if "deadline_sort" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN deadline_sort TEXT")
        if "is_favorite" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN is_favorite INTEGER NOT NULL DEFAULT 0")
        if "application_status" not in columns:
            conn.execute("ALTER TABLE jobs ADD COLUMN application_status TEXT NOT NULL DEFAULT 'not_applied'")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_favorite ON jobs(is_favorite)")
        rows = conn.execute("SELECT id, deadline FROM jobs WHERE deadline IS NOT NULL").fetchall()
        dated_rows = [
            row for row in rows
            if re.search(r"(?:\d{4}[-./])?\d{1,2}[-./]\d{1,2}", row["deadline"])
        ]
        conn.executemany(
            "UPDATE jobs SET deadline_sort = ? WHERE id = ?",
            [(deadline_sort_value(row["deadline"]), row["id"]) for row in dated_rows],
        )


def fingerprint(job):
    stable = job.get("source_id") or job.get("url")
    if not stable:
        stable = f"{job.get('company', '')}|{job.get('title', '')}|{job.get('location', '')}"
    return hashlib.sha256(f"{job['source']}|{stable}".encode("utf-8")).hexdigest()


def upsert_jobs(jobs):
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0
    with connect() as conn:
        for job in jobs:
            if is_expired_deadline(job.get("deadline")):
                continue
            before = conn.total_changes
            conn.execute(
                """
                INSERT INTO jobs (
                    fingerprint, source, source_id, title, company, location,
                    experience, deadline, deadline_sort, url, matched_keywords, collected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(fingerprint) DO UPDATE SET
                    title=excluded.title, company=excluded.company,
                    location=excluded.location, experience=excluded.experience,
                    deadline=excluded.deadline, deadline_sort=excluded.deadline_sort, url=excluded.url,
                    matched_keywords=excluded.matched_keywords,
                    collected_at=excluded.collected_at
                """,
                (
                    fingerprint(job), job["source"], job.get("source_id"),
                    job["title"], job.get("company", ""), job.get("location", ""),
                    job.get("experience", "경력 무관"), job.get("deadline"),
                    deadline_sort_value(job.get("deadline")), job["url"],
                    job.get("matched_keywords", "[]"), now,
                ),
            )
            inserted += int(conn.total_changes > before)
    return inserted


def list_jobs(query="", source="", limit=200, ai_beginner=False, sort="recent", favorites_only=False, location=""):
    clauses, params = ["(deadline_sort IS NULL OR deadline_sort >= ?)"] , [date.today().isoformat()]
    if query:
        clauses.append("(title LIKE ? OR company LIKE ? OR matched_keywords LIKE ?)")
        term = f"%{query}%"
        params.extend([term, term, term])
    if source:
        clauses.append("source = ?")
        params.append(source)
    if location:
        clauses.append("location LIKE ?")
        params.append(f"%{location}%")
    if favorites_only:
        clauses.append("is_favorite = 1")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(min(max(limit, 1), 500))
    beginner_score = """
        CASE WHEN (
            lower(title) LIKE '%머신러닝%' OR lower(title) LIKE '%machine learning%'
            OR lower(title) LIKE '%인공지능%' OR lower(title) LIKE '%딥러닝%'
            OR lower(title) LIKE '% ai %' OR lower(title) LIKE 'ai %'
            OR lower(title) LIKE '%ai/%' OR lower(title) LIKE '%llm%'
        ) THEN
            2
            + CASE WHEN experience LIKE '%신입%' OR experience LIKE '%무관%' THEN 5 ELSE 0 END
            + CASE WHEN (
                title LIKE '%신입%' OR title LIKE '%인턴%' OR title LIKE '%주니어%'
                OR title LIKE '%교육%' OR title LIKE '%성장%'
            ) THEN 4 ELSE 0 END
            - CASE WHEN (
                lower(title) LIKE '%senior%' OR lower(title) LIKE '%lead%'
                OR title LIKE '%시니어%' OR title LIKE '%리드%' OR title LIKE '%팀장%'
                OR experience GLOB '*[3-9]년*' OR experience GLOB '*1[0-9]년*'
            ) THEN 5 ELSE 0 END
        ELSE 0 END
    """
    if sort == "deadline":
        order = "CASE WHEN deadline_sort IS NULL THEN 1 ELSE 0 END, deadline_sort ASC, beginner_score DESC, id DESC"
    elif ai_beginner:
        order = "beginner_score DESC, collected_at DESC, id DESC"
    else:
        order = "collected_at DESC, id DESC"
    with connect() as conn:
        rows = conn.execute(
            f"SELECT *, ({beginner_score}) AS beginner_score FROM jobs {where} ORDER BY {order} LIMIT ?",
            params,
        ).fetchall()
        return [dict(row) for row in rows]


def stats():
    active = "deadline_sort IS NULL OR deadline_sort >= ?"
    today = date.today().isoformat()
    with connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM jobs WHERE {active}", [today]).fetchone()[0]
        favorite_count = conn.execute(
            f"SELECT COUNT(*) FROM jobs WHERE is_favorite = 1 AND ({active})", [today]
        ).fetchone()[0]
        sources = conn.execute(
            f"SELECT source, COUNT(*) AS count FROM jobs WHERE {active} GROUP BY source ORDER BY source",
            [today],
        ).fetchall()
    return {"total": total, "favorite_count": favorite_count, "sources": [dict(row) for row in sources]}


def update_favorite(job_id, favorite):
    with connect() as conn:
        cursor = conn.execute("UPDATE jobs SET is_favorite = ? WHERE id = ?", [int(favorite), job_id])
        if cursor.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", [job_id]).fetchone()
        return dict(row)


def update_application_status(job_id, status):
    with connect() as conn:
        cursor = conn.execute("UPDATE jobs SET application_status = ? WHERE id = ?", [status, job_id])
        if cursor.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", [job_id]).fetchone()
        return dict(row)


def prune_source_jobs(source, active_source_ids):
    """성공한 전체 수집 후 더 이상 검색 결과에 없는 공고를 정리합니다."""
    ids = [str(value) for value in active_source_ids if value]
    with connect() as conn:
        if not ids:
            cursor = conn.execute("DELETE FROM jobs WHERE source = ? AND is_favorite = 0", [source])
            return cursor.rowcount
        placeholders = ",".join("?" for _ in ids)
        cursor = conn.execute(
            f"DELETE FROM jobs WHERE source = ? AND is_favorite = 0 AND source_id NOT IN ({placeholders})",
            [source, *ids],
        )
        return cursor.rowcount
