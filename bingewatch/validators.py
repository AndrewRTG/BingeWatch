"""Input validation helpers.

Each function checks one value typed by the user. It returns the
cleaned value when it is valid and raises ``ValidationError`` otherwise.
"""

import re
from datetime import datetime

from bingewatch.errors import ValidationError

MIN_SCORE = 0
MAX_SCORE = 10
TMDB_LINK_PATTERN = re.compile(
    r"^https?://(www\.)?themoviedb\.org/(tv|movie)/\d+"
)
EPISODE_PATTERN = re.compile(r"^S\d{1,2}E\d{1,3}$", re.IGNORECASE)
DATE_FORMAT = "%Y-%m-%d"


def validate_name(name):
    """Check that a series name is not empty.

    Args:
        name: The series name typed by the user.

    Returns:
        The name without surrounding spaces.
    """
    name = name.strip()
    if not name:
        raise ValidationError("The series name cannot be empty.")
    return name


def validate_link(link):
    """Check that a link points to a TMDB series or movie page.

    Args:
        link: A link such as ``https://www.themoviedb.org/tv/1396``.

    Returns:
        The link without surrounding spaces.
    """
    link = link.strip()
    if not TMDB_LINK_PATTERN.match(link):
        raise ValidationError(
            "Invalid TMDB link. Expected something like "
            "https://www.themoviedb.org/tv/1396 (series) or "
            "https://www.themoviedb.org/movie/603 (movie)"
        )
    return link


def is_movie_link(link):
    """Tell from a link whether it is a TMDB movie page.

    The link decides: ``/movie/<id>`` pages are movies and ``/tv/<id>``
    pages are series.

    Args:
        link: Any stored link.

    Returns:
        ``True`` for a TMDB movie link, ``False`` for everything else.
    """
    match = TMDB_LINK_PATTERN.match(link)
    return match is not None and match.group(2) == "movie"


def validate_score(score):
    """Check that a score is a whole number between 0 and 10.

    Args:
        score: The score as a string or a number.

    Returns:
        The score as an ``int``.
    """
    try:
        value = int(score)
    except (TypeError, ValueError):
        raise ValidationError(f"Score '{score}' is not a whole number.")
    if not MIN_SCORE <= value <= MAX_SCORE:
        raise ValidationError(
            f"Score must be between {MIN_SCORE} and {MAX_SCORE}."
        )
    return value


def validate_episode(episode):
    """Check that an episode code looks like ``S01E05``.

    Args:
        episode: The episode code typed by the user.

    Returns:
        The episode code in upper case.
    """
    episode = episode.strip().upper()
    if not EPISODE_PATTERN.match(episode):
        raise ValidationError(
            f"Invalid episode '{episode}'. Expected a format like S01E05."
        )
    return episode


def validate_date(date_text):
    """Check that a date is written as ``YYYY-MM-DD``.

    Args:
        date_text: The date typed by the user.

    Returns:
        The date text without surrounding spaces.
    """
    date_text = date_text.strip()
    try:
        datetime.strptime(date_text, DATE_FORMAT)
    except ValueError:
        raise ValidationError(
            f"Invalid date '{date_text}'. Expected format YYYY-MM-DD."
        )
    return date_text
