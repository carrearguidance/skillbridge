
import sqlite3

connection = sqlite3.connect("skillbridge.db")

cursor = connection.cursor()

cursor.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
AND name NOT LIKE 'sqlite_%'
""")

tables = cursor.fetchall()

print("SkillBridge Database Tables:")

for table in tables:
    print("✔", table[0])

print("\nTotal tables:", len(tables))

connection.close()
