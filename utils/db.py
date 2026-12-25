import os
import sqlite3

DATABASE = os.environ.get("AURA_DATABASE", "instance/aura.db")


def get_db():
    database_path = DATABASE
    directory = os.path.dirname(database_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(
        database_path,
        timeout=30,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    return conn