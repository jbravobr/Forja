"""The formatter and the linter the Forja brings to a JavaScript or TypeScript project that does
not depend on them: Prettier, and ESLint with the rules ESLint and typescript-eslint themselves
recommend, as seen in real runs of Prettier 3.10.1 and ESLint 10.15.0.

A project that depends on Prettier or on ESLint is measured by its own, from its
``node_modules``, with its own settings; these two only stand in where the project has none.
Both are npm packages the Forja installs in a folder of its own (``toolchain/npm``), and what is
found on the PATH is the script ``node`` runs, not a launcher: a ``prettier`` or an ``eslint``
the user installed for all projects is not the Forja's, and has no rules beside it.
"""

import os
from collections.abc import Mapping
from pathlib import Path

PRETTIER = "prettier"
ESLINT = "eslint"
_PRETTIER_SCRIPT = "prettier.cjs"
_ESLINT_SCRIPT = "eslint.js"
_ESLINT_RULES = "eslint.config.mjs"
# The whole project, for a formatter that would otherwise rewrite every kind of file it knows
# (Markdown, JSON, YAML): the scripts, outside what a build writes.
SOURCES = (
    "**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}",
    "!**/dist/**",
    "!**/build/**",
    "!**/coverage/**",
)


def _script(name: str, environ: Mapping[str, str] | None) -> Path | None:
    """The file called ``name`` in a directory of the PATH. An empty or relative entry is the
    current directory, which is the repository: nothing is looked for there."""
    raw = os.environ.get("PATH", "") if environ is None else environ.get("PATH", "")
    for directory in raw.split(os.pathsep):
        if directory and os.path.isabs(directory) and (Path(directory) / name).is_file():
            return Path(directory) / name
    return None


def find_prettier(environ: Mapping[str, str] | None = None) -> Path | None:
    """The script of the Prettier the Forja installed, or ``None`` when there is none."""
    return _script(_PRETTIER_SCRIPT, environ)


def find_eslint(environ: Mapping[str, str] | None = None) -> tuple[Path, Path] | None:
    """The script of the ESLint the Forja installed and the rules that go with it, or ``None``
    when there is none. The rules sit at the top of the folder the packages are in
    (``node_modules/eslint/bin`` below it), where their imports resolve."""
    script = _script(_ESLINT_SCRIPT, environ)
    if script is None:
        return None
    rules = script.parent.parent.parent.parent / _ESLINT_RULES
    return (script, rules) if rules.is_file() else None
