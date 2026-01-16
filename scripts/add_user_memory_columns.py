import sys
import os
import pymysql
from urllib.parse import urlparse

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.env import MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE

def add_columns():
    print("Checking database columns...")
    try:
        connection = pymysql.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            port=int(MYSQL_PORT),
            cursorclass=pymysql.cursors.DictCursor
        )
        
        with connection.cursor() as cursor:
            # Check tags
            cursor.execute("SHOW COLUMNS FROM users LIKE 'tags'")
            if not cursor.fetchone():
                print("Adding 'tags' column...")
                cursor.execute("ALTER TABLE users ADD COLUMN tags JSON NULL")
            
            # Check summary
            cursor.execute("SHOW COLUMNS FROM users LIKE 'summary'")
            if not cursor.fetchone():
                print("Adding 'summary' column...")
                cursor.execute("ALTER TABLE users ADD COLUMN summary TEXT NULL")
                
        connection.commit()
        print("Database schema update complete.")
        
    except Exception as e:
        print(f"Error updating schema: {e}")
    finally:
        if 'connection' in locals():
            connection.close()

if __name__ == "__main__":
    add_columns()
