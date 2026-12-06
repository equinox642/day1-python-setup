"""Starter script for the Day 5 Python environment setup task."""

import sys


def main() -> None:
    print("Day 5 Python environment is ready.")
    print(f"Python version: {sys.version.split()[0]}")
    if sys.prefix != sys.base_prefix:
        print("Virtual environment: active")
    else:
        print("Virtual environment: inactive")


if __name__ == "__main__":
    main()
