"""Logging setup for BingeWatch.

Every operation and every error is written to a log file so that it can
be reviewed later.
"""

import logging

LOG_FILE = "bingewatch.log"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"


def setup_logging(log_file=LOG_FILE):
    """Configure the root logger to write into a file.

    Args:
        log_file: Path of the file that receives the log lines.

    Returns:
        The logger named ``bingewatch``.
    """
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format=LOG_FORMAT,
        encoding="utf-8",
    )
    return logging.getLogger("bingewatch")
