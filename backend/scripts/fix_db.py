import sqlite3

def migrate():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    print("Checking for missing columns...")
    
    # 1. Add campaign_name to adsrecord
    try:
        cursor.execute("ALTER TABLE adsrecord ADD COLUMN campaign_name TEXT")
        print("Added campaign_name to adsrecord")
    except sqlite3.OperationalError:
        print("campaign_name already exists in adsrecord")

    # 2. Safety check: ensure tracking_number exists in order table (just in case)
    try:
        cursor.execute("ALTER TABLE 'order' ADD COLUMN tracking_number TEXT")
        print("Added tracking_number to order table")
    except sqlite3.OperationalError:
        print("tracking_number already exists in order table")

    conn.commit()
    conn.close()
    print("Migration finished.")

if __name__ == "__main__":
    migrate()
