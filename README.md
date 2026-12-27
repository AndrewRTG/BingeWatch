# BingeWatch

Command-line tool that tracks your favorite TV series in a local SQLite
database. It uses only the Python standard library.

## Project layout

| File | Purpose |
|------|---------|
| `bingewatch/cli.py` | Reads commands and prints results |
| `bingewatch/database.py` | SQLite storage (`SeriesDatabase`) |
| `bingewatch/imdb.py` | Downloads and parses IMDB episode pages |
| `bingewatch/episodes.py` | Episode data and new-episode detection |
| `bingewatch/validators.py` | Checks user input |
| `bingewatch/errors.py` | Custom exceptions |
| `bingewatch/logger.py` | Writes `bingewatch.log` |
| `tests/` | Unit tests |

## Usage (Phase 1)

```
python -m bingewatch add "Breaking Bad" https://www.imdb.com/title/tt0903747/ --score 9
python -m bingewatch score "Breaking Bad" 10
python -m bingewatch snooze "Breaking Bad"
python -m bingewatch unsnooze "Breaking Bad"
python -m bingewatch delete "Breaking Bad"
```

## Usage (Phase 2)

```
python -m bingewatch watched "Breaking Bad" S01E03
python -m bingewatch check
```

`check` lists, for every series, the aired episodes after the last one
you watched. If IMDB refuses the download, the series is reported as
"could not check".

## Tests

```
python -m unittest discover
```

## Code rules

* PEP 257: every module, class, method and function has a docstring.
* PEP 8: formatting (check with `python -m pycodestyle bingewatch tests`).
