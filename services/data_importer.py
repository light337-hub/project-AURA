import sqlite3
import pandas as pd

DATABASE = "database.db"

EMPLOYEE_FILE = "datasets/master/employees_master.csv"


def connect_db():
    return sqlite3.connect(DATABASE)


def import_employees():

    print("=" * 50)
    print("AURA DATA IMPORTER")
    print("=" * 50)

    df = pd.read_csv(EMPLOYEE_FILE)

    print(f"Employee Records Found : {len(df)}")
    print(f"Columns : {len(df.columns)}")

    conn = connect_db()

    print("Database Connected Successfully")

    conn.close()


if __name__ == "__main__":
    import_employees()