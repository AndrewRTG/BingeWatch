"""SQLite storage for the tracked series.

The ``SeriesDatabase`` class hides all the SQL, so the rest of the
program only talks in terms of "add a series", "delete a series", etc.
"""

import logging
import sqlite3

from bingewatch.errors import DuplicateSeriesError, SeriesNotFoundError

DEFAULT_DB_FILE = "bingewatch.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS series (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    link            TEXT    NOT NULL,
    last_episode    TEXT,
    last_watch_date TEXT,
    score           INTEGER NOT NULL DEFAULT 5,
    snoozed         INTEGER NOT NULL DEFAULT 0
)
"""

logger = logging.getLogger(__name__)


class SeriesDatabase:
    """Persistent collection of TV series stored in a SQLite file."""

    def __init__(self, path=DEFAULT_DB_FILE):
        """Open (and create if needed) the database file.

        Args:
            path: Location of the SQLite file. Use ``":memory:"`` for a
                temporary database, handy in tests.
        """
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(CREATE_TABLE_SQL)
        self._upgrade_old_table()
        self.connection.commit()

    def _upgrade_old_table(self):
        """Bring a database made by an older version up to date.

        Phase 1 and 2 stored the link in a column called ``imdb_link``.
        Rows are kept; only the column is renamed. On a new database
        this does nothing.
        """
        columns = [row["name"] for row in
                   self.connection.execute("PRAGMA table_info(series)")]
        if "imdb_link" in columns:
            self.connection.execute(
                "ALTER TABLE series RENAME COLUMN imdb_link TO link")

    def close(self):
        """Close the connection to the database file."""
        self.connection.close()

    def add_series(self, name, link, score=5,
                   last_episode=None, last_watch_date=None):
        """Insert a new series or movie.

        Args:
            name: Unique name of the entry (case-insensitive).
            link: Link to its TMDB page.
            score: How much the user likes it, from 0 to 10.
            last_episode: Last watched episode such as ``S01E05``.
            last_watch_date: Date of the last watch, ``YYYY-MM-DD``.

        Raises:
            DuplicateSeriesError: If the name is already stored.
        """
        try:
            self.connection.execute(
                "INSERT INTO series "
                "(name, link, last_episode, last_watch_date, score) "
                "VALUES (?, ?, ?, ?, ?)",
                (name, link, last_episode, last_watch_date, score),
            )
        except sqlite3.IntegrityError:
            raise DuplicateSeriesError(f"'{name}' is already tracked.")
        self.connection.commit()
        logger.info("Added series '%s' with score %s", name, score)

    def delete_series(self, name):
        """Remove a series.

        Args:
            name: Name of the series to remove.

        Raises:
            SeriesNotFoundError: If the series does not exist.
        """
        cursor = self.connection.execute(
            "DELETE FROM series WHERE name = ?", (name,)
        )
        self._require_change(cursor, name)
        logger.info("Deleted series '%s'", name)

    def update_score(self, name, score):
        """Change the score of a series.

        Args:
            name: Name of the series.
            score: The new score, from 0 to 10.

        Raises:
            SeriesNotFoundError: If the series does not exist.
        """
        cursor = self.connection.execute(
            "UPDATE series SET score = ? WHERE name = ?", (score, name)
        )
        self._require_change(cursor, name)
        logger.info("Score of '%s' set to %s", name, score)

    def set_snoozed(self, name, snoozed):
        """Snooze or unsnooze a series.

        Args:
            name: Name of the series.
            snoozed: ``True`` to snooze it, ``False`` to unsnooze it.

        Raises:
            SeriesNotFoundError: If the series does not exist.
        """
        cursor = self.connection.execute(
            "UPDATE series SET snoozed = ? WHERE name = ?",
            (int(snoozed), name),
        )
        self._require_change(cursor, name)
        state = "snoozed" if snoozed else "unsnoozed"
        logger.info("Series '%s' %s", name, state)

    def set_last_watched(self, name, episode, watch_date):
        """Record the last episode the user watched.

        Args:
            name: Name of the series.
            episode: Episode code such as ``S01E05``.
            watch_date: Date of the watch, ``YYYY-MM-DD``.

        Raises:
            SeriesNotFoundError: If the series does not exist.
        """
        cursor = self.connection.execute(
            "UPDATE series SET last_episode = ?, last_watch_date = ? "
            "WHERE name = ?",
            (episode, watch_date, name),
        )
        self._require_change(cursor, name)
        logger.info("Series '%s' watched up to %s", name, episode)

    def get_series(self, name):
        """Find one series by name.

        Args:
            name: Name of the series (case-insensitive).

        Returns:
            A ``sqlite3.Row`` with the series columns, or ``None``.
        """
        return self.connection.execute(
            "SELECT * FROM series WHERE name = ?", (name,)
        ).fetchone()

    def list_series(self, include_snoozed=True):
        """Return the stored series, sorted by name.

        Args:
            include_snoozed: When ``False``, snoozed series are left out.

        Returns:
            A list of ``sqlite3.Row`` objects.
        """
        sql = "SELECT * FROM series"
        if not include_snoozed:
            sql += " WHERE snoozed = 0"
        return self.connection.execute(sql + " ORDER BY name").fetchall()

    def _require_change(self, cursor, name):
        """Commit a change, or fail if no row was touched.

        Args:
            cursor: The cursor returned by the DELETE/UPDATE statement.
            name: Series name, used in the error message.

        Raises:
            SeriesNotFoundError: If the statement changed no rows.
        """
        if cursor.rowcount == 0:
            raise SeriesNotFoundError(f"'{name}' is not tracked.")
        self.connection.commit()
