
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

cur.execute("""
    SELECT
        tc.table_name,
        tc.constraint_name,
        tc.constraint_type,
        cc.check_clause
    FROM information_schema.table_constraints tc
    LEFT JOIN information_schema.check_constraints cc
        ON tc.constraint_name = cc.constraint_name
       AND tc.constraint_schema = cc.constraint_schema
    WHERE tc.table_schema = 'public'
    ORDER BY tc.table_name;
""")

print("\n========== DATABASE CONSTRAINTS ==========")

for row in cur.fetchall():
    print(row)

cur.close()
conn.close()
