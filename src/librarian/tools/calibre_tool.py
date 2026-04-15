import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from crewai.tools import tool

# ---------------------------------------------------------------------------
# Tool call log — populated during a run, read by main.py after kickoff.
# Call reset_log() before each run and get_log() after.
# ---------------------------------------------------------------------------

_call_log: list[dict] = []


def reset_log() -> None:
    _call_log.clear()


def get_log() -> list[dict]:
    return list(_call_log)


def _log_call(tool_name: str, input_data: dict, output: str) -> None:
    _call_log.append({
        "timestamp": datetime.now().isoformat(),
        "type": "tool_call",
        "tool": tool_name,
        "input": input_data,
        "output": output,
    })


@contextmanager
def _ro_connection():
    """Opens a read-only connection to the Calibre metadata database."""
    db_path = Path(os.environ["EBOOKS_ROOT"]) / "metadata.db"
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@tool("Search Calibre Library")
def search_calibre(query: str) -> str:
    """Search the Calibre ebook library by title or author name. Returns matching books with their ratings, tags, and series info. Use this to check if a specific book title is already in the library. An empty result means the book is safe to recommend. A non-empty result means the book is already owned — discard it and find a different title."""
    try:
        with _ro_connection() as conn:
            sql = """
            SELECT
                b.id,
                b.title,
                b.author_sort,
                (SELECT GROUP_CONCAT(t.name, ', ')
                 FROM tags t
                 JOIN books_tags_link btl ON t.id = btl.tag
                 WHERE btl.book = b.id) AS tags,
                (SELECT s.name
                 FROM series s
                 JOIN books_series_link bsl ON s.id = bsl.series
                 WHERE bsl.book = b.id) AS series,
                (SELECT r.rating
                 FROM ratings r
                 JOIN books_ratings_link brl ON r.id = brl.rating
                 WHERE brl.book = b.id) AS rating
            FROM books b
            WHERE b.title LIKE ? OR b.author_sort LIKE ?
            ORDER BY rating DESC NULLS LAST
            LIMIT 20
            """
            term = f"%{query}%"
            rows = conn.execute(sql, (term, term)).fetchall()
            result = json.dumps([dict(row) for row in rows], indent=2)
            _log_call("Search Calibre Library", {"query": query}, result)
            return result
    except sqlite3.OperationalError as e:
        return f"Error accessing database: {e}"


@tool("Get Library Statistics")
def get_library_stats() -> str:
    """Get a high-level summary of the Calibre library: total book count, rating
    distribution, top genres/tags, and top authors by volume. Use this first to
    understand the shape of the library before making recommendations."""
    try:
        with _ro_connection() as conn:
            total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]

            rating_dist = conn.execute("""
                SELECT r.rating, COUNT(*) AS count
                FROM ratings r
                JOIN books_ratings_link brl ON r.id = brl.rating
                GROUP BY r.rating
                ORDER BY r.rating DESC
            """).fetchall()

            top_tags = conn.execute("""
                SELECT t.name, COUNT(*) AS count
                FROM tags t
                JOIN books_tags_link btl ON t.id = btl.tag
                GROUP BY t.name
                ORDER BY count DESC
                LIMIT 10
            """).fetchall()

            top_authors = conn.execute("""
                SELECT a.name, COUNT(*) AS count
                FROM authors a
                JOIN books_authors_link bal ON a.id = bal.author
                GROUP BY a.name
                ORDER BY count DESC
                LIMIT 10
            """).fetchall()

            result = json.dumps({
                "total_books": total,
                "rating_distribution": {
                    f"{row['rating'] // 2}_stars": row["count"]
                    for row in rating_dist
                },
                "top_tags": [dict(row) for row in top_tags],
                "top_authors": [dict(row) for row in top_authors],
            }, indent=2)
            _log_call("Get Library Statistics", {}, result)
            return result
    except sqlite3.OperationalError as e:
        return f"Error accessing database: {e}"


@tool("Get Highly Rated Books")
def get_highly_rated_books(min_stars: int = 4) -> str:
    """Get all books rated at or above min_stars (1-5 scale, default 4).
    These represent the user's genuine taste and should anchor recommendations."""
    min_rating = min_stars * 2  # Calibre internal scale is 2-10
    try:
        with _ro_connection() as conn:
            sql = """
            SELECT
                b.title,
                b.author_sort,
                (SELECT GROUP_CONCAT(t.name, ', ')
                 FROM tags t
                 JOIN books_tags_link btl ON t.id = btl.tag
                 WHERE btl.book = b.id) AS tags,
                (SELECT s.name
                 FROM series s
                 JOIN books_series_link bsl ON s.id = bsl.series
                 WHERE bsl.book = b.id) AS series,
                r.rating / 2 AS stars
            FROM books b
            JOIN books_ratings_link brl ON b.id = brl.book
            JOIN ratings r ON brl.rating = r.id
            WHERE r.rating >= ?
            ORDER BY r.rating DESC, b.author_sort
            """
            rows = conn.execute(sql, (min_rating,)).fetchall()
            result = json.dumps([dict(row) for row in rows], indent=2)
            _log_call("Get Highly Rated Books", {"min_stars": min_stars}, result)
            return result
    except sqlite3.OperationalError as e:
        return f"Error accessing database: {e}"


@tool("Get Books By Tag")
def get_books_by_tag(tag: str) -> str:
    """Get all books in a specific genre or tag (e.g. 'Science Fiction', 'Fantasy').
    Tag matching is partial and case-insensitive. Use this to explore what the
    user already has in a genre before recommending more from it."""
    try:
        with _ro_connection() as conn:
            sql = """
            SELECT
                b.title,
                b.author_sort,
                (SELECT s.name
                 FROM series s
                 JOIN books_series_link bsl ON s.id = bsl.series
                 WHERE bsl.book = b.id) AS series,
                (SELECT r.rating / 2
                 FROM ratings r
                 JOIN books_ratings_link brl ON r.id = brl.rating
                 WHERE brl.book = b.id) AS stars
            FROM books b
            JOIN books_tags_link btl ON b.id = btl.book
            JOIN tags t ON btl.tag = t.id
            WHERE t.name LIKE ?
            ORDER BY stars DESC NULLS LAST, b.author_sort
            """
            rows = conn.execute(sql, (f"%{tag}%",)).fetchall()
            result = json.dumps([dict(row) for row in rows], indent=2)
            _log_call("Get Books By Tag", {"tag": tag}, result)
            return result
    except sqlite3.OperationalError as e:
        return f"Error accessing database: {e}"


def is_in_library(title: str) -> bool:
    """Returns True if a book with a matching title is already in the library.
    Used as a post-run safety check — not a CrewAI tool."""
    try:
        with _ro_connection() as conn:
            row = conn.execute(
                "SELECT id FROM books WHERE title LIKE ? LIMIT 1",
                (f"%{title}%",),
            ).fetchone()
            return row is not None
    except sqlite3.OperationalError:
        return False


if __name__ == "__main__":
    print("=== Library Stats ===")
    print(get_library_stats.run({}))

    print("\n=== Highly Rated (4+ stars) ===")
    print(get_highly_rated_books.run({"min_stars": 4}))
