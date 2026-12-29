"""Tests for the episode logic."""

import unittest
from datetime import date

from bingewatch.episodes import Episode, find_new_episodes

TODAY = date(2025, 6, 1)


class FindNewEpisodesTests(unittest.TestCase):
    """Check which episodes count as new."""

    def setUp(self):
        """Create four aired episodes and one future episode."""
        self.episodes = [
            Episode(1, 1, "A", date(2025, 1, 1)),
            Episode(1, 2, "B", date(2025, 1, 8)),
            Episode(2, 1, "C", date(2025, 3, 1)),
            Episode(2, 2, "D", date(2025, 3, 8)),
            Episode(2, 3, "E", date(2025, 12, 1)),
        ]

    def test_after_last_watched(self):
        """Only aired episodes after the last watched one are new."""
        new = find_new_episodes(self.episodes, "S01E02", TODAY)
        self.assertEqual([e.code for e in new], ["S02E01", "S02E02"])

    def test_nothing_watched(self):
        """With no last episode, every aired episode is new."""
        self.assertEqual(len(find_new_episodes(self.episodes, None, TODAY)), 4)

    def test_season_order_beats_episode_number(self):
        """S02E01 comes after S01E09, even though 1 < 9."""
        new = find_new_episodes(self.episodes, "S01E09", TODAY)
        self.assertEqual(new[0].code, "S02E01")

    def test_up_to_date(self):
        """No new episodes when the last aired one was watched."""
        self.assertEqual(find_new_episodes(self.episodes, "S02E02", TODAY), [])


if __name__ == "__main__":
    unittest.main()
