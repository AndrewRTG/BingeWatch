"""Command-line interface of BingeWatch.

This module reads the command typed by the user, validates it and calls
the matching database operation.

Usage examples::

    python -m bingewatch add "Breaking Bad" <tmdb-link> --score 9
    python -m bingewatch score "Breaking Bad" 9
    python -m bingewatch snooze "Breaking Bad"
    python -m bingewatch unsnooze "Breaking Bad"
    python -m bingewatch watched "Breaking Bad" S01E03
    python -m bingewatch check
    python -m bingewatch delete "Breaking Bad"
"""

import argparse
import logging
from datetime import date

from bingewatch import validators
from bingewatch.database import DEFAULT_DB_FILE, SeriesDatabase
from bingewatch.episodes import find_new_episodes
from bingewatch.errors import BingeWatchError, FetchError, ValidationError
from bingewatch.logger import setup_logging
from bingewatch.tmdb import get_episodes

logger = logging.getLogger(__name__)


def build_parser():
    """Create the argument parser with all the supported commands.

    Returns:
        A configured ``argparse.ArgumentParser``.
    """
    parser = argparse.ArgumentParser(
        prog="bingewatch",
        description="Track your favorite TV series.",
    )
    parser.add_argument(
        "--db", default=DEFAULT_DB_FILE,
        help="path of the database file (default: %(default)s)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a new series or movie")
    add.add_argument("name", help="name of the series or movie")
    add.add_argument("link", help="TMDB link of the series or movie")
    add.add_argument("--score", default=5, help="score 0-10 (default: 5)")
    add.add_argument("--episode", help="last watched episode, e.g. S01E05")
    add.add_argument("--date", help="last watch date, YYYY-MM-DD")

    delete = commands.add_parser("delete", help="delete a series")
    delete.add_argument("name", help="name of the series")

    score = commands.add_parser("score", help="update the score of a series")
    score.add_argument("name", help="name of the series")
    score.add_argument("value", help="new score, from 0 to 10")

    snooze = commands.add_parser("snooze", help="snooze a series")
    snooze.add_argument("name", help="name of the series")

    unsnooze = commands.add_parser("unsnooze", help="unsnooze a series")
    unsnooze.add_argument("name", help="name of the series")

    watched = commands.add_parser(
        "watched", help="record the last episode you watched")
    watched.add_argument("name", help="name of the series")
    watched.add_argument("episode", help="episode code, e.g. S01E05")

    commands.add_parser("check", help="find new episodes on TMDB")

    return parser


def handle_add(db, args):
    """Validate the arguments of ``add`` and store the new series.

    Args:
        db: The ``SeriesDatabase`` to write to.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    link = validators.validate_link(args.link)
    is_movie = validators.is_movie_link(link)
    score = validators.validate_score(args.score)
    episode = args.episode
    if episode is not None:
        if is_movie:
            raise ValidationError("A movie has no episodes to record.")
        episode = validators.validate_episode(episode)
    watch_date = args.date
    if watch_date is not None:
        watch_date = validators.validate_date(watch_date)
    db.add_series(name, link, score, episode, watch_date)
    kind = "movie" if is_movie else "series"
    return f"Added {kind} '{name}' with score {score}."


def handle_delete(db, args):
    """Delete a series.

    Args:
        db: The ``SeriesDatabase`` to modify.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    db.delete_series(name)
    return f"Deleted '{name}'."


def handle_score(db, args):
    """Change the score of a series.

    Args:
        db: The ``SeriesDatabase`` to modify.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    score = validators.validate_score(args.value)
    db.update_score(name, score)
    return f"Score of '{name}' is now {score}."


def handle_snooze(db, args):
    """Snooze a series so it is ignored in later phases.

    Args:
        db: The ``SeriesDatabase`` to modify.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    db.set_snoozed(name, True)
    return f"Snoozed '{name}'."


def handle_unsnooze(db, args):
    """Unsnooze a series.

    Args:
        db: The ``SeriesDatabase`` to modify.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    db.set_snoozed(name, False)
    return f"Unsnoozed '{name}'."


def handle_watched(db, args):
    """Save the last watched episode, dated today.

    Args:
        db: The ``SeriesDatabase`` to modify.
        args: Parsed command-line arguments.

    Returns:
        A message to show to the user.
    """
    name = validators.validate_name(args.name)
    episode = validators.validate_episode(args.episode)
    db.set_last_watched(name, episode, date.today().isoformat())
    return f"'{name}' is now watched up to {episode}."


def handle_check(db, args):
    """Look on TMDB for new episodes of every stored series.

    Movies have no episodes, so they are only mentioned. A series that
    cannot be fetched is reported and skipped, so one failure does not
    stop the check of the others.

    Args:
        db: The ``SeriesDatabase`` to read from.
        args: Parsed command-line arguments (unused).

    Returns:
        A report to show to the user.
    """
    lines = []
    for series in db.list_series():
        if validators.is_movie_link(series["link"]):
            lines.append(f"{series['name']}: movie, no episodes to check")
            continue
        try:
            episodes = get_episodes(series["link"])
        except FetchError as error:
            logger.error("Fetch failed for '%s': %s", series["name"], error)
            lines.append(f"{series['name']}: could not check ({error})")
            continue
        new = find_new_episodes(episodes, series["last_episode"])
        logger.info("'%s': %d new episodes", series["name"], len(new))
        lines.append(f"{series['name']}: {len(new)} new episode(s)")
        lines.extend(f"  {e.code}  {e.air_date}  {e.title}" for e in new)
    return "\n".join(lines) or "No series stored yet."


HANDLERS = {
    "add": handle_add,
    "delete": handle_delete,
    "score": handle_score,
    "snooze": handle_snooze,
    "unsnooze": handle_unsnooze,
    "watched": handle_watched,
    "check": handle_check,
}


def main(argv=None):
    """Run the program.

    Args:
        argv: List of arguments. ``None`` means use ``sys.argv``.

    Returns:
        The exit code: 0 on success, 1 when the command failed.
    """
    setup_logging()
    args = build_parser().parse_args(argv)
    db = SeriesDatabase(args.db)
    try:
        print(HANDLERS[args.command](db, args))
        return 0
    except BingeWatchError as error:
        logger.error("Command '%s' failed: %s", args.command, error)
        print(f"Error: {error}")
        return 1
    finally:
        db.close()
