"""Priority and ordering of new episodes.

The user's score for a series decides how important its new episodes
are. This module has no network or database code, so it is easy to
test and to explain.
"""

from dataclasses import dataclass

from bingewatch.episodes import Episode

HIGH_MIN_SCORE = 8
MEDIUM_MIN_SCORE = 5
PRIORITY_HIGH = "high"
PRIORITY_MEDIUM = "medium"
PRIORITY_LOW = "low"


def priority_for_score(score):
    """Turn a score from 0 to 10 into a priority label.

    Args:
        score: The user's score for a series.

    Returns:
        ``"high"`` for 8-10, ``"medium"`` for 5-7, ``"low"`` below 5.
    """
    if score >= HIGH_MIN_SCORE:
        return PRIORITY_HIGH
    if score >= MEDIUM_MIN_SCORE:
        return PRIORITY_MEDIUM
    return PRIORITY_LOW


@dataclass
class RankedEpisode:
    """A new episode together with the series it belongs to.

    Attributes:
        series_name: Name of the series.
        score: The user's score for the series, from 0 to 10.
        episode: The new ``Episode``.
    """

    series_name: str
    score: int
    episode: Episode

    @property
    def priority(self):
        """Return the priority label of the series score."""
        return priority_for_score(self.score)


def rank_episodes(items):
    """Sort new episodes from the most to the least relevant.

    The highest score comes first. Episodes of series with the same
    score are grouped by series name, and inside a series they stay in
    watching order (season, then episode number).

    Args:
        items: A list of ``RankedEpisode`` objects.

    Returns:
        A new, sorted list of ``RankedEpisode`` objects.
    """
    return sorted(items, key=lambda item: (
        -item.score, item.series_name.lower(), item.episode.position))
