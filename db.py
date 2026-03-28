"""SQLite database for patch metadata and scores."""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "patches.db")


def connect():
    """Connect to the patches database, creating it if needed."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patches (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT,
            likes INTEGER DEFAULT 0,
            downloads INTEGER DEFAULT 0,
            views INTEGER DEFAULT 0,
            tags TEXT,
            link TEXT,
            created_at TEXT,
            updated_at TEXT,
            content TEXT,
            score REAL,
            score_reason TEXT
        )
    """)
    conn.commit()
    return conn


def upsert(conn, patch):
    """Insert or update a patch from PatchStorage API metadata."""
    author = patch.get("author", {}).get("name", "Unknown")
    tags = ", ".join(t.get("name", "") for t in patch.get("tags", []))
    link = patch.get("link", "")
    content = patch.get("content", {}).get("rendered", "") if isinstance(patch.get("content"), dict) else ""

    conn.execute("""
        INSERT INTO patches (id, title, author, likes, downloads, views,
                             tags, link, created_at, updated_at, content)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title=excluded.title, author=excluded.author,
            likes=excluded.likes, downloads=excluded.downloads,
            views=excluded.views, tags=excluded.tags,
            link=excluded.link, updated_at=excluded.updated_at,
            content=CASE WHEN excluded.content != '' THEN excluded.content
                         ELSE patches.content END
    """, (
        patch["id"], patch["title"], author,
        patch.get("like_count", 0), patch.get("download_count", 0),
        patch.get("view_count", 0),
        tags, link,
        patch.get("created_at", ""), patch.get("updated_at", ""),
        content,
    ))
    conn.commit()


def set_score(conn, patch_id, score, reason=""):
    """Set the curation score for a patch."""
    conn.execute(
        "UPDATE patches SET score = ?, score_reason = ? WHERE id = ?",
        (score, reason, patch_id),
    )
    conn.commit()


def top_patches(conn, limit=64):
    """Get top patches by score."""
    return conn.execute(
        "SELECT * FROM patches WHERE score > 0 ORDER BY score DESC LIMIT ?",
        (limit,),
    ).fetchall()


def unscored(conn, min_likes=0, limit=50):
    """Get unscored patches, ordered by likes."""
    return conn.execute(
        "SELECT * FROM patches WHERE (score IS NULL OR score = 0) AND likes >= ? "
        "ORDER BY likes DESC LIMIT ?",
        (min_likes, limit),
    ).fetchall()


def search_db(conn, query, limit=50):
    """Search patches by title, author, or tags."""
    q = f"%{query}%"
    return conn.execute(
        "SELECT * FROM patches WHERE title LIKE ? OR author LIKE ? OR tags LIKE ? "
        "ORDER BY COALESCE(score, 0) DESC, likes DESC LIMIT ?",
        (q, q, q, limit),
    ).fetchall()


def stats(conn):
    """Get database stats."""
    total = conn.execute("SELECT COUNT(*) FROM patches").fetchone()[0]
    scored = conn.execute("SELECT COUNT(*) FROM patches WHERE score > 0").fetchone()[0]
    return {"total": total, "scored": scored}
