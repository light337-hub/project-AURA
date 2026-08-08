import os
import sqlite3

print("Current Working Directory:")
print(os.getcwd())

db_path = os.path.abspath("database.db")
print("\nDatabase Path:")
print(db_path)

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

count = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
print("\nUsers Count:", count)

conn.close()