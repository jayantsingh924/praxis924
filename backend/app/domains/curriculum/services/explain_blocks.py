# Praxis924 — splits a lesson section into the parts a learner can ask to have explained again.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""One heading and the text under it is one block.

This is the only place that splits: the lesson payload carries each block's id and last
line, and the browser just puts a button after that line. Two parsers would disagree one
day, and an answer would then sit under the wrong paragraph.

`id` is a hash of the block's own text. Moving a heading keeps its id; editing the text
changes it, which is what retires an old saved answer.
"""
import hashlib
import re
from dataclasses import dataclass
from typing import List, Optional

from app.domains.curriculum.models.content import SectionType

# Key principles and the summary are already short points.
EXPLAINABLE_SECTIONS = (SectionType.main_explanation, SectionType.practical_explanation)

# A closing recap inside a section is already the short version, so it gets no button either.
# Exact names only: "Summary of HTTP methods" is something to explain.
RECAP_HEADINGS = {
    "summary", "conclusion", "recap", "key takeaways", "takeaways", "key points", "summary of key points",
    "सारांश", "निष्कर्ष",
}

# The offer is for reading that is hard to follow. With fewer words than this outside code, a part
# is a step to do, an output to compare, or code (which has its own "Explain code").
MIN_PROSE_WORDS = 50

# And only on the wordiest parts of a section: the same button after every part is noise.
MAX_BLOCKS = 2

_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


@dataclass(frozen=True)
class Block:
    id: str
    heading: str
    text: str       # the heading line included
    end_line: int   # 1-based, the block's last line that is not blank


def split_blocks(content: Optional[str]) -> List[Block]:
    # Split on "\n" only, as the browser does; splitlines() also breaks on form feeds and others.
    lines = (content or "").split("\n")
    starts = []
    prose = [0] * len(lines)   # words on each line, code left out
    fence = None
    for i, line in enumerate(lines):
        line = line.rstrip("\r")
        mark = _FENCE.match(line)
        if fence:
            # A fence closes on the same character, at least as long, with nothing after it.
            if mark and mark[1][0] == fence[0] and len(mark[1]) >= len(fence) and not mark[2].strip():
                fence = None
        elif mark:
            fence = mark[1]
        elif heading := _HEADING.match(line):
            starts.append((i, heading[1].strip()))
        else:
            prose[i] = sum(any(c.isalnum() for c in word) for word in line.split())

    blocks = []
    words = {}
    for n, (start, heading) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
        while end > start + 1 and not lines[end - 1].strip():
            end -= 1
        text = "\n".join(line.rstrip() for line in lines[start:end])
        if heading.strip("*: ").lower() in RECAP_HEADINGS:
            continue
        if sum(prose[start:end]) < MIN_PROSE_WORDS:
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:20]
        words[end] = sum(prose[start:end])
        blocks.append(Block(id=digest, heading=heading, text=text, end_line=end))
    kept = sorted(blocks, key=lambda b: -words[b.end_line])[:MAX_BLOCKS]
    return sorted(kept, key=lambda b: b.end_line)


def blocks_of(section) -> List[Block]:
    """The blocks of one section, from a LessonSection row or its API form."""
    return split_blocks(section.content) if section.section_type in EXPLAINABLE_SECTIONS else []
