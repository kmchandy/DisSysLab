"""Which kind of app a folder holds, and the office it is.

A folder holds an office (``office.md``) or a whiteboard app
(``whiteboard.md``), never both. Everything that reads an app -- ``dsl
run``, ``check``, ``draw``, ``doctor`` -- reads it through
:func:`load_office`, so a whiteboard app is checked, drawn and run as
the office it expands to.
"""

from __future__ import annotations

from pathlib import Path

from dissyslab.office.model import OfficeFile
from dissyslab.office.syntax import parse_office_file

#: The files that make a folder an app.
APP_FILES = ("office.md", "whiteboard.md")


def app_file(folder: Path) -> Path:
    """``office.md`` or ``whiteboard.md`` in ``folder``.

    Raises ``FileNotFoundError`` if there is neither, ``ValueError`` if
    there are both.
    """
    found = [folder / name for name in APP_FILES if (folder / name).is_file()]
    if not found:
        raise FileNotFoundError(f"there is no office.md or whiteboard.md in {folder}.")
    if len(found) > 1:
        raise ValueError(
            f"{folder} has both office.md and whiteboard.md: a folder is an office "
            "or a whiteboard app, not both. Move one of them to another folder."
        )
    return found[0]


def is_app(folder: Path) -> bool:
    """Does ``folder`` hold an office or a whiteboard app?"""
    return any((folder / name).is_file() for name in APP_FILES)


def load_office(folder: Path) -> OfficeFile:
    """The office in ``folder``: parsed, or expanded from ``whiteboard.md``."""
    path = app_file(folder)
    if path.name == "whiteboard.md":
        from dissyslab.office.whiteboard import expand, parse_whiteboard_file

        return expand(parse_whiteboard_file(path))
    return parse_office_file(path)
