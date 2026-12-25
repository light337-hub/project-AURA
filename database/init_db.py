import os
import sqlite3

DATABASE_NAME = os.environ.get("AURA_DATABASE", "instance/aura.db")


def create_connection():
    database_directory = os.path.dirname(DATABASE_NAME)
    if database_directory:
        os.makedirs(database_directory, exist_ok=True)
    return sqlite3.connect(DATABASE_NAME, timeout=30)
