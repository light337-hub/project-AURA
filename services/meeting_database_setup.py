import sqlite3
from utils.db import get_db
import random
from datetime import datetime, timedelta

conn = get_db()
cursor = conn.cursor()

cursor.execute("""
SELECT company_id, company_name
FROM companies
""")

companies = cursor.fetchall()

meeting_titles = [
    "Project Kickoff",
    "Sprint Planning",
    "Daily Standup",
    "Client Meeting",
    "Requirement Discussion",
    "Design Review",
    "Code Review",
    "Testing Review",
    "Deployment Meeting",
    "Retrospective"
]

locations = [
    "Conference Room A",
    "Conference Room B",
    "Meeting Hall",
    "Online (Teams)",
    "Online (Zoom)"
]

count = 0

for company in companies:
    company_id = company[0]

    for i in range(20):

        meeting_title = random.choice(meeting_titles)

        meeting_date = (
            datetime.now() +
            timedelta(days=random.randint(0, 30))
        ).strftime("%Y-%m-%d")

        meeting_time = random.choice([
            "09:00",
            "10:30",
            "11:00",
            "02:00",
            "03:30",
            "04:30"
        ])

        organizer = "Project Manager"

        location = random.choice(locations)

        cursor.execute("""
        INSERT INTO meetings
        (company_id, meeting_title, meeting_date,
         meeting_time, organizer, location)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            company_id,
            meeting_title,
            meeting_date,
            meeting_time,
            organizer,
            location
        ))

        count += 1

conn.commit()
conn.close()

print("=" * 50)
print("AURA Meeting Setup")
print(f"{count} Meetings Added Successfully")
print("Database Updated")
print("=" * 50)