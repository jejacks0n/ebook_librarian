import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from crewai.tools import tool

ROOT_PATH = "/Users/jejacks0n/Library/CloudStorage/GoogleDrive-jejacks0n@gmail.com/My Drive/Media/EBooks"
DB_PATH = Path(ROOT_PATH) / "metadata.db"


@contextmanager
def _ro_connection():
    """Opens a read-only connection to the Calibre metadata database."""
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


@tool("Search Calibre Library")
def search_calibre(query: str) -> str:
    """Search the Calibre ebook library by title or author name. Returns matching
    books with their ratings, tags, and series info. Use this to check if a
    specific book or author is already in the library."""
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
            return json.dumps([dict(row) for row in rows], indent=2)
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

            return json.dumps({
                "total_books": total,
                "rating_distribution": {
                    f"{row['rating'] // 2}_stars": row["count"]
                    for row in rating_dist
                },
                "top_tags": [dict(row) for row in top_tags],
                "top_authors": [dict(row) for row in top_authors],
            }, indent=2)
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
            return json.dumps([dict(row) for row in rows], indent=2)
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
            return json.dumps([dict(row) for row in rows], indent=2)
    except sqlite3.OperationalError as e:
        return f"Error accessing database: {e}"


if __name__ == "__main__":
    print("=== Library Stats ===")
    print(get_library_stats.run({}))

    print("\n=== Highly Rated (4+ stars) ===")
    print(get_highly_rated_books.run({"min_stars": 4}))
