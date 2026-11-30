"""Map the paths and file names that certificates hold to files under a data root, with exact letter case.

A certificate names its whole world, its shown bundle and its source tree by absolute paths. They were written in
lower case on the machine that ran the search (for example ``d:/worldparts-data/avmin/...``). Windows ignores letter
case, so those paths worked there. Linux does not, and on Linux some of them would not resolve: on the original disk
the folder is ``F3_G-ind``, while the certificate says ``f3_g-ind``. ``locators.json`` gives the counts.

A certificate of a "twin" role also names a second certificate by its file name alone, in the field ``twin_of``. The
frozen ``verify()`` opens that name in the certificate's own folder. One such name lost its capitals in the same way.

This module never guesses a letter case. ``locators.json`` (beside this file) holds two tables, both made on the
original disk:

* ``locators``: for every absolute path the released certificates hold, the path relative to the data root with its
  exact case;
* ``twin_of``: for every released certificate that has a ``twin_of`` name, keyed by the certificate's SHA-256, the
  name as recorded and the name of the file on disk.

A lookup walks the exact-case path one name at a time and requires each name to exist with exactly that case. If one
does not, it raises ``PathMapError`` and names the folder and any name that differs only in case. The test lists each
folder instead of asking the file system to match a name, so it behaves the same on every operating system. A name
on the way that is a symbolic link or a Windows junction is refused too.

Two rules turn a certificate path into a path relative to the data root (``RULES``):

* ``d:/worldparts-data/<rest>``: the data root holds ``<rest>``. In the release, the data root is the folder ``data/``.
* ``c:/users/raimo/world-model/opsbench-labeller``: the source tree of four early certificates. It was a working copy
  that no longer exists. Its source files had the same SHA-256 hashes as those of ``census/src-6613304``, so the map
  sends it there. The frozen check still compares the hashes, so a wrong mapping would fail, not pass.

The four certificates of that working copy record its commit, 13763a7, as their source tree's commit. The tree they
are checked against holds commit 6613304. ``COMMIT_STAND_INS`` states this one known difference, so that the checker
can compare every other certificate's commit with its tree's ``.census-commit`` exactly.
"""

from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LOCATORS_PATH = os.path.join(HERE, "locators.json")
SCHEMA = "worldparts-locators/1"

# (frozen prefix as the certificates write it, the path relative to the data root that replaces it)
RULES = (
    ("d:/worldparts-data", ""),
    ("c:/users/raimo/world-model/opsbench-labeller", "census/src-6613304"),
)

# {frozen source tree as the certificates write it: (the commit the certificates record, the commit of the tree that
# stands in for it)}. Only for the source tree of rule 2; every other certificate's commit must be its tree's own.
COMMIT_STAND_INS = {
    "c:/users/raimo/world-model/opsbench-labeller": ("13763a7", "6613304"),
}


class PathMapError(RuntimeError):
    """A certificate path or file name that has no exact-case file or folder."""


def commit_stand_in(source_root) -> tuple | None:
    """(commit recorded, commit of the stand-in tree) when ``source_root`` is a tree of rule 2, else None."""
    if not isinstance(source_root, str):
        return None
    return COMMIT_STAND_INS.get(source_root.replace("\\", "/").rstrip("/"))


def rule_relative(locator: str) -> str:
    """The path relative to the data root that the prefix rules give (letter case as the certificate wrote it)."""
    loc = locator.replace("\\", "/").rstrip("/")
    for prefix, repl in RULES:
        if loc == prefix or loc.startswith(prefix + "/"):
            rest = loc[len(prefix):].lstrip("/")
            return "/".join(p for p in (repl, rest) if p)
    raise PathMapError(f"no path rule maps {locator!r}; known prefixes: {[p for p, _ in RULES]}")


def is_link(path: str) -> bool:
    """Is ``path`` a symbolic link or a Windows junction? (Python 3.12 has ``os.path.isjunction``.)"""
    isjunction = getattr(os.path, "isjunction", None)
    return os.path.islink(path) or bool(isjunction and isjunction(path))


