import os

from utils.db import DATABASE, get_db


print("Current Working Directory:")
print(os.getcwd())

db_path = os.path.abspath(DATABASE)
print("\nConfigured AURA Database Path:")
print(db_path)

if not os.path.isfile(db_path):
    print("Database file does not exist yet. Run the database initialization step.")
else:
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    print("\nUsers Count:", count)
    conn.close()
