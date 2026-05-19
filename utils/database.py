"""
database.py — SQLite setup, schema, and all CRUD helpers.
"""

import sqlite3
import os
import bcrypt
from datetime import datetime

DB_PATH = os.getenv("DB_PATH", "data/smartprice.db")


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        username    TEXT UNIQUE NOT NULL,
        email       TEXT UNIQUE NOT NULL,
        password    TEXT NOT NULL,
        phone       TEXT,
        created_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS products (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id         INTEGER NOT NULL,
        nickname        TEXT NOT NULL,
        url             TEXT NOT NULL,
        platform        TEXT NOT NULL,
        target_price    REAL NOT NULL,
        current_price   REAL,
        original_price  REAL,
        title           TEXT,
        image_url       TEXT,
        rating          TEXT,
        availability    TEXT,
        is_active       INTEGER DEFAULT 1,
        alert_sent      INTEGER DEFAULT 0,
        added_at        TEXT DEFAULT (datetime('now')),
        last_checked    TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS price_history (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id  INTEGER NOT NULL,
        price       REAL NOT NULL,
        scraped_at  TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );

    CREATE TABLE IF NOT EXISTS alerts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        product_id  INTEGER NOT NULL,
        channel     TEXT NOT NULL,
        message     TEXT,
        sent_at     TEXT DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """)
    conn.commit()
    conn.close()


# ── User helpers ──────────────────────────────────────────────────────────────

def create_user(username, email, password, phone=""):
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO users (username, email, password, phone) VALUES (?,?,?,?)",
            (username, email, hashed, phone)
        )
        conn.commit()
        return True, "Account created successfully!"
    except sqlite3.IntegrityError as e:
        if "username" in str(e):
            return False, "Username already exists."
        return False, "Email already registered."
    finally:
        conn.close()


def authenticate_user(username, password):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE username=?", (username,)
    ).fetchone()
    conn.close()
    if row and bcrypt.checkpw(password.encode(), row["password"].encode()):
        return dict(row)
    return None


def get_user_by_id(user_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Product helpers ───────────────────────────────────────────────────────────

def add_product(user_id, nickname, url, platform, target_price):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """INSERT INTO products (user_id, nickname, url, platform, target_price)
           VALUES (?,?,?,?,?)""",
        (user_id, nickname, url, platform, target_price)
    )
    pid = c.lastrowid
    conn.commit()
    conn.close()
    return pid


def get_products_by_user(user_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM products WHERE user_id=? AND is_active=1 ORDER BY added_at DESC",
        (user_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_active_products():
    conn = get_conn()
    rows = conn.execute(
        "SELECT p.*, u.email, u.phone, u.username FROM products p JOIN users u ON p.user_id=u.id WHERE p.is_active=1"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_product_price(product_id, price, title=None, image_url=None,
                          rating=None, availability=None):
    conn = get_conn()
    conn.execute(
        """UPDATE products SET current_price=?, title=?, image_url=?,
           rating=?, availability=?, last_checked=datetime('now')
           WHERE id=?""",
        (price, title, image_url, rating, availability, product_id)
    )
    # set original_price on first scrape
    conn.execute(
        "UPDATE products SET original_price=? WHERE id=? AND original_price IS NULL",
        (price, product_id)
    )
    conn.commit()
    conn.close()


def delete_product(product_id, user_id):
    conn = get_conn()
    conn.execute(
        "UPDATE products SET is_active=0 WHERE id=? AND user_id=?",
        (product_id, user_id)
    )
    conn.commit()
    conn.close()


def mark_alert_sent(product_id):
    conn = get_conn()
    conn.execute("UPDATE products SET alert_sent=1 WHERE id=?", (product_id,))
    conn.commit()
    conn.close()


def reset_alert_flag(product_id):
    """Reset so alert fires again if price drops further."""
    conn = get_conn()
    conn.execute("UPDATE products SET alert_sent=0 WHERE id=?", (product_id,))
    conn.commit()
    conn.close()


# ── Price history helpers ─────────────────────────────────────────────────────

def add_price_record(product_id, price):
    conn = get_conn()
    conn.execute(
        "INSERT INTO price_history (product_id, price) VALUES (?,?)",
        (product_id, price)
    )
    conn.commit()
    conn.close()


def get_price_history(product_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT price, scraped_at FROM price_history WHERE product_id=? ORDER BY scraped_at ASC",
        (product_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Alert helpers ─────────────────────────────────────────────────────────────

def log_alert(user_id, product_id, channel, message):
    conn = get_conn()
    conn.execute(
        "INSERT INTO alerts (user_id, product_id, channel, message) VALUES (?,?,?,?)",
        (user_id, product_id, channel, message)
    )
    conn.commit()
    conn.close()


def get_total_alerts():
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
    conn.close()
    return n


def get_admin_stats():
    conn = get_conn()
    stats = {
        "total_users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "total_products": conn.execute("SELECT COUNT(*) FROM products WHERE is_active=1").fetchone()[0],
        "total_alerts": conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0],
        "total_price_records": conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0],
    }
    most_mon = conn.execute(
        """SELECT p.nickname, COUNT(*) as cnt
           FROM price_history ph JOIN products p ON ph.product_id=p.id
           GROUP BY ph.product_id ORDER BY cnt DESC LIMIT 1"""
    ).fetchone()
    stats["most_monitored"] = dict(most_mon) if most_mon else {}
    conn.close()
    return stats
