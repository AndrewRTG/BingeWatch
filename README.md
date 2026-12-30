# BingeWatch

Command-line tool that tracks your favorite TV series in a local SQLite
database. It uses only the Python standard library.

## Project layout

| File | Purpose |
|------|---------|
| `bingewatch/cli.py` | Reads commands and prints results |
| `bingewatch/database.py` | SQLite storage (`SeriesDatabase`) |
| `bingewatch/tmdb.py` | Downloads and parses TMDB episode pages |
| `bingewatch/episodes.py` | Episode data and new-episode detection |
| `bingewatch/ranking.py` | Priority by score and ordering of new episodes |
| `bingewatch/validators.py` | Checks user input |
| `bingewatch/errors.py` | Custom exceptions |
| `bingewatch/logger.py` | Writes `bingewatch.log` |
| `tests/` | Unit tests |

## Usage (Phase 1)

```
python -m bingewatch add "Breaking Bad" https://www.themoviedb.org/tv/1396 --score 9
python -m bingewatch add "The Matrix" https://www.themoviedb.org/movie/603
python -m bingewatch score "Breaking Bad" 10
python -m bingewatch snooze "Breaking Bad"
python -m bingewatch unsnooze "Breaking Bad"
python -m bingewatch delete "Breaking Bad"
```

Links come from [The Movie Database](https://www.themoviedb.org):
`/tv/<id>` pages are series, `/movie/<id>` pages are movies. The kind is
read from the link, so there is nothing else to type.

## Usage (Phase 2)

```
python -m bingewatch watched "Breaking Bad" S01E03
python -m bingewatch check
```

`check` lists, for every series, the aired episodes after the last one
you watched. Movies are skipped. If TMDB cannot be reached, the series is reported as
"could not check".

## Usage (Phase 3)

`check` now ranks what it finds:

```
New episodes, most relevant first:
  [high 9] Breaking Bad  S05E15  2013-09-22  Granite State
  [medium 6] Dark  S02E02  2019-06-21  Dark Matter
(1 snoozed series skipped)
```

* Priority from the score: 8-10 high, 5-7 medium, 0-4 low.
* Episodes are sorted by score, highest first; equal scores are grouped
  by series name and kept in watching order.
* Snoozed series are not downloaded at all (`snooze` / `unsnooze`).

## Tests

```
python -m unittest discover
```

## Code rules

* PEP 257: every module, class, method and function has a docstring.
* PEP 8: formatting (check with `python -m pycodestyle bingewatch tests`).
