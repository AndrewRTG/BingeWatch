"""Tests for priorities and the ordering of new episodes."""

import unittest
from datetime import date

from bingewatch.episodes import Episode
from bingewatch.ranking import RankedEpisode, priority_for_score, rank_episodes


def item(name, score, season, number):
    """Build a ``RankedEpisode`` for a test.

    Args:
        name: Series name.
        score: Series score.
        season: Season number of the episode.
        number: Episode number.

    Returns:
        A ``RankedEpisode``.
    """
    episode = Episode(season, number, "", date.today())
    return RankedEpisode(name, score, episode)


class PriorityTests(unittest.TestCase):
    """Check the score to priority rule."""

    def test_tiers(self):
        """8-10 is high, 5-7 is medium, 0-4 is low."""
        expected = {10: "high", 8: "high", 7: "medium", 5: "medium",
                    4: "low", 0: "low"}
        for score, priority in expected.items():
            self.assertEqual(priority_for_score(score), priority)

    def test_priority_follows_the_series_score(self):
        """A ranked episode reports the priority of its score."""
        self.assertEqual(item("A", 9, 1, 1).priority, "high")


class RankTests(unittest.TestCase):
    """Check the order of ranked episodes."""

    def test_highest_score_first(self):
        """Episodes of the best-scored series come first."""
        ranked = rank_episodes([item("Low", 3, 1, 1), item("Top", 9, 1, 1),
                                item("Mid", 6, 1, 1)])
        self.assertEqual([r.series_name for r in ranked],
                         ["Top", "Mid", "Low"])

    def test_same_score_grouped_by_name(self):
        """Equal scores: series are alphabetical, never interleaved."""
        ranked = rank_episodes([item("Beta", 7, 1, 1), item("Alpha", 7, 1, 2),
                                item("Beta", 7, 1, 2), item("Alpha", 7, 1, 1)])
        order = [(r.series_name, r.episode.number) for r in ranked]
        self.assertEqual(
            order, [("Alpha", 1), ("Alpha", 2), ("Beta", 1), ("Beta", 2)])

    def test_watching_order_inside_a_series(self):
        """S02E01 comes after S01E09 inside the same series."""
        ranked = rank_episodes([item("A", 5, 2, 1), item("A", 5, 1, 9)])
        self.assertEqual([r.episode.code for r in ranked],
                         ["S01E09", "S02E01"])

    def test_input_is_not_changed(self):
        """The original list keeps its order."""
        items = [item("B", 1, 1, 1), item("A", 9, 1, 1)]
        rank_episodes(items)
        self.assertEqual(items[0].series_name, "B")


if __name__ == "__main__":
    unittest.main()
