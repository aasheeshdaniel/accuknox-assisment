"""
Problem Statement 1 - Task 1: API Data Retrieval and Storage

Assumptions:
- No specific public books REST endpoint was prescribed, so this script queries
  the Open Library Search API (openlibrary.org/search.json) for security and
  systems engineering books.
- If the external API is unreachable or rate-limited during offline testing,
  a small local fallback payload is used so the database pipeline still runs.
"""

from __future__ import annotations

from contextlib import closing
import sqlite3
from pathlib import Path
from typing import Any

import requests

API_URL = "https://openlibrary.org/search.json"
DEFAULT_DB_PATH = Path(__file__).parent / "outputs" / "books.db"

FALLBACK_BOOKS: list[dict[str, Any]] = [
    {"title": "Designing Data-Intensive Applications", "author": "Martin Kleppmann", "publication_year": 2017},
    {"title": "The Web Application Hacker's Handbook", "author": "Dafydd Stuttard", "publication_year": 2011},
    {"title": "Linux Kernel Development", "author": "Robert Love", "publication_year": 2010},
    {"title": "Practical Malware Analysis", "author": "Michael Sikorski", "publication_year": 2012},
    {"title": "Hands-On Machine Learning", "author": "Aurelien Geron", "publication_year": 2017},
    {"title": "Security Engineering", "author": "Ross Anderson", "publication_year": 2020},
    {"title": "Zero Trust Networks", "author": "Evan Gilman", "publication_year": 2017},
    {"title": "Attacking Network Protocols", "author": "James Forshaw", "publication_year": 2017},
]


def fetch_books(query: str = "computer security", limit: int = 12, timeout: int = 10) -> list[dict[str, Any]]:
    params = {
        "q": query,
        "fields": "title,author_name,first_publish_year",
        "limit": limit,
    }
    headers = {
        "User-Agent": "AccuKnoxAssignmentBookFetcher/1.0 (aasheeshdaniel.j@gmail.com)"
    }

    try:
        resp = requests.get(API_URL, params=params, headers=headers, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        docs = payload.get("docs", [])
    except (requests.RequestException, ValueError) as exc:
        print(f"[WARN] Live Open Library API unavailable ({exc}). Using local fallback dataset.")
        return FALLBACK_BOOKS

    cleaned: list[dict[str, Any]] = []
    for item in docs:
        title = str(item.get("title") or "").strip()
        authors = item.get("author_name") or []
        author = str(authors[0]).strip() if isinstance(authors, list) and authors else "Unknown"
        year = item.get("first_publish_year")

        if not title:
            continue
        if not isinstance(year, int) or not (1000 <= year <= 2100):
            year = None

        cleaned.append(
            {
                "title": title,
                "author": author,
                "publication_year": year,
            }
        )

    return cleaned if cleaned else FALLBACK_BOOKS


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publication_year INTEGER,
            UNIQUE(title, author, publication_year)
        )
        """
    )


def store_books(conn: sqlite3.Connection, books: list[dict[str, Any]]) -> int:
    """Insert books using parameterized SQL. Re-runs skip existing rows cleanly."""
    sql = """
        INSERT INTO books (title, author, publication_year)
        VALUES (?, ?, ?)
        ON CONFLICT(title, author, publication_year) DO NOTHING
    """
    rows = [(b["title"], b["author"], b["publication_year"]) for b in books]
    with conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        return conn.total_changes - before


def get_all_books(conn: sqlite3.Connection) -> list[tuple[int, str, str, int | None]]:
    return conn.execute(
        """
        SELECT id, title, author, publication_year
        FROM books
        ORDER BY publication_year DESC NULLS LAST, title ASC
        """
    ).fetchall()


def display_books(rows: list[tuple[int, str, str, int | None]]) -> None:
    print(f"\n{'ID':<4} | {'Title':<44} | {'Author':<24} | {'Year':<6}")
    print("-" * 87)
    for book_id, title, author, year in rows:
        short_title = (title[:41] + "...") if len(title) > 44 else title
        short_author = (author[:21] + "...") if len(author) > 24 else author
        year_str = str(year) if year is not None else "N/A"
        print(f"{book_id:<4} | {short_title:<44} | {short_author:<24} | {year_str:<6}")
    print(f"\nTotal books in SQLite: {len(rows)}")


def main() -> None:
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    books = fetch_books(query="computer security", limit=12)

    with closing(sqlite3.connect(DEFAULT_DB_PATH)) as conn:
        init_db(conn)
        inserted = store_books(conn, books)
        all_rows = get_all_books(conn)

    print(f"Fetched: {len(books)} | Newly inserted: {inserted} | DB: {DEFAULT_DB_PATH.name}")
    display_books(all_rows)


if __name__ == "__main__":
    main()
