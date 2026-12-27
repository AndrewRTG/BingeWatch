"""Tests for episode logic and the IMDB page parser."""

import json
import unittest
from datetime import date

from bingewatch import imdb
from bingewatch.episodes import Episode, find_new_episodes
from bingewatch.errors import FetchError

TODAY = date(2025, 6, 1)


def sample_page():
    """Build a small page that imitates IMDB's embedded JSON data.

    Returns:
        An HTML string with a ``__NEXT_DATA__`` script tag.
    """
    data = {"props": {"pageProps": {"contentData": {"section": {
        "seasons": [{"value": "1", "text": "1"}, {"value": "2", "text": "2"}],
        "episodes": {"items": [
            {"season": "1", "episode": "1", "titleText": "Pilot",
             "releaseDate": {"year": 2008, "month": 1, "day": 20}},
            {"season": "1", "episode": "2", "titleText": "Cat's in the Bag",
             "releaseDate": {"year": 2008, "month": 1, "day": 27}},
            {"season": "1", "episode": "3", "titleText": "Future",
             "releaseDate": {"year": 2099, "month": 1, "day": 1}},
            {"season": "1", "episode": "4", "titleText": "No date",
             "releaseDate": None},
        ]}}}}}}
    return ('<html><body><script id="__NEXT_DATA__" '
            f'type="application/json">{json.dumps(data)}</script>'
            '</body></html>')


class FindNewEpisodesTests(unittest.TestCase):
    """Check which episodes count as new."""

    def setUp(self):
        """Create four aired episodes and one future episode."""
        self.episodes = [
            Episode(1, 1, "A", date(2025, 1, 1)),
            Episode(1, 2, "B", date(2025, 1, 8)),
            Episode(2, 1, "C", date(2025, 3, 1)),
            Episode(2, 2, "D", date(2025, 3, 8)),
            Episode(2, 3, "E", date(2025, 12, 1)),
        ]

    def test_after_last_watched(self):
        """Only aired episodes after the last watched one are new."""
        new = find_new_episodes(self.episodes, "S01E02", TODAY)
        self.assertEqual([e.code for e in new], ["S02E01", "S02E02"])

    def test_nothing_watched(self):
        """With no last episode, every aired episode is new."""
        self.assertEqual(len(find_new_episodes(self.episodes, None, TODAY)), 4)

    def test_season_order_beats_episode_number(self):
        """S02E01 comes after S01E09, even though 1 < 9."""
        new = find_new_episodes(self.episodes, "S01E09", TODAY)
        self.assertEqual(new[0].code, "S02E01")

    def test_up_to_date(self):
        """No new episodes when the last aired one was watched."""
        self.assertEqual(find_new_episodes(self.episodes, "S02E02", TODAY), [])


class ImdbParserTests(unittest.TestCase):
    """Check reading episodes out of a page."""

    def test_parse_episodes(self):
        """Dates are read, and partial dates become None."""
        episodes = imdb.parse_episodes(imdb.extract_data(sample_page()))
        self.assertEqual(len(episodes), 4)
        self.assertEqual(episodes[0].air_date, date(2008, 1, 20))
        self.assertEqual(episodes[1].title, "Cat's in the Bag")
        self.assertIsNone(episodes[3].air_date)

    def test_season_numbers(self):
        """The season list is read from the page."""
        data = imdb.extract_data(sample_page())
        self.assertEqual(imdb.parse_season_numbers(data), [1, 2])

    def test_blocked_page(self):
        """A page without data raises FetchError."""
        with self.assertRaises(FetchError):
            imdb.extract_data("<html></html>")

    def test_season_url(self):
        """The season address uses the title id of the link."""
        url = imdb.build_season_url("https://www.imdb.com/title/tt0903747/", 2)
        self.assertTrue(url.endswith("/title/tt0903747/episodes/?season=2"))


if __name__ == "__main__":
    unittest.main()
