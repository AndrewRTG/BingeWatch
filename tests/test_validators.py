"""Tests for the input validators."""

import unittest

from bingewatch import validators
from bingewatch.errors import ValidationError


class ValidatorTests(unittest.TestCase):
    """Check accepted and rejected values of every validator."""

    def test_name_is_stripped(self):
        """Spaces around a name are removed."""
        self.assertEqual(validators.validate_name("  Lost "), "Lost")

    def test_empty_name_rejected(self):
        """An empty name raises ValidationError."""
        with self.assertRaises(ValidationError):
            validators.validate_name("   ")

    def test_link(self):
        """Only TMDB series and movie links are accepted."""
        for link in ("https://www.themoviedb.org/tv/1396",
                     "https://www.themoviedb.org/movie/603-the-matrix"):
            self.assertEqual(validators.validate_link(link), link)
        for bad in ("https://example.com",
                    "https://www.imdb.com/title/tt0903747/",
                    "https://www.themoviedb.org/person/287"):
            with self.assertRaises(ValidationError):
                validators.validate_link(bad)

    def test_movie_link_is_recognised(self):
        """/movie/ links are movies; everything else is not."""
        self.assertTrue(validators.is_movie_link(
            "https://www.themoviedb.org/movie/603-the-matrix"))
        self.assertFalse(validators.is_movie_link(
            "https://www.themoviedb.org/tv/1396"))
        self.assertFalse(validators.is_movie_link(
            "https://www.imdb.com/title/tt0903747/"))

    def test_score_range(self):
        """Scores must be whole numbers from 0 to 10."""
        self.assertEqual(validators.validate_score("7"), 7)
        for bad in ("11", "-1", "abc", "5.5"):
            with self.assertRaises(ValidationError):
                validators.validate_score(bad)

    def test_episode_format(self):
        """Episodes look like S01E05 and are upper-cased."""
        self.assertEqual(validators.validate_episode("s01e05"), "S01E05")
        with self.assertRaises(ValidationError):
            validators.validate_episode("episode 5")

    def test_date_format(self):
        """Dates must be real YYYY-MM-DD dates."""
        self.assertEqual(validators.validate_date("2025-01-31"), "2025-01-31")
        with self.assertRaises(ValidationError):
            validators.validate_date("2025-02-30")


if __name__ == "__main__":
    unittest.main()
