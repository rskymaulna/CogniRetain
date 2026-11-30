import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./cogniretain.db")
SQLITE_FALLBACK_URL = "sqlite+aiosqlite:///./cogniretain.db"

# We will initialize engine asynchronously or try postgres with fallback to sqlite
try:
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
    )
except Exception as e:
    print(f"[DB Warning] Could not connect to primary DATABASE_URL ({e}). Falling back to SQLite.")
    engine = create_async_engine(
        SQLITE_FALLBACK_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False}
    )

async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    from sqlalchemy import text
    is_sqlite = "sqlite" in str(engine.url)

    # 1. Base.metadata.create_all
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        print(f"[DB Init Notice] create_all: {e}")

    # 2. Migrations for existing tables - run each in an isolated connection
    migrations = [
        ("users", "full_name", "VARCHAR(150) DEFAULT ''"),
        ("users", "avatar_url", "VARCHAR(500)"),
        ("users", "tahun_masuk", "VARCHAR(20)"),
        ("users", "semester_aktif", "INT DEFAULT 1"),
        ("reflections", "is_initial_priming", "BOOLEAN DEFAULT FALSE"),
        ("tugas", "segment_level", "VARCHAR(20)"),
        ("tugas", "segment_ref_id", "INT"),
        ("schedules", "is_passed", "BOOLEAN DEFAULT FALSE"),
        ("modules", "perkuliahan_id", "INT"),
        ("modules", "file_path", "VARCHAR(500)"),
        ("subchapters", "quiz_duration_minutes", "INT DEFAULT 15"),
        ("chapters", "quiz_duration_minutes", "INT DEFAULT 30"),
        ("modules", "quiz_duration_minutes", "INT DEFAULT 60"),
        ("modules", "is_active", "BOOLEAN DEFAULT TRUE"),
        ("perkuliahan", "hari", "VARCHAR(20)"),
        ("perkuliahan", "jam_mulai", "VARCHAR(10)"),
        ("perkuliahan", "jam_selesai", "VARCHAR(10)"),
        ("tugas", "is_in_class", "BOOLEAN DEFAULT FALSE"),
    ]

    for table, column, col_type in migrations:
        try:
            async with engine.connect() as conn:
                if is_sqlite:
                    try:
                        await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                        await conn.commit()
                    except Exception:
                        pass
                else:
                    await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_type}"))
                    await conn.commit()
        except Exception as e:
            # Column might already exist or table does not exist yet
            pass
