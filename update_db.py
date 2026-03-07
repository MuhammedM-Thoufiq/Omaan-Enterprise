import sqlite3

def add_mrp_column():
    conn = sqlite3.connect('instance/boutique.db')
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE products ADD COLUMN mrp FLOAT;")
        conn.commit()
        print("Successfully added 'mrp' column.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("'mrp' column already exists.")
        else:
            print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    add_mrp_column()
