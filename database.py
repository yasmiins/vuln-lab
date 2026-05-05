import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "blog.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            bio TEXT DEFAULT '',
            role TEXT DEFAULT 'user'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (author_id) REFERENCES users(id)
        )
    """)


def seed_db(conn):
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] != 0:
        return
    # Intentional auth flaw: passwords stored in plaintext
    conn.executemany(
        "INSERT INTO users (username, password, email, bio, role) VALUES (?, ?, ?, ?, ?)",
        [
            ("admin", "admin123", "admin@blog.com", "Site administrator.", "admin"),
            ("alice", "password", "alice@email.com", "Just a regular user.", "user"),
            ("bob", "letmein", "bob@email.com", "Bob here. I like cats.", "user"),
        ],
    )
    conn.executemany(
        "INSERT INTO posts (title, content, author_id) VALUES (?, ?, ?)",
        [
            ("Welcome to the Blog", "This is the first post on our platform. Enjoy your stay!", 1),
            ("My Thoughts on Python", "Python is a great language for scripting and automation.", 2),
            ("Cats vs Dogs", "Cats are clearly superior. Fight me.", 3),
        ],
    )


def init_db():
    conn = get_db()
    create_schema(conn)
    seed_db(conn)
    conn.commit()
    conn.close()