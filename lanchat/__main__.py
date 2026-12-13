"""Allow ``python -m lanchat`` (and PyInstaller) to start the app."""

from lanchat.cli import main

if __name__ == "__main__":
    main()
