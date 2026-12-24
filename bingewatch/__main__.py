"""Allow the package to be started with ``python -m bingewatch``."""

import sys

from bingewatch.cli import main

if __name__ == "__main__":
    sys.exit(main())
