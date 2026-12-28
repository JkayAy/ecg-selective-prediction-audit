"""Small helpers for streaming from zip archives without extracting them."""

from __future__ import annotations

import zipfile
from typing import Iterator


def _usable(name: str) -> bool:
    """True for a real file member (not a directory, not macOS resource-fork junk)."""
    return not name.endswith("/") and "__MACOSX/" not in name and not name.rsplit("/", 1)[-1].startswith("._")


def find_member(zf: zipfile.ZipFile, basename: str) -> str:
    """Return the archive path of the single member whose file name is ``basename``.

    Raises FileNotFoundError if absent, ValueError if ambiguous.
    """
    hits = [n for n in zf.namelist() if _usable(n) and n.rsplit("/", 1)[-1] == basename]
    if not hits:
        raise FileNotFoundError(f"{basename} not found in archive")
    if len(hits) > 1:
        # Real archives (e.g. Chapman) hold many per-folder files of the same name.
        # Accept a unique shallowest match; otherwise stay ambiguous.
        depth = min(n.count("/") for n in hits)
        shallow = [n for n in hits if n.count("/") == depth]
        if len(shallow) == 1:
            return shallow[0]
        raise ValueError(f"{basename} is ambiguous in archive: {hits[:5]}")
    return hits[0]


def find_member_optional(zf: zipfile.ZipFile, basename: str) -> str | None:
    """Like find_member but returns None when absent."""
    try:
        return find_member(zf, basename)
    except FileNotFoundError:
        return None


def iter_members(zf: zipfile.ZipFile, suffix: str) -> Iterator[str]:
    """Yield archive paths ending in ``suffix`` (case-insensitive), in archive order."""
    s = suffix.lower()
    for name in zf.namelist():
        if _usable(name) and name.lower().endswith(s):
            yield name


def stem(member: str) -> str:
    """File name without directory or extension."""
    base = member.rsplit("/", 1)[-1]
    return base.rsplit(".", 1)[0] if "." in base else base
