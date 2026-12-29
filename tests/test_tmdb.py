"""Tests for reading TMDB pages (no internet needed)."""

import unittest
from datetime import date

from bingewatch import tmdb
from bingewatch.errors import FetchError

CARD = """
<div class="card" data-object-id="abc" data-url="{path}">
  <div class="episode closed"><div class="wrapper"><div class="info">
    <div class="title"><div class="wrapper">
      <span class="episode_number">{number}</span>
      <div class="episode_title">
        <h3><a class="no_click open" data-season-number="{season}"
           data-episode-number="{number}" href="{path}">{title}</a></h3>
        <div class="flex"><div class="date">
          <span class="date">{when}</span>
          <span class="runtime">59m</span>
        </div></div>
      </div>
    </div></div>
    <div class="overview"><p>Some text.</p></div>
  </div></div></div>
</div>
"""


def card(season, number, title, when):
    """Build one episode card imitating the real TMDB markup.

    Args:
        season: Season number.
        number: Episode number.
        title: Episode title (HTML text, so ``&amp;`` is allowed).
        when: Date text such as ``January 20, 2008``, or ``""``.

    Returns:
        The HTML of the card.
    """
    path = f"/tv/1396-breaking-bad/season/{season}/episode/{number}"
    return CARD.format(path=path, season=season, number=number,
                       title=title, when=when)


SEASON_PAGE = (
    "<html><body><div class='episode_list'>"
    + card(1, 1, "Pilot", "January 20, 2008")
    + card(1, 2, "Cat&amp;Mouse", "January 27, 2008")
    + card(1, 3, "Not announced", "")
    + "</div></body></html>"
)

SERIES_PAGE = (
    '<a href="/tv/1396-breaking-bad/season/0">Specials</a>'
    '<a href="/tv/1396-breaking-bad/season/5">Last season</a>'
    '<a href="/tv/1396-breaking-bad/cast">Cast</a>'
)


class SeasonPageTests(unittest.TestCase):
    """Check reading episodes out of a season page."""

    def test_episodes_are_read(self):
        """Every card becomes an episode with season and number."""
        episodes = tmdb.parse_season_page(SEASON_PAGE)
        self.assertEqual([e.code for e in episodes],
                         ["S01E01", "S01E02", "S01E03"])

    def test_title_and_date(self):
        """Titles are decoded and dates become real dates."""
        episodes = tmdb.parse_season_page(SEASON_PAGE)
        self.assertEqual(episodes[0].title, "Pilot")
        self.assertEqual(episodes[0].air_date, date(2008, 1, 20))
        self.assertEqual(episodes[1].title, "Cat&Mouse")

    def test_missing_date(self):
        """An episode without a date gets None."""
        self.assertIsNone(tmdb.parse_season_page(SEASON_PAGE)[2].air_date)

    def test_page_without_episodes(self):
        """A page with no cards gives an empty list."""
        self.assertEqual(tmdb.parse_season_page("<html></html>"), [])


class SeriesPageTests(unittest.TestCase):
    """Check the season list and the addresses."""

    def test_season_numbers(self):
        """Seasons go from 1 to the highest linked one; 0 is ignored."""
        self.assertEqual(tmdb.parse_season_numbers(SERIES_PAGE),
                         [1, 2, 3, 4, 5])

    def test_no_season_links(self):
        """Without links we assume a single season."""
        self.assertEqual(tmdb.parse_season_numbers("<html></html>"), [1])

    def test_season_url_drops_the_name(self):
        """The slug after the id is not needed in the address."""
        url = tmdb.build_season_url(
            "https://www.themoviedb.org/tv/1396-breaking-bad", 2)
        self.assertEqual(url, "https://www.themoviedb.org/tv/1396/season/2")

    def test_movie_link_is_not_a_series(self):
        """Season addresses cannot be built from a movie link."""
        with self.assertRaises(FetchError):
            tmdb.build_season_url("https://www.themoviedb.org/movie/603", 1)

    def test_air_date_formats(self):
        """Unreadable dates become None."""
        self.assertEqual(tmdb.parse_air_date(" March 8, 2009 "),
                         date(2009, 3, 8))
        self.assertIsNone(tmdb.parse_air_date("soon"))


if __name__ == "__main__":
    unittest.main()
