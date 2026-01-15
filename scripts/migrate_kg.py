from sqlalchemy import text, inspect
import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from src.database import engine

def migrate():
    try:
        with engine.connect() as conn:
            inspector = inspect(engine)
            # Check if table exists
            if not inspector.has_table("knowledge_graphs"):
                print("Table knowledge_graphs does not exist. Skipping migration (it will be created by app startup).")
                return

            columns = [c['name'] for c in inspector.get_columns("knowledge_graphs")]
            if "table_names" not in columns:
                print("Adding table_names column...")
                conn.execute(text("ALTER TABLE knowledge_graphs ADD COLUMN table_names TEXT"))
                conn.commit()
                print("Done.")
            else:
                print("Column table_names already exists.")
    except Exception as e:
        print(f"Migration failed: {e}")

if __name__ == "__main__":
    migrate()
