import json
import sqlite3
import time

import requests

SEARCH_TERM = "computer security"   
HOW_MANY = 50

URL = "https://openlibrary.org/search.json"
HEADERS = {"User-Agent": "books-assignment (yukeshkalidoss7@gmail.com.com)"}

RAW_FILE = "books_raw.json"
DB_NAME = "library.db"


def get_books():
    params = {
        "q": SEARCH_TERM,
        "limit": HOW_MANY,
        "fields": "key,title,author_name,first_publish_year",
    }
    for attempt in range(3):
        try:
            r = requests.get(URL, params=params, headers=HEADERS, timeout=30)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print("request failed:", e)
            time.sleep(2)
    raise SystemExit("Could not reach Open Library, try again later.")


def clean_books(data):
    books = []
    for doc in data["docs"]:
        title = doc.get("title", "").strip()
        if not title or "key" not in doc:
            continue
        authors = doc.get("author_name", ["Unknown"])
        year = doc.get("first_publish_year")
        if not isinstance(year, int) or not 1000 <= year <= 2100:
            year = None
        books.append((doc["key"], title[:300], ", ".join(authors[:3]), year))
    return books


def save_books(books):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            ol_key TEXT UNIQUE,
            title  TEXT NOT NULL,
            author TEXT,
            year   INTEGER
        )
    """)
    before = conn.total_changes
    conn.executemany(
        "INSERT OR IGNORE INTO books (ol_key, title, author, year) VALUES (?, ?, ?, ?)",
        books,
    )
    conn.commit()
    new_rows = conn.total_changes - before
    conn.close()
    return new_rows


def show_books():
    conn = sqlite3.connect(DB_NAME)
    rows = conn.execute("SELECT title, author, year FROM books ORDER BY year DESC LIMIT 20").fetchall()
    total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    conn.close()

    print()
    print(f"{'Title':<45} {'Author':<30} Year")
    print("-" * 85)
    for title, author, year in rows:
        print(f"{title[:44]:<45} {author[:29]:<30} {year or '-'}")
    print(f"\nShowing {len(rows)} of {total} books in the database")


if __name__ == "__main__":
    print(f"Fetching '{SEARCH_TERM}' from Open Library...")
    data = get_books()

    with open(RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    with open(RAW_FILE, encoding="utf-8") as f:
        data = json.load(f)

    books = clean_books(data)
    new_rows = save_books(books)
    print(f"{len(books)} books fetched, {new_rows} new, {len(books) - new_rows} already saved")
    show_books()
