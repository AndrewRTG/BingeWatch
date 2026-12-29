"""Tests for the command-line commands, without internet or files."""

import argparse
import unittest
from datetime import date, timedelta
from unittest import mock

from bingewatch import cli
from bingewatch.database import SeriesDatabase
from bingewatch.episodes import Episode
from bingewatch.errors import FetchError, ValidationError

TV = "https://www.themoviedb.org/tv/1396"
MOVIE = "https://www.themoviedb.org/movie/603"


def add_args(name, link, episode=None):
    """Build the arguments ``add`` would receive.

    Args:
        name: Name of the entry.
        link: TMDB link.
        episode: Value of ``--episode`` or ``None``.

    Returns:
        An ``argparse.Namespace``.
    """
    return argparse.Namespace(name=name, link=link, score=5,
                              episode=episode, date=None)


class AddTests(unittest.TestCase):
    """Check the ``add`` command."""

    def setUp(self):
        """Create an empty in-memory database."""
        self.db = SeriesDatabase(":memory:")

    def tearDown(self):
        """Close the database."""
        self.db.close()

    def test_message_names_the_kind(self):
        """The reply says whether a series or a movie was added."""
        self.assertIn("series", cli.handle_add(self.db, add_args("Lost", TV)))
        self.assertIn("movie",
                      cli.handle_add(self.db, add_args("Matrix", MOVIE)))

    def test_movie_cannot_have_episode(self):
        """A movie has no episodes to record."""
        with self.assertRaises(ValidationError):
            cli.handle_add(
                self.db, add_args("Matrix", MOVIE, episode="S01E01"))


class CheckTests(unittest.TestCase):
    """Check the ``check`` command with fake downloads."""

    def setUp(self):
        """Create a database with a series and a movie."""
        self.db = SeriesDatabase(":memory:")
        cli.handle_add(self.db, add_args("Lost", TV, episode="S01E01"))
        cli.handle_add(self.db, add_args("Matrix", MOVIE))

    def tearDown(self):
        """Close the database."""
        self.db.close()

    def test_new_episodes_are_listed(self):
        """Aired episodes after the watched one appear in the report."""
        yesterday = date.today() - timedelta(days=1)
        fake = [Episode(1, 1, "Old", yesterday),
                Episode(1, 2, "Fresh", yesterday)]
        with mock.patch("bingewatch.cli.get_episodes", return_value=fake):
            report = cli.handle_check(self.db, None)
        self.assertIn("Lost: 1 new episode(s)", report)
        self.assertIn("S01E02", report)
        self.assertNotIn("S01E01", report)

    def test_movie_is_not_fetched(self):
        """Movies are mentioned but never downloaded."""
        with mock.patch("bingewatch.cli.get_episodes",
                        return_value=[]) as fetch:
            report = cli.handle_check(self.db, None)
        self.assertIn("Matrix: movie, no episodes to check", report)
        self.assertEqual(fetch.call_count, 1)

    def test_failed_fetch_is_reported(self):
        """A download error is reported instead of crashing."""
        with mock.patch("bingewatch.cli.get_episodes",
                        side_effect=FetchError("offline")):
            with self.assertLogs("bingewatch.cli", level="ERROR"):
                report = cli.handle_check(self.db, None)
        self.assertIn("Lost: could not check (offline)", report)


if __name__ == "__main__":
    unittest.main()
