
from sqlalchemy import create_engine, text
from src.database import DATABASE_URL

def migrate():
    print(f"Connecting to database...")
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        print("Adding file_paths column to knowledge_graphs table...")
        try:
            # MySQL syntax
            conn.execute(text("ALTER TABLE knowledge_graphs ADD COLUMN file_paths LONGTEXT NULL;"))
            conn.commit()
            print("Migration successful.")
        except Exception as e:
            print(f"Migration failed (might be already exists): {e}")

if __name__ == "__main__":
    migrate()
