"""Download and read episode lists from The Movie Database (TMDB).

Only the standard library is used: ``urllib`` to download pages and
``html.parser`` to read them.

TMDB has one page per season (``/tv/<id>/season/<n>``). On that page
every episode is a ``<div class="card">`` that holds its season and
number, its title and its air date.
"""

import logging
import re
import urllib.error
import urllib.request
from datetime import datetime
from html.parser import HTMLParser

from bingewatch.episodes import Episode
from bingewatch.errors import FetchError

USER_AGENT = "BingeWatch/0.3 (student project)"
TIMEOUT_SECONDS = 15
SERIES_LINK = re.compile(r"^(https?://(?:www\.)?themoviedb\.org)/tv/(\d+)")
EPISODE_PATH = re.compile(r"/season/(\d+)/episode/(\d+)")
SEASON_PATH = re.compile(r"/season/(\d+)(?:$|[/?#])")
DATE_FORMAT = "%B %d, %Y"

logger = logging.getLogger(__name__)


class SeasonPageParser(HTMLParser):
    """Read the episode cards of one TMDB season page."""

    def __init__(self):
        """Create a parser that has not read any card yet."""
        super().__init__()
        self.episodes = []
        self._card = None
        self._reading = None

    def handle_starttag(self, tag, attrs):
        """Start a new episode, or start reading its title or date.

        Args:
            tag: Name of the opened tag.
            attrs: List of ``(name, value)`` attribute pairs.
        """
        attributes = dict(attrs)
        if tag == "div":
            match = EPISODE_PATH.search(attributes.get("data-url", ""))
            if match and "card" in attributes.get("class", "").split():
                self._finish_card()
                self._card = {"season": int(match.group(1)),
                              "number": int(match.group(2)),
                              "title": "", "date": ""}
        elif self._card is not None:
            if tag == "h3" and not self._card["title"]:
                self._reading = "title"
            elif (tag == "span" and attributes.get("class") == "date"
                  and not self._card["date"]):
                self._reading = "date"

    def handle_endtag(self, tag):
        """Stop reading when the title or date tag closes.

        Args:
            tag: Name of the closed tag.
        """
        if tag in ("h3", "span"):
            self._reading = None

    def handle_data(self, data):
        """Keep the text of the title or the date being read.

        Args:
            data: Text between tags.
        """
        if self._reading:
            self._card[self._reading] += data

    def close(self):
        """Finish the parsing and keep the last episode card."""
        super().close()
        self._finish_card()

    def _finish_card(self):
        """Turn the card read so far into an ``Episode`` and store it."""
        if self._card is None:
            return
        self.episodes.append(Episode(
            self._card["season"],
            self._card["number"],
            self._card["title"].strip(),
            parse_air_date(self._card["date"]),
        ))
        self._card = None


class SeasonLinkParser(HTMLParser):
    """Collect the season numbers that a page links to."""

    def __init__(self):
        """Create a parser that has not found any season yet."""
        super().__init__()
        self.seasons = set()

    def handle_starttag(self, tag, attrs):
        """Remember the season number of every season link.

        Args:
            tag: Name of the opened tag.
            attrs: List of ``(name, value)`` attribute pairs.
        """
        if tag != "a":
            return
        match = SEASON_PATH.search(dict(attrs).get("href") or "")
        if match:
            self.seasons.add(int(match.group(1)))


def parse_air_date(text):
    """Convert TMDB's date text, such as ``January 20, 2008``, to a date.

    Args:
        text: The date as shown on the page (may be empty).

    Returns:
        A ``date``, or ``None`` when the date is missing or unreadable.
    """
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError:
        return None


def parse_season_page(html):
    """Read all the episodes of one season page.

    Args:
        html: The HTML of a TMDB season page.

    Returns:
        A list of ``Episode`` objects in page order.
    """
    parser = SeasonPageParser()
    parser.feed(html)
    parser.close()
    return parser.episodes


def parse_season_numbers(html):
    """Work out how many regular seasons a series has.

    The series page links to its seasons. Season 0 holds the specials,
    so it is ignored, and the highest number found is the last season.

    Args:
        html: The HTML of a TMDB series page.

    Returns:
        A list ``[1, 2, ..., last]``, or ``[1]`` if no link was found.
    """
    parser = SeasonLinkParser()
    parser.feed(html)
    parser.close()
    last = max(parser.seasons, default=1)
    return list(range(1, last + 1))


def build_series_url(link):
    """Build the clean address of a series page.

    Args:
        link: Link to a TMDB series, such as
            ``https://www.themoviedb.org/tv/1396-breaking-bad``.

    Returns:
        The address without the optional name part, for example
        ``https://www.themoviedb.org/tv/1396``.

    Raises:
        FetchError: If the link is not a TMDB series link.
    """
    match = SERIES_LINK.match(link)
    if not match:
        raise FetchError(f"'{link}' is not a TMDB series link.")
    return f"{match.group(1)}/tv/{match.group(2)}"


def build_season_url(link, season):
    """Build the address of one season page.

    Args:
        link: Link to a TMDB series.
        season: Season number.

    Returns:
        The address of the season page.

    Raises:
        FetchError: If the link is not a TMDB series link.
    """
    return f"{build_series_url(link)}/season/{season}"


def fetch_html(url):
    """Download a page and return its HTML text.

    Args:
        url: Address of the page.

    Returns:
        The page as a string.

    Raises:
        FetchError: If the site refuses or cannot be reached.
    """
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept-Language": "en-US,en;q=0.9",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as page:
            return page.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        raise FetchError(f"TMDB answered HTTP {error.code} for {url}")
    except (urllib.error.URLError, TimeoutError) as error:
        raise FetchError(f"Could not reach {url}: {error}")


def get_episodes(link):
    """Download all episodes of a series.

    The series page tells us how many seasons exist; then every season
    page is downloaded and read.

    Args:
        link: Link to the series on TMDB.

    Returns:
        A list of ``Episode`` objects for the whole series.

    Raises:
        FetchError: If the link is wrong or a page cannot be downloaded.
    """
    series_page = fetch_html(build_series_url(link))
    episodes = []
    for season in parse_season_numbers(series_page):
        page = fetch_html(build_season_url(link, season))
        episodes.extend(parse_season_page(page))
    logger.info("Fetched %d episodes from %s", len(episodes), link)
    return episodes
