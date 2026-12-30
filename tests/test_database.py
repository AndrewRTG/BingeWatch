"""Tests for the SQLite storage and the command-line commands."""

import os
import sqlite3
import tempfile
import unittest

from bingewatch.database import SeriesDatabase
from bingewatch.errors import DuplicateSeriesError, SeriesNotFoundError

LINK = "https://www.themoviedb.org/tv/1396"


class DatabaseTests(unittest.TestCase):
    """Check every database operation on a temporary database."""

    def setUp(self):
        """Create an empty in-memory database for each test."""
        self.db = SeriesDatabase(":memory:")

    def tearDown(self):
        """Close the database."""
        self.db.close()

    def test_add_and_get(self):
        """A stored series can be read back."""
        self.db.add_series("Breaking Bad", LINK, 9, "S01E01", "2025-01-01")
        row = self.db.get_series("Breaking Bad")
        self.assertEqual(row["score"], 9)
        self.assertEqual(row["last_episode"], "S01E01")
        self.assertEqual(row["snoozed"], 0)

    def test_duplicate_rejected(self):
        """Names are unique, ignoring case."""
        self.db.add_series("Lost", LINK)
        with self.assertRaises(DuplicateSeriesError):
            self.db.add_series("LOST", LINK)

    def test_update_score(self):
        """Updating the score changes the stored value."""
        self.db.add_series("Lost", LINK)
        self.db.update_score("Lost", 8)
        self.assertEqual(self.db.get_series("Lost")["score"], 8)

    def test_snooze_and_unsnooze(self):
        """Snooze flag can be switched on and off."""
        self.db.add_series("Lost", LINK)
        self.db.set_snoozed("Lost", True)
        self.assertEqual(self.db.get_series("Lost")["snoozed"], 1)
        self.db.set_snoozed("Lost", False)
        self.assertEqual(self.db.get_series("Lost")["snoozed"], 0)

    def test_set_last_watched(self):
        """Watching an episode stores the code and the date."""
        self.db.add_series("Lost", LINK)
        self.db.set_last_watched("Lost", "S02E03", "2025-05-01")
        row = self.db.get_series("Lost")
        self.assertEqual(row["last_episode"], "S02E03")
        self.assertEqual(row["last_watch_date"], "2025-05-01")
        with self.assertRaises(SeriesNotFoundError):
            self.db.set_last_watched("Nope", "S01E01", "2025-05-01")

    def test_list_can_leave_out_snoozed(self):
        """Snoozed series are hidden when asked."""
        self.db.add_series("Lost", LINK)
        self.db.add_series("Dark", LINK)
        self.db.set_snoozed("Dark", True)
        self.assertEqual(len(self.db.list_series()), 2)
        names = [r["name"] for r in self.db.list_series(include_snoozed=False)]
        self.assertEqual(names, ["Lost"])

    def test_delete(self):
        """A deleted series disappears."""
        self.db.add_series("Lost", LINK)
        self.db.delete_series("Lost")
        self.assertIsNone(self.db.get_series("Lost"))

    def test_missing_series(self):
        """Operations on unknown series raise SeriesNotFoundError."""
        with self.assertRaises(SeriesNotFoundError):
            self.db.delete_series("Nope")
        with self.assertRaises(SeriesNotFoundError):
            self.db.update_score("Nope", 3)
        with self.assertRaises(SeriesNotFoundError):
            self.db.set_snoozed("Nope", True)


class UpgradeTests(unittest.TestCase):
    """Check that a database from Phase 1 or 2 keeps working."""

    def test_old_table_is_upgraded(self):
        """imdb_link is renamed to link and rows are kept."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "old.db")
            old = sqlite3.connect(path)
            old.execute(
                "CREATE TABLE series (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                " name TEXT NOT NULL UNIQUE COLLATE NOCASE,"
                " imdb_link TEXT NOT NULL, last_episode TEXT,"
                " last_watch_date TEXT, score INTEGER NOT NULL DEFAULT 5,"
                " snoozed INTEGER NOT NULL DEFAULT 0)")
            old.execute("INSERT INTO series (name, imdb_link, score) "
                        "VALUES ('Breaking Bad', 'old-link', 9)")
            old.commit()
            old.close()
            db = SeriesDatabase(path)
            row = db.get_series("Breaking Bad")
            db.close()
        self.assertEqual(row["link"], "old-link")
        self.assertEqual(row["score"], 9)


if __name__ == "__main__":
    unittest.main()
