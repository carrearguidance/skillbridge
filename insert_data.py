
import sqlite3

connection = sqlite3.connect("skillbridge.db")

try:
    with open("sample_data.sql", "r") as file:
        sql_script = file.read()

    connection.executescript(sql_script)
    connection.commit()

    print("Sample data inserted successfully!")

except sqlite3.Error as error:
    connection.rollback()
    print("Database error:", error)

finally:
    connection.close()
