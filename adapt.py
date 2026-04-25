#!/usr/bin/env python3

from pathlib import Path
import runpy
import sys


def insert_module_search_path():
    this_path = Path(__file__).resolve()
    project_path = this_path.parent
    search_path = project_path / "pyadapt/src"
    sys.path.insert(0, str(search_path))


def main():
    insert_module_search_path()
    runpy.run_module("adapt")


if __name__ == "__main__":
    main()
else:
    print("This file must be executed as a script.")
    sys.exit(1)
