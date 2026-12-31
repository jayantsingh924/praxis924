# Praxis924 — code fences in lesson Markdown: undo a wrapped answer, and find broken blocks.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A broken fence shows a learner code as running text, and no CSS can repair it."""
import re

_FENCE = re.compile(r"^( *)(`{3,}|~{3,})(.*)$")
_WRAPPER = re.compile(r"^\s*```(?:markdown|md)[ \t]*\n(.*)\n```\s*$", re.DOTALL | re.IGNORECASE)


def unwrap(text: str | None) -> str | None:
    """Models sometimes put a whole section inside one ```markdown fence. Take that fence off."""
    match = _WRAPPER.match(text or "")
    # What is left must be sound by itself: a section may really open with a Markdown sample
    # and end with another code block.
    return match[1].strip() if match and not problems(match[1]) else text


def problems(text: str | None) -> list[str]:
    found = []
    if _WRAPPER.match(text or "") and unwrap(text) != text:
        return ["the whole section is wrapped in a ```markdown fence"]
    opened = None   # (line number, indent, marker)
    dedented = False
    for number, line in enumerate((text or "").split("\n"), 1):
        mark = _FENCE.match(line)
        if opened is None:
            if mark:
                opened, dedented = (number, len(mark[1]), mark[2]), False
            continue
        start, indent, marker = opened
        if mark and mark[2][0] == marker[0] and len(mark[2]) >= len(marker) and not mark[3].strip():
            opened = None
        elif line.strip() and not dedented and len(line) - len(line.lstrip()) < indent:
            # In a list item, a line left of the fence ends the item, and the code block with it.
            dedented = True
            found.append(f"line {number} is indented less than the code block opened on line {start}, which ends it early")
    if opened:
        found.append(f"the code block opened on line {opened[0]} is never closed")
    return found
