"""
Automated Test Suite for Database Configuration, Reliability & Tenant Isolation
Validates:
1. SQLite path anchoring to dbms cp/smartlivestock.db
2. Explicit DB_ENGINE='sqlite' selection
3. Fail-fast behavior in production (disallowed silent fallback to SQLite)
4. Development fallback behavior with descriptive warnings
5. Password sanitization in logs
6. Existing development database integrity (records untouched)
7. Isolation of test suite databases (in-memory sqlite)
8. Verification of Poultry enum limitation in existing livestock model
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
import sqlite3

# Ensure workspace root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.database import connection
from backend.test_db_config import create_test_db
from backend.app.models.all_models import Livestock


class TestDatabaseReliability(unittest.TestCase):

    def test_01_sqlite_path_anchored_correctly(self):
        """SQLite database path must be absolute and anchored to dbms cp root."""
        self.assertTrue(connection.SQLITE_DB_PATH.is_absolute())
        self.assertEqual(connection.SQLITE_DB_PATH.name, "smartlivestock.db")
        # Must resolve to dbms cp/smartlivestock.db
        expected_parent = Path(__file__).resolve().parents[1]
        self.assertEqual(connection.SQLITE_DB_PATH.parent, expected_parent)

    def test_02_sqlite_explicit_selection(self):
        """When DB_ENGINE='sqlite', engine connects directly to SQLite without attempting MySQL."""
        with patch.dict(os.environ, {"DB_ENGINE": "sqlite"}):
            with patch("backend.app.database.connection.DB_ENGINE", "sqlite"):
                with patch("backend.app.database.connection.create_engine") as mock_create:
                    mock_create.return_value = MagicMock()
                    engine = connection.init_engine()
                    mock_create.assert_called_once_with(
                        connection.SQLITE_URL,
                        connect_args={"check_same_thread": False}
                    )

    def test_03_mysql_fallback_disabled_in_production(self):
        """In production mode or when DB_FALLBACK_SQLITE=false, MySQL failure raises ConnectionError."""
        with patch.dict(os.environ, {"ENVIRONMENT": "production", "DB_FALLBACK_SQLITE": "false"}):
            with patch("backend.app.database.connection.ALLOW_SQLITE_FALLBACK", False):
                with patch("backend.app.database.connection.DB_ENGINE", "mysql"):
                    with patch("backend.app.database.connection.create_engine", side_effect=Exception("Mock MySQL timeout")):
                        with self.assertRaises(ConnectionError) as ctx:
                            connection.init_engine()
                        self.assertIn("Silent fallback to SQLite is DISABLED", str(ctx.exception))
                        self.assertIn("Refusing to fall back", str(ctx.exception))

    def test_04_mysql_fallback_enabled_in_development(self):
        """In development mode, MySQL failure triggers fallback to development SQLite with notice."""
        with patch("backend.app.database.connection.ALLOW_SQLITE_FALLBACK", True):
            with patch("backend.app.database.connection.DB_ENGINE", "auto"):
                with patch("backend.app.database.connection.create_engine") as mock_create:
                    # First call (MySQL) fails, second call (SQLite) succeeds
                    mock_sqlite_engine = MagicMock()
                    mock_create.side_effect = [Exception("Mock Access Denied"), mock_sqlite_engine]
                    engine = connection.init_engine()
                    self.assertTrue(connection.USE_SQLITE)
                    self.assertEqual(connection.ACTIVE_DB_DIALECT, "sqlite")

    def test_05_sanitized_logging_does_not_leak_password(self):
        """Sanitized connection strings must not contain the raw password."""
        self.assertNotIn(connection.DB_PASSWORD, connection._SANITIZED_MYSQL_TARGET)
        self.assertIn(connection.DB_USER, connection._SANITIZED_MYSQL_TARGET)
        self.assertIn(connection.DB_HOST, connection._SANITIZED_MYSQL_TARGET)

    def test_06_existing_sqlite_records_intact(self):
        """Existing development database records must be present and unmodified."""
        self.assertTrue(connection.SQLITE_DB_PATH.is_file(), f"Missing db: {connection.SQLITE_DB_PATH}")
        conn = sqlite3.connect(connection.SQLITE_DB_PATH)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            self.assertGreaterEqual(user_count, 5, "Users table unexpectedly modified or deleted!")

            cursor.execute("SELECT COUNT(*) FROM livestock")
            livestock_count = cursor.fetchone()[0]
            self.assertGreaterEqual(livestock_count, 80, "Livestock records unexpectedly modified or deleted!")
        finally:
            conn.close()

    def test_07_test_suites_use_in_memory_db(self):
        """Unit test suites must use in-memory SQLite to prevent modifying real development data."""
        test_engine, TestSessionLocal, seed_info = create_test_db()
        try:
            self.assertEqual(str(test_engine.url), "sqlite:///:memory:")
            session = TestSessionLocal()
            try:
                # Query seeded livestock in the test DB
                test_livestock = session.query(Livestock).all()
                self.assertGreaterEqual(len(test_livestock), 6)
            finally:
                session.close()
        finally:
            test_engine.dispose()

    def test_08_poultry_species_enum_included(self):
        """Verify that livestock model species column now includes Poultry alongside other species."""
        species_col = Livestock.__table__.columns.get("species")
        self.assertIsNotNone(species_col)
        # Check enum values
        enum_values = list(species_col.type.enums)
        self.assertIn("Cow", enum_values)
        self.assertIn("Buffalo", enum_values)
        self.assertIn("Goat", enum_values)
        self.assertIn("Sheep", enum_values)
        # Poultry must now be in the schema enum (added in Phase 6)
        self.assertIn("Poultry", enum_values)
    def test_09_migration_idempotency_and_safety(self):
        """Verify that migrate_livestock_species_enum executes safely and idempotently."""
        from backend.setup_db import migrate_livestock_species_enum

        # On SQLite engine, verify it safely skips ALTER TABLE and reports dialect
        test_engine, _, _ = create_test_db()
        try:
            res1 = migrate_livestock_species_enum(test_engine)
            self.assertEqual(res1["status"], "skipped")
            self.assertEqual(res1["dialect"], "sqlite")

            # Calling a second time must also succeed idempotently
            res2 = migrate_livestock_species_enum(test_engine)
            self.assertEqual(res2["status"], "skipped")
        finally:
            test_engine.dispose()

        # Test MySQL branch logic via mock
        mock_mysql_engine = MagicMock()
        mock_mysql_engine.dialect.name = "mysql"
        mock_conn = MagicMock()
        mock_mysql_engine.connect.return_value.__enter__.return_value = mock_conn

        # Case A: Column already contains Poultry -> already_applied
        mock_conn.execute.return_value.fetchone.return_value = ("enum('Cow','Buffalo','Goat','Sheep','Poultry')",)
        res_already = migrate_livestock_species_enum(mock_mysql_engine)
        self.assertEqual(res_already["status"], "already_applied")

        # Case B: Column does not yet contain Poultry -> executes ALTER TABLE and returns applied
        mock_conn.execute.return_value.fetchone.return_value = ("enum('Cow','Buffalo','Goat','Sheep')",)
        res_applied = migrate_livestock_species_enum(mock_mysql_engine)
        self.assertEqual(res_applied["status"], "applied")
        self.assertTrue(mock_conn.commit.called)


if __name__ == "__main__":
    unittest.main()

