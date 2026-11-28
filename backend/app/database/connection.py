"""
SmartLivestock Database Connection Configuration
Supports deterministic database selection (MySQL or SQLite), explicit environment-based
fallback control, path-anchored SQLite storage, and leak-free sanitized logging.
"""

import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Ensure backend/.env or application root .env is loaded
_PROJECT_ROOT = Path(__file__).resolve().parents[3]  # dbms cp directory
_BACKEND_DIR = Path(__file__).resolve().parents[2]   # backend directory
_ENV_FILE = _BACKEND_DIR / ".env"
if _ENV_FILE.is_file():
    load_dotenv(_ENV_FILE)
else:
    load_dotenv()

# Database credentials & targets
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "smartlivestock_db")

# Deterministic dialect & environment configuration
DB_ENGINE = os.getenv("DB_ENGINE", "auto").strip().lower()
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()

# Fallback policy: disabled by default in production; enabled by default in development
_FALLBACK_DEFAULT = "false" if ENVIRONMENT == "production" else "true"
ALLOW_SQLITE_FALLBACK = os.getenv("DB_FALLBACK_SQLITE", _FALLBACK_DEFAULT).strip().lower() in ("true", "1", "yes")

# SQLite configuration (anchored to dbms cp/smartlivestock.db regardless of process CWD)
_DEFAULT_SQLITE_PATH = (_PROJECT_ROOT / "smartlivestock.db").resolve()
SQLITE_DB_PATH = Path(os.getenv("SQLITE_DB_PATH", _DEFAULT_SQLITE_PATH)).resolve()
SQLITE_URL = f"sqlite:///{SQLITE_DB_PATH.as_posix()}"
MYSQL_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"

# Sanitized MySQL target string for logging without exposing DB_PASSWORD
_SANITIZED_MYSQL_TARGET = f"{DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# State indicators
USE_SQLITE = False
ACTIVE_DB_DIALECT = "sqlite"
ACTIVE_DB_TARGET = str(SQLITE_DB_PATH)


def init_engine():
    """Initialize database engine based on explicit DB_ENGINE setting and fallback rules."""
    global USE_SQLITE, ACTIVE_DB_DIALECT, ACTIVE_DB_TARGET

    if DB_ENGINE == "sqlite":
        USE_SQLITE = True
        ACTIVE_DB_DIALECT = "sqlite"
        ACTIVE_DB_TARGET = str(SQLITE_DB_PATH)
        print(f"[Database] Active database: SQLite ({SQLITE_DB_PATH.name}) [Configured via DB_ENGINE=sqlite]")
        return create_engine(
            SQLITE_URL,
            connect_args={"check_same_thread": False}
        )

    # For 'mysql' or 'auto': attempt MySQL connection first
    try:
        mysql_engine = create_engine(
            MYSQL_URL,
            pool_size=10,
            max_overflow=20,
            pool_recycle=3600,
            connect_args={"connect_timeout": 3}
        )
        with mysql_engine.connect() as conn:
            pass
        USE_SQLITE = False
        ACTIVE_DB_DIALECT = "mysql"
        ACTIVE_DB_TARGET = _SANITIZED_MYSQL_TARGET
        print(f"[Database] Successfully connected to MySQL database: {_SANITIZED_MYSQL_TARGET}")
        return mysql_engine
    except Exception as exc:
        if not ALLOW_SQLITE_FALLBACK:
            err_msg = (
                f"[Database Error] Connection to MySQL database ({_SANITIZED_MYSQL_TARGET}) failed: {exc}.\n"
                f"Silent fallback to SQLite is DISABLED (ENVIRONMENT='{ENVIRONMENT}', DB_FALLBACK_SQLITE={ALLOW_SQLITE_FALLBACK}).\n"
                f"Refusing to fall back to an independent SQLite file to prevent split-brain data corruption.\n"
                f"Action required: Check MySQL service status and credentials in backend/.env."
            )
            print(err_msg)
            raise ConnectionError(err_msg) from exc

        # Development fallback with prominent, informative warnings
        USE_SQLITE = True
        ACTIVE_DB_DIALECT = "sqlite"
        ACTIVE_DB_TARGET = str(SQLITE_DB_PATH)
        sqlite_engine = create_engine(
            SQLITE_URL,
            connect_args={"check_same_thread": False}
        )
        print(f"[Database Warning] MySQL connection failed ({exc}).")
        print(f"[Database Warning] Falling back to local development SQLite database: {SQLITE_DB_PATH.name}")
        print(f"[Database Notice] Notice: SQLite ({SQLITE_DB_PATH.name}) and MySQL ({_SANITIZED_MYSQL_TARGET}) are completely independent. Changes in SQLite do NOT sync to MySQL.")
        return sqlite_engine


engine = init_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency for obtaining database sessions per HTTP request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

