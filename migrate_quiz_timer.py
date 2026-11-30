import os
import asyncio
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./cogniretain.db")

async def run_migration():
    masked_url = DATABASE_URL
    if "@" in DATABASE_URL:
        proto_user, host_db = DATABASE_URL.split("@", 1)
        proto = proto_user.split("://")[0]
        masked_url = f"{proto}://***@{host_db}"
    print(f"Connecting to database: {masked_url}...")
    
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
    )
    is_sqlite = "sqlite" in DATABASE_URL
    
    statements = [
        ("modules", "perkuliahan_id", "INT"),
        ("modules", "file_path", "VARCHAR(500)"),
        ("subchapters", "quiz_duration_minutes", "INT DEFAULT 15"),
        ("chapters", "quiz_duration_minutes", "INT DEFAULT 30"),
        ("modules", "quiz_duration_minutes", "INT DEFAULT 60"),
    ]
    
    print("\n--- Running Column Migrations ---")
    for table, col, col_type in statements:
        try:
            async with engine.connect() as conn:
                if is_sqlite:
                    try:
                        await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
                        await conn.commit()
                        print(f" [+] Added column {table}.{col} (SQLite)")
                    except Exception as e:
                        print(f" [i] Column {table}.{col} already exists or skipped: {e}")
                else:
                    await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {col_type}"))
                    await conn.commit()
                    print(f" [+] Ensured column {table}.{col} (PostgreSQL)")
        except Exception as e:
            print(f" [!] Error on {table}.{col}: {e}")
            
    print("\n--- Verifying Columns in 'modules' ---")
    async with engine.connect() as conn:
        try:
            if is_sqlite:
                res = await conn.execute(text("PRAGMA table_info(modules)"))
                cols = [row[1] for row in res.fetchall()]
                print(f"modules columns: {cols}")
            else:
                res = await conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name = 'modules'"))
                cols = [row[0] for row in res.fetchall()]
                print(f"modules columns: {cols}")
        except Exception as e:
            print(f"Verification error: {e}")
            
    await engine.dispose()
    print("\nMigration finished successfully!")

if __name__ == "__main__":
    asyncio.run(run_migration())
