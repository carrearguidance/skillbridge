
import sqlite3

# Create SQLite database
connection = sqlite3.connect("skillbridge.db")

# Read SQL schema
with open("schema.sql", "r") as file:
    sql_script = file.read()

# Execute all table creation commands
connection.executescript(sql_script)

connection.commit()

print("SkillBridge database created successfully!")

# Display created tables
cursor = connection.cursor()

cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type='table'
    AND name NOT LIKE 'sqlite_%'
""")

tables = cursor.fetchall()

print("\nCreated Tables:")
for table in tables:
    print("-", table[0])

connection.close()