def exact_case_join(root: str, rel: str) -> str:
    """``root``/``rel``, after checking that every name of ``rel`` exists with exactly this letter case, and that
    none of them is a link or a junction.

    Each folder on the way is listed with ``os.listdir`` and the name is looked up in that list, so the test is the
    same on case-insensitive (Windows, macOS by default) and case-sensitive (Linux) file systems. ``root`` itself is
    the caller's choice and is not checked for case, nor for being a link."""
    if not os.path.isdir(root):
        raise PathMapError(f"folder {root!r} does not exist")
    cur = root.replace("\\", "/").rstrip("/") or "/"
    for name in [p for p in rel.replace("\\", "/").split("/") if p]:
        if name in (".", ".."):
            raise PathMapError(f"{rel!r}: '.' and '..' are not allowed in a mapped path")
        try:
            entries = os.listdir(cur)
        except OSError as e:
            raise PathMapError(f"cannot list {cur!r} while resolving {rel!r}: {e}") from None
        if name not in entries:
            near = sorted(e for e in entries if e.lower() == name.lower())
            hint = f"; the same name in another case: {near}" if near else ""
            raise PathMapError(f"{rel!r}: no entry {name!r} with this exact case in {cur!r}{hint}")
        cur = cur.rstrip("/") + "/" + name
        if is_link(cur):
            raise PathMapError(f"{rel!r}: {cur!r} is a link or junction, which the checker does not follow")
    return cur


def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("schema") != SCHEMA:
        raise PathMapError(f"{path}: schema {doc.get('schema')!r}, not {SCHEMA!r}")
    return doc


def load_table(path: str = LOCATORS_PATH) -> dict:
    """{frozen path: exact-case path relative to the data root} from ``locators.json``."""
    return dict(_load(path)["locators"])


def load_names(path: str = LOCATORS_PATH) -> dict:
    """{certificate SHA-256: {"certificate", "recorded", "on_disk"}} for ``twin_of`` names, from ``locators.json``."""
    return dict(_load(path).get("twin_of") or {})


class PathMap:
    """Resolve certificate paths under one data root, and record every resolution.

    ``table``: {frozen path: exact-case relative path}. A frozen path missing from the table is mapped by the rules
    alone and keeps its own letter case; it then resolves only if that case is the true one.
    ``moves``: {relative folder (exact case): absolute folder}. A relative path inside such a folder is looked up in
    the other folder instead (for source trees kept outside the data root, and for tests).
    ``names``: the ``twin_of`` table (see ``load_names``)."""

    def __init__(self, data_root: str, table: dict | None = None, moves: dict | None = None,
                 names: dict | None = None):
        self.data_root = os.path.abspath(data_root).replace("\\", "/")
        self.table = dict(table or {})
        self.names = dict(names or {})
        self.moves = {k.strip("/"): os.path.abspath(v).replace("\\", "/") for k, v in (moves or {}).items()}
        self.log = []  # one entry per resolution, in order

    def relative(self, locator: str) -> tuple:
        """(exact-case relative path, 'table' or 'rule')."""
        if locator in self.table:
            return self.table[locator], "table"
        return rule_relative(locator), "rule"

    def move_for(self, rel: str) -> str | None:
        """The ``moves`` folder that holds the relative path ``rel`` (the longest such folder), or None."""
        for folder in sorted(self.moves, key=lambda k: -len(k)):
            if rel == folder or rel.startswith(folder + "/"):
                return folder
        return None

    def resolve(self, locator: str, what: str = "") -> str:
        rel, how = self.relative(locator)
        base, rest = self.data_root, rel
        folder = self.move_for(rel)
        if folder is not None:
            base, rest = self.moves[folder], rel[len(folder):].lstrip("/")
            how += "+moved"
        try:
            path = exact_case_join(base, rest)
        except PathMapError as e:
            self.log.append(dict(field=what, locator=locator, how=how, relative=rel, resolved=None, error=str(e)))
            raise
        self.log.append(dict(field=what, locator=locator, how=how, relative=rel, resolved=path,
                             case_differs=rel != rule_relative(locator)))
        return path

    def resolve_name(self, folder: str, name: str, what: str = "", cert_sha256: str | None = None) -> tuple:
        """(path, exact name) of a file name that a certificate records relative to its own folder.

        The ``twin_of`` table gives the on-disk name when it holds this certificate (by its SHA-256) with this very
        recorded name; otherwise the recorded name is used as it is. Either way the name must exist in ``folder``
        with exactly this case."""
        ent = self.names.get(cert_sha256) if cert_sha256 else None
        exact, how = name, "as recorded"
        if ent and ent.get("recorded") == name:
            exact, how = ent["on_disk"], "table"
        try:
            path = exact_case_join(folder, exact)
        except PathMapError as e:
            self.log.append(dict(field=what, locator=name, how=how, relative=exact, resolved=None, error=str(e)))
            raise
        self.log.append(dict(field=what, locator=name, how=how, relative=exact, resolved=path,
                             case_differs=exact != name))
        return path, exact
