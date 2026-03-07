import os
from dotenv import load_dotenv
import psycopg2
import sqlite3

load_dotenv()

# 1. Update PostgreSQL
database_url = os.environ.get('DATABASE_URL')
if database_url:
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    
    print(f"Connecting to PostgreSQL...")
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        cursor.execute("ALTER TABLE products ADD COLUMN additional_images TEXT;")
        conn.commit()
        print("Successfully added 'additional_images' column to PostgreSQL.")
    except psycopg2.errors.DuplicateColumn as e:
        print("'additional_images' column already exists in PostgreSQL.")
    except Exception as e:
        print(f"PostgreSQL Error: {e}")
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()

# 2. Update SQLite
db_path = "instance/boutique.db"
if os.path.exists(db_path):
    print(f"Connecting to SQLite: {db_path}...")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("ALTER TABLE products ADD COLUMN additional_images TEXT;")
        conn.commit()
        print("Successfully added 'additional_images' column to SQLite.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("'additional_images' column already exists in SQLite.")
        else:
            print(f"SQLite Error: {e}")
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()
