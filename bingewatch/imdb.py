"""Download and read episode lists from IMDB.

Only the standard library is used: ``urllib`` to download pages,
``html.parser`` to find the data inside them and ``json`` to read it.

Modern IMDB pages carry their data in a ``<script id="__NEXT_DATA__">``
tag as JSON, so we extract that tag instead of scraping visible text.
"""

import json
import logging
import re
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser

from bingewatch.episodes import Episode
from bingewatch.errors import FetchError

USER_AGENT = "BingeWatch/0.2 (student project)"
TIMEOUT_SECONDS = 15
TITLE_ID = re.compile(r"/title/(tt\d+)")
DATA_SCRIPT_ID = "__NEXT_DATA__"

logger = logging.getLogger(__name__)


class DataScriptParser(HTMLParser):
    """Collect the text of the ``__NEXT_DATA__`` script tag."""

    def __init__(self):
        """Create a parser with no data found yet."""
        super().__init__()
        self._inside = False
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        """Remember when the data script tag starts.

        Args:
            tag: Name of the opened tag.
            attrs: List of ``(name, value)`` attribute pairs.
        """
        if tag == "script" and dict(attrs).get("id") == DATA_SCRIPT_ID:
            self._inside = True

    def handle_endtag(self, tag):
        """Remember when the data script tag ends.

        Args:
            tag: Name of the closed tag.
        """
        if tag == "script":
            self._inside = False

    def handle_data(self, data):
        """Keep the text found inside the data script tag.

        Args:
            data: Text between tags.
        """
        if self._inside:
            self.chunks.append(data)

    @property
    def text(self):
        """Return the JSON text found, or an empty string."""
        return "".join(self.chunks)


def build_season_url(imdb_link, season):
    """Build the IMDB episodes page address for one season.

    Args:
        imdb_link: Link to the series, validated earlier.
        season: Season number.

    Returns:
        The address of the season page.
    """
    title_id = TITLE_ID.search(imdb_link).group(1)
    return f"https://www.imdb.com/title/{title_id}/episodes/?season={season}"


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
        raise FetchError(f"IMDB answered HTTP {error.code} for {url}")
    except (urllib.error.URLError, TimeoutError) as error:
        raise FetchError(f"Could not reach {url}: {error}")


def extract_data(html):
    """Read the JSON data embedded in an IMDB page.

    Args:
        html: The page HTML.

    Returns:
        The decoded JSON (dictionaries and lists).

    Raises:
        FetchError: If the page has no readable data.
    """
    parser = DataScriptParser()
    parser.feed(html)
    if not parser.text:
        raise FetchError("The page has no episode data (blocked page?).")
    try:
        return json.loads(parser.text)
    except json.JSONDecodeError:
        raise FetchError("The episode data on the page is not valid JSON.")


def _find_dicts(node, required_key):
    """Yield every dictionary inside ``node`` that has a given key.

    Args:
        node: Any JSON value (dict, list or simple value).
        required_key: Key that the wanted dictionaries contain.

    Yields:
        The matching dictionaries, searched depth first.
    """
    if isinstance(node, dict):
        if required_key in node:
            yield node
        for value in node.values():
            yield from _find_dicts(value, required_key)
    elif isinstance(node, list):
        for item in node:
            yield from _find_dicts(item, required_key)


def _read_date(release):
    """Convert IMDB's release date object into a ``date``.

    Args:
        release: A dict like ``{"year": 2008, "month": 1, "day": 20}``
            or ``None``.

    Returns:
        A ``date``, or ``None`` when the date is missing or partial.
    """
    try:
        return date(release["year"], release["month"], release["day"])
    except (TypeError, KeyError, ValueError):
        return None


def parse_episodes(data):
    """Build ``Episode`` objects from the page data.

    Args:
        data: JSON data returned by ``extract_data``.

    Returns:
        A list of ``Episode`` objects found on the page.
    """
    episodes = []
    for item in _find_dicts(data, "releaseDate"):
        try:
            season = int(item["season"])
            number = int(item["episode"])
        except (KeyError, TypeError, ValueError):
            continue  # an unnumbered special: not a regular episode
        title = (item.get("titleText") or "")
        if isinstance(title, dict):
            title = title.get("text", "")
        episodes.append(Episode(season, number, title,
                                _read_date(item["releaseDate"])))
    return episodes


def parse_season_numbers(data):
    """List the season numbers a series has.

    Args:
        data: JSON data returned by ``extract_data``.

    Returns:
        A sorted list of season numbers (integers).
    """
    seasons = set()
    for item in _find_dicts(data, "value"):
        value = str(item["value"])
        if value.isdigit() and "text" in item:
            seasons.add(int(value))
    return sorted(seasons)


def get_episodes(imdb_link):
    """Download all episodes of a series.

    The first season page tells us how many seasons exist; then every
    season page is downloaded and parsed.

    Args:
        imdb_link: Link to the series on IMDB.

    Returns:
        A list of ``Episode`` objects for the whole series.

    Raises:
        FetchError: If a page cannot be downloaded or understood.
    """
    first = extract_data(fetch_html(build_season_url(imdb_link, 1)))
    seasons = parse_season_numbers(first) or [1]
    episodes = parse_episodes(first)
    for season in seasons:
        if season == 1:
            continue
        page = extract_data(fetch_html(build_season_url(imdb_link, season)))
        episodes.extend(parse_episodes(page))
    logger.info("Fetched %d episodes from %s", len(episodes), imdb_link)
    return episodes
