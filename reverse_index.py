import sqlite3
from collections import Counter
import re
from tqdm import tqdm

DB_PATH = "books.db"

STOPWORDS = {
    "the","and","of","to","a","in","that","is","it","was","he","she","for",
    "on","with","as","by","at","from","or","an","be","this","which","are"
}

def tokenize(text):
    return [
        w for w in re.findall(r'\b[a-z]{3,}\b', text.lower())
        if w not in STOPWORDS
    ]

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 🔥 SPEED PRAGMAS
conn.execute("PRAGMA journal_mode = WAL;")
conn.execute("PRAGMA synchronous = OFF;")
conn.execute("PRAGMA temp_store = MEMORY;")
conn.execute("PRAGMA cache_size = -1000000;")

cur.execute("""
CREATE TABLE IF NOT EXISTS reverse_index (
    word TEXT,
    book_id INTEGER,
    count INTEGER,
    PRIMARY KEY (word, book_id)
)
""")
conn.commit()

cur.execute("SELECT id, text FROM books")
books = cur.fetchall()

print(f"Indexing {len(books)} books...")

try:
    cur.execute("BEGIN TRANSACTION")

    for book_id, text in tqdm(books, desc="Indexing", unit="book"):
        counter = Counter(tokenize(text))
        cur.executemany(
            "INSERT OR IGNORE INTO reverse_index VALUES (?, ?, ?)",
            [(word, book_id, count) for word, count in counter.items()]
        )

    conn.commit()

except KeyboardInterrupt:
    print("\nInterrupted — committing progress.")
    conn.commit()

finally:
    conn.close()
    print("Reverse index completed.")
