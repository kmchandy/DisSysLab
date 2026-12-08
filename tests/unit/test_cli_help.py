"""The examples in `dsl --help` can be typed as they are.

8 Dec 2026: `dsl --help` and `dsl init --help` said
`dsl init returns_desk my_desk`, then `cd briefing`.
"""

from __future__ import annotations

import re
import subprocess
import sys

import pytest


@pytest.mark.parametrize("args", [["--help"], ["init", "--help"]])
def test_an_init_example_is_followed_by_cd_into_the_folder_it_made(args):
    done = subprocess.run(
        [sys.executable, "-c",
         "import sys; from dissyslab.cli import main; sys.exit(main(sys.argv[1:]))", *args],
        capture_output=True, text=True)
    lines = [ln.strip() for ln in done.stdout.splitlines()]
    inits = [i for i, ln in enumerate(lines) if ln.startswith("dsl init ")]
    assert inits, done.stdout
    for i in inits:
        folder = lines[i].split("#")[0].split()[3]
        assert re.match(rf"cd {re.escape(folder)}\b", lines[i + 1]), (lines[i], lines[i + 1])
