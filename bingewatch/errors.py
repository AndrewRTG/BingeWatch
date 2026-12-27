"""Custom exceptions used across BingeWatch.

Having our own exception types lets the command line show a clear
message to the user instead of a raw Python traceback.
"""


class BingeWatchError(Exception):
    """Base class for every error raised on purpose by BingeWatch."""


class ValidationError(BingeWatchError):
    """Raised when a value typed by the user is not acceptable."""


class SeriesNotFoundError(BingeWatchError):
    """Raised when a series is not present in the database."""


class DuplicateSeriesError(BingeWatchError):
    """Raised when adding a series whose name already exists."""


class FetchError(BingeWatchError):
    """Raised when a web page cannot be downloaded or understood."""
