import sqlite3

connection = sqlite3.connect("smartroute.db")
connection.row_factory = sqlite3.Row

cursor = connection.cursor()

cursor.execute("""
    SELECT *
    FROM evaluation_logs
    ORDER BY id DESC
    LIMIT 5
""")

rows = cursor.fetchall()

for row in rows:
    print(dict(row))

connection.close()