"""Print package information without starting the HTTP service."""

import argparse

from . import __version__

parser = argparse.ArgumentParser(description="Python scaffold library")
parser.add_argument("--version", action="version", version=__version__)
parser.parse_args()
