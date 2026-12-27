"""Tests for the SQLite storage and the command-line commands."""

import unittest

from bingewatch.database import SeriesDatabase
from bingewatch.errors import DuplicateSeriesError, SeriesNotFoundError

LINK = "https://www.imdb.com/title/tt0903747/"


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


if __name__ == "__main__":
    unittest.main()
