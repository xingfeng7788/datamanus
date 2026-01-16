from sqlalchemy import create_engine, text
from src.database import DATABASE_URL

def migrate():
    print(f"Connecting to database...")
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        print("Altering knowledge_graphs table to make database_id nullable...")
        try:
            # MySQL syntax
            conn.execute(text("ALTER TABLE knowledge_graphs MODIFY COLUMN database_id INT NULL;"))
            conn.commit()
            print("Migration successful.")
        except Exception as e:
            print(f"Migration failed (might be already nullable or different DB): {e}")

if __name__ == "__main__":
    migrate()