import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

database_url = os.environ.get('DATABASE_URL')
print(f"Connecting to: {database_url}")

# Ensure compatibility with psycopg2 if starting with postgres://
if database_url and database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

try:
    conn = psycopg2.connect(database_url)
    cursor = conn.cursor()
    
    # Add column
    cursor.execute("ALTER TABLE products ADD COLUMN mrp FLOAT;")
    conn.commit()
    print("Successfully added 'mrp' column to PostgreSQL database.")
    
except psycopg2.errors.DuplicateColumn as e:
    print("'mrp' column already exists in PostgreSQL.")
except Exception as e:
    print(f"Error: {e}")
finally:
    if 'conn' in locals() and conn:
        cursor.close()
        conn.close()
