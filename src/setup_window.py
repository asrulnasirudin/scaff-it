#!/usr/bin/env python3
"""Open the guided setup window (the text menu is project_scaffolder.py)."""
import sys


def main() -> None:
    """Check Python and open the setup window, or the text menu if no window can be shown."""
    if sys.version_info < (3, 11):
        sys.exit("Scaff It needs Python 3.11 or newer.")
    from scaffolder.desktop import main as desktop_main
    desktop_main(["--window"])


if __name__ == "__main__":
    main()
