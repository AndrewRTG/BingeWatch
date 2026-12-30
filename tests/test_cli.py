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


def fake_episodes(*codes):
    """Build aired episodes from codes such as ``(1, 2)``.

    Args:
        *codes: ``(season, number)`` pairs.

    Returns:
        A list of ``Episode`` objects that aired yesterday.
    """
    yesterday = date.today() - timedelta(days=1)
    return [Episode(s, n, f"Title {s}x{n}", yesterday) for s, n in codes]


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

    def check(self, episodes=None, error=None):
        """Run ``check`` with a fake download.

        Args:
            episodes: Episodes every series download returns.
            error: A ``FetchError`` to raise instead of returning.

        Returns:
            The report text.
        """
        fake = mock.patch("bingewatch.cli.get_episodes",
                          return_value=episodes, side_effect=error)
        with fake:
            return cli.handle_check(self.db, None)

    def test_new_episodes_are_listed(self):
        """Aired episodes after the watched one appear in the report."""
        report = self.check(fake_episodes((1, 1), (1, 2)))
        self.assertIn("[medium 5] Lost  S01E02", report)
        self.assertNotIn("S01E01", report)

    def test_best_score_comes_first(self):
        """The series with the higher score is listed first."""
        cli.handle_add(self.db, add_args("Dark", TV))
        cli.handle_score(self.db, argparse.Namespace(name="Dark", value="9"))
        report = self.check(fake_episodes((1, 2)))
        self.assertLess(report.index("Dark"), report.index("Lost"))
        self.assertIn("[high 9] Dark", report)

    def test_snoozed_series_is_not_downloaded(self):
        """A snoozed series is skipped and counted."""
        cli.handle_snooze(self.db, argparse.Namespace(name="Lost"))
        with mock.patch("bingewatch.cli.get_episodes") as fetch:
            report = cli.handle_check(self.db, None)
        fetch.assert_not_called()
        self.assertNotIn("Lost  S", report)
        self.assertIn("(1 snoozed series skipped)", report)

    def test_unsnooze_brings_it_back(self):
        """After unsnooze the series is checked again."""
        cli.handle_snooze(self.db, argparse.Namespace(name="Lost"))
        cli.handle_unsnooze(self.db, argparse.Namespace(name="Lost"))
        self.assertIn("Lost  S01E02", self.check(fake_episodes((1, 2))))

    def test_movie_is_not_fetched(self):
        """Movies are mentioned but never downloaded."""
        with mock.patch("bingewatch.cli.get_episodes",
                        return_value=[]) as fetch:
            report = cli.handle_check(self.db, None)
        self.assertIn("Matrix: movie, no episodes to check", report)
        self.assertEqual(fetch.call_count, 1)

    def test_failed_fetch_is_reported(self):
        """A download error is reported instead of crashing."""
        with self.assertLogs("bingewatch.cli", level="ERROR"):
            report = self.check(error=FetchError("offline"))
        self.assertIn("Lost: could not check (offline)", report)

    def test_nothing_new(self):
        """The report says so when there are no new episodes."""
        self.assertIn("No new episodes.", self.check([]))

    def test_empty_database(self):
        """An empty database gets its own message."""
        empty = SeriesDatabase(":memory:")
        self.assertEqual(cli.handle_check(empty, None),
                         "No series stored yet.")
        empty.close()


if __name__ == "__main__":
    unittest.main()
