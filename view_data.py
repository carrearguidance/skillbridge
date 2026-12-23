
import sqlite3

connection = sqlite3.connect("skillbridge.db")

cursor = connection.cursor()

tables = [
    "users",
    "skills",
    "user_skills",
    "courses",
    "enrollments",
    "jobs",
    "applications",
    "recommendations"
]

for table in tables:
    print("\n---", table.upper(), "---")

    cursor.execute(f"SELECT * FROM {table}")

    rows = cursor.fetchall()

    for row in rows:
        print(row)

connection.close()
