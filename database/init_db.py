import sqlite3

DATABASE_NAME = "database.db"


def create_connection():
    return sqlite3.connect(DATABASE_NAME)


def create_tables(conn):
    cursor = conn.cursor()

    # Companies Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        company_id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_name TEXT NOT NULL UNIQUE,
        company_code TEXT NOT NULL UNIQUE,
        industry TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(company_id) REFERENCES companies(company_id)
    );
    """)
 # Departments Table
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    department_name TEXT NOT NULL,
    department_head TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
    # Employees Table
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS employees (
    employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    department_id INTEGER NOT NULL,
    employee_name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    designation TEXT,
    joining_date DATE,
    salary REAL,
    status TEXT DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(department_id) REFERENCES departments(department_id)
);
""")
     # Attendance Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    attendance_date DATE NOT NULL,
    check_in TIME,
    check_out TIME,
    status TEXT DEFAULT 'Present',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
);
""")
    # Projects Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS projects (
    project_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    project_name TEXT NOT NULL,
    project_manager TEXT,
    start_date DATE,
    end_date DATE,
    status TEXT DEFAULT 'Planning',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
    # Tasks Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    employee_id INTEGER,
    task_name TEXT NOT NULL,
    priority TEXT,
    status TEXT DEFAULT 'Pending',
    due_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id),
    FOREIGN KEY(project_id) REFERENCES projects(project_id),
    FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
);
""")
    # Meetings Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS meetings (
    meeting_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    meeting_title TEXT NOT NULL,
    meeting_date DATE,
    meeting_time TIME,
    organizer TEXT,
    location TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
    # Reports Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS reports (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    report_name TEXT NOT NULL,
    report_type TEXT,
    generated_by TEXT,
    generated_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
     # Dashboard Metrics Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS dashboard_metrics (
    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    total_employees INTEGER DEFAULT 0,
    active_projects INTEGER DEFAULT 0,
    attendance_percentage REAL DEFAULT 0,
    completed_tasks INTEGER DEFAULT 0,
    pending_tasks INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
    # Smart Decision Center Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS smart_decision (
    decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    organization_health_score INTEGER,
    manager_daily_brief TEXT,
    department_performance_index REAL,
    resource_utilization REAL,
    todays_alerts TEXT,
    suggested_actions TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
);
""")
    
    conn.commit()


if __name__ == "__main__":
    conn = create_connection()

    create_tables(conn)

    print("===================================")
    print("AURA Database Initialized")
    print("✓ Companies table created")
    print("✓ Users table created")
    print("✓ Departments table created")
    print("✓ Employees table created")
    print("✓ Attendance table created")
    print("✓ Projects table created")
    print("✓ Tasks table created")
    print("✓ Meetings table created")
    print("✓ Reports table created")
    print("✓ Dashboard Metrics table created")
    print("✓ Smart Decision Center table created")

    print("===================================")

    conn.close()
    
   