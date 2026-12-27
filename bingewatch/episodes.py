"""Episode data and the logic that finds new episodes.

This module has no network code: it only works with plain Python
objects, which makes it easy to test and to explain.
"""

import re
from dataclasses import dataclass
from datetime import date
from typing import Optional

EPISODE_CODE = re.compile(r"^S(\d+)E(\d+)$")


@dataclass
class Episode:
    """One episode of a TV series.

    Attributes:
        season: Season number, starting at 1.
        number: Episode number inside the season.
        title: Title of the episode (may be empty).
        air_date: Date the episode aired, or ``None`` if unknown.
    """

    season: int
    number: int
    title: str = ""
    air_date: Optional[date] = None

    @property
    def code(self):
        """Return the episode code, for example ``S01E05``."""
        return f"S{self.season:02d}E{self.number:02d}"

    @property
    def position(self):
        """Return ``(season, number)``, used to compare episodes."""
        return (self.season, self.number)


def parse_episode_code(code):
    """Turn an episode code such as ``S01E05`` into ``(1, 5)``.

    Args:
        code: An episode code already checked by the validators.

    Returns:
        A ``(season, number)`` tuple of integers.
    """
    match = EPISODE_CODE.match(code.upper())
    return int(match.group(1)), int(match.group(2))


def find_new_episodes(episodes, last_episode, today=None):
    """Select the episodes the user has not watched yet.

    An episode is new when it comes after ``last_episode`` and it has
    already aired (episodes with no date or a future date are skipped).

    Args:
        episodes: A list of ``Episode`` objects of one series.
        last_episode: Code of the last watched episode, or ``None``
            when nothing was watched yet.
        today: The current date; defaults to the real date. Tests pass
            a fixed value.

    Returns:
        A list of new ``Episode`` objects in watching order.
    """
    today = today or date.today()
    last = parse_episode_code(last_episode) if last_episode else (0, 0)
    new = [
        episode for episode in episodes
        if episode.position > last
        and episode.air_date is not None
        and episode.air_date <= today
    ]
    return sorted(new, key=lambda episode: episode.position)
