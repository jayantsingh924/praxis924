"""
Praxis924 — admin content: deterministic preservation of hand-authored `visual:` blocks.
Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

Visual teaching blocks (```visual:<kind> ... ``` fences, rendered by
`frontend/src/components/lesson-visuals.tsx`) are hand-authored content embedded directly inside
a `LessonSection.content` markdown string — there is no separate schema field for them (see
`docs/backlog.md`, "Generator-side Lesson Visual System (LVS) integration"). The AI generator
never emits this syntax (its prompt only knows `mermaid`), so any regenerate / research-generate
that replaces a section's content wholesale silently destroys them — a real regression found
2026-08-25 on a lesson whose flow + context-window visuals vanished after Research & Generate.

**Two separate problems, both fixed here, deliberately kept in one module because the second is
meaningless without the first:**

1. Losing the visual entirely (fixed first). `preserve_visuals()` guarantees a `visual:` block
   from the outgoing content survives into the new content, byte-for-byte.
2. Losing WHERE it belongs (fixed second, found the same day during manual preview of
   `How ChatGPT Actually Thinks`): a naive append-at-the-end preserved every block but detached
   it from the concept it was authored to illustrate — the token-flow visual no longer sat next
   to the token-flow explanation. A visual that is merely present on the page is not the same
   as a visual that teaches at the moment the learner needs it.

Both fixes are deterministic ON PURPOSE. This module never asks the LLM to reproduce a visual,
never generates a new one, and never asks the LLM to decide where one goes — headings are a
stable proxy for "which concept is this", and matching on them is cheap, explainable, and
testable in a way an LLM placement decision would not be.
"""
import re

# Markdown fences don't nest, so a non-greedy body under DOTALL stops at the first closing
# ``` after the opening one — exactly the block's real boundary.
_VISUAL_FENCE_RE = re.compile(r"```visual:[a-zA-Z0-9_-]+\n.*?\n```", re.DOTALL)
_HEADING_LINE_RE = re.compile(r"^#{1,6}[ \t]+.*$", re.MULTILINE)
_WORD_RE = re.compile(r"[a-zA-Z0-9]+")

# Common words that would make unrelated headings/paragraphs look similar ("How does X work?"
# vs "How does Y work?"). Kept intentionally small and domain-neutral — this is NOT an attempt
# at real NLP, just enough to stop trivial false positives.
_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "of", "to", "in", "on", "for", "and", "or",
    "that", "this", "it", "its", "how", "what", "why", "when", "where", "does", "do", "did",
    "actually", "you", "your", "we", "with", "from", "as", "be", "by", "at", "so", "if",
}

# How much word-overlap (Jaccard over the significant-word sets) counts as "same concept".
# Headings across a regeneration tend to stay near-identical ("Tokens" -> "Tokens", "How Next-
# Token Prediction Works" -> "Next-Token Prediction") because the concept name doesn't change
# even when the surrounding prose is rewritten/research-improved — so this can afford to be
# strict without starving matches, and strict is what keeps a false match from putting a visual
# next to the WRONG concept, which would be worse than the old append-at-end behaviour.
_MATCH_THRESHOLD = 0.34


def _significant_words(text: str) -> set:
    return {w for w in _WORD_RE.findall(text.lower()) if w not in _STOPWORDS and len(w) > 2}


def _overlap(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def extract_visual_blocks(content: "str | None") -> list:
    """Pull every `visual:` fenced block out of a section's raw markdown, unchanged."""
    if not content:
        return []
    return _VISUAL_FENCE_RE.findall(content)


def _heading_spans(content: str) -> list:
    """Every heading line's (start, end, text) in document order."""
    return [(m.start(), m.end(), m.group().lstrip("#").strip()) for m in _HEADING_LINE_RE.finditer(content)]


def _preceding_heading(content: str, pos: int, headings: list) -> "str | None":
    """The text of the last heading appearing before `pos`, or None before the first heading."""
    candidate = None
    for start, _end, text in headings:
        if start < pos:
            candidate = text
        else:
            break
    return candidate


def _extract_visuals_with_anchors(content: str) -> list:
    """Each existing visual block plus what it was anchored to: the nearest preceding heading,
    or — for a visual that appears before any heading — the nearest preceding non-empty line of
    prose (a weaker but still deterministic anchor)."""
    headings = _heading_spans(content)
    out = []
    for m in _VISUAL_FENCE_RE.finditer(content):
        block = m.group()
        heading = _preceding_heading(content, m.start(), headings)
        if heading:
            out.append({"block": block, "anchor": heading, "anchor_kind": "heading"})
            continue
        preceding = content[:m.start()]
        paragraph = [p.strip() for p in re.split(r"\n\s*\n", preceding) if p.strip()]
        out.append({
            "block": block,
            "anchor": paragraph[-1] if paragraph else "",
            "anchor_kind": "paragraph",
        })
    return out


def _segments(content: str) -> list:
    """Split into ordered {heading, start, end} spans, one per heading plus a leading
    heading=None span for any preamble before the first heading. `end` is exclusive."""
    headings = _heading_spans(content)
    if not headings:
        return [{"heading": None, "start": 0, "end": len(content)}]
    segs = []
    if headings[0][0] > 0:
        segs.append({"heading": None, "start": 0, "end": headings[0][0]})
    for i, (start, _end, text) in enumerate(headings):
        seg_end = headings[i + 1][0] if i + 1 < len(headings) else len(content)
        segs.append({"heading": text, "start": start, "end": seg_end})
    return segs


# A paragraph whose last line ends in ':' is a LEAD-IN — it exists to introduce whatever
# comes next ("Watch two attempts:"). Since the Teaching Connection change (2026-08-26)
# the generator is explicitly asked to write these, so placing the visual BEFORE one
# would separate a sentence from the very thing it points at — the same class of defect
# as append-at-the-end, just smaller. Found by the round-trip test, not by review.
_LEAD_IN_RE = re.compile(r":\s*$")


def _lead_in_split(segment_text: str):
    """If an early paragraph is a lead-in, return (head, sep, rest) so the block can be
    spliced directly after it. Only scans the first few paragraphs — a colon deep inside a
    long section is far more likely to be ordinary prose than an introduction to a visual."""
    paras = re.split(r"(\n\s*\n)", segment_text)
    for i in range(0, min(len(paras), 7), 2):
        text = paras[i].rstrip()
        if not text:
            continue
        last_line = text.split("\n")[-1].strip()
        if last_line.startswith("#"):
            continue
        if _LEAD_IN_RE.search(last_line):
            head = "".join(paras[: i + 1])
            sep = paras[i + 1] if i + 1 < len(paras) else "\n\n"
            rest = "".join(paras[i + 2:])
            return head, sep, rest
    return None
def _insert_after_first_paragraph(segment_text: str, block: str) -> str:
    """Splice `block` in right after the segment's first paragraph — "explanation, then the
    visual that illustrates it" — rather than at the very end of the (possibly long) segment,
    which would just be a smaller-scale version of the append-at-the-end bug this exists to fix."""
    # A lead-in ("Watch two attempts:") was written to introduce the visual — the block
    # belongs immediately after it, not before it.
    lead = _lead_in_split(segment_text)
    if lead:
        head, sep, rest = lead
        return head + sep + block + ("\n" + sep + rest if rest.strip() else "\n")
    parts = re.split(r"(\n\s*\n)", segment_text, maxsplit=1)
    if len(parts) < 3:
        # No paragraph break in this segment at all (e.g. a bare heading) — after it is the
        # only sensible place.
        return segment_text.rstrip() + "\n\n" + block + "\n"
    head, sep, rest = parts[0], parts[1], parts[2]
    return head + sep + block + "\n" + sep + rest


def preserve_visuals(new_content: str, old_content: "str | None") -> str:
    """Carry every `visual:` block from `old_content` into `new_content`, anchored back to the
    same concept wherever that concept can still be found.

    For each preserved block: find the new segment (by heading) whose text best overlaps the
    block's original anchor; if one clears `_MATCH_THRESHOLD`, splice the block in right after
    that segment's first paragraph. Blocks whose concept cannot be confidently relocated (a
    renamed/merged/dropped heading) fall back to the OLD, safe behaviour — appended at the end —
    because a visual that is present but misplaced is still strictly better than one silently
    deleted; it is never dropped.
    """
    anchored = _extract_visuals_with_anchors(old_content) if old_content else []
    if not anchored:
        return new_content

    segments = _segments(new_content)
    # Two candidate word-sets per segment: the HEADING alone (a short, high-signal phrase —
    # "Context window" vs "Context window" is a near-exact match) and the whole segment body
    # (noisier, used only as a fallback so a renamed heading still has something to match
    # against). Scoring a heading-anchored visual against the WHOLE segment text was tried
    # first and failed in practice — "context window" (2 words) against an 8-word segment
    # including its rewritten body diluted the Jaccard score below any sane threshold, even
    # for an identical heading. Headings are the actual concept identity; bodies are not.
    seg_heading_words = [_significant_words(s["heading"]) if s["heading"] else None for s in segments]
    seg_body_words = [_significant_words(new_content[s["start"]:s["end"]]) for s in segments]

    # Segments are mutated in place (as text) as blocks are inserted into them, so later
    # insertions into the SAME segment see the ones already placed — first place all
    # insertions per-segment, in original anchor order.
    seg_texts = [new_content[s["start"]:s["end"]] for s in segments]
    unplaced = []

    def _best_match(anchor_words, candidates):
        best_idx, best_score = None, 0.0
        for i, words in enumerate(candidates):
            if words is None:
                continue
            score = _overlap(anchor_words, words)
            if score > best_score:
                best_idx, best_score = i, score
        return best_idx, best_score

    for item in anchored:
        block = item["block"]
        if block in new_content or any(block in t for t in seg_texts):
            continue  # already present verbatim (idempotent re-run) — never duplicate
        anchor_words = _significant_words(item["anchor"])

        best_idx, best_score = (None, 0.0)
        if item["anchor_kind"] == "heading":
            best_idx, best_score = _best_match(anchor_words, seg_heading_words)
        if best_idx is None or best_score < _MATCH_THRESHOLD:
            # No confident heading match (renamed heading, or a paragraph-kind anchor to begin
            # with) — fall back to matching the whole segment body.
            body_idx, body_score = _best_match(anchor_words, seg_body_words)
            if body_score > best_score:
                best_idx, best_score = body_idx, body_score

        if best_idx is not None and best_score >= _MATCH_THRESHOLD:
            seg_texts[best_idx] = _insert_after_first_paragraph(seg_texts[best_idx], block)
        else:
            unplaced.append(block)

    result = "".join(seg_texts)
    if unplaced:
        result = result.rstrip() + "\n\n" + "\n\n".join(unplaced)
    return result


# --- Prompt-facing metadata (Teaching Connection, 2026-08-26) --------------------
#
# `preserve_visuals()` fixed WHERE a visual lands. It could not fix the prose AROUND
# it: the generator's prompt has no notion of `visual:` fences, so a regenerated
# section is written blind to the visual and never introduces or interprets it. The
# learner then meets a diagram the text neither sets up nor explains — observed on
# `How ChatGPT Actually Thinks` ("One picture to keep:" ... then straight to a new
# topic), versus the hand-authored `Why Prompts Fail` ("Watch two attempts:" ...
# "No translation. It just... chatted with you.").
#
# This exposes the MINIMUM the prompt needs to write that connective prose: what
# kind of visual it is, which concept it sits under, and a one-line gist.
#
# ⚠️ CONTEXT ONLY — never a second source of truth. The `visual:` block itself stays
# authoritative and is spliced back byte-for-byte by `preserve_visuals()`. Nothing
# here is ever written back into a lesson, and the LLM is never asked to reproduce,
# move, or invent a block from it.

_VISUAL_KIND_RE = re.compile(r"```visual:([a-zA-Z0-9_-]+)")
_MAX_GIST_CHARS = 120


def _spec_gist(block: str) -> str:
    """One line describing what the block shows. Prefers a leading `# title` comment
    (the convention hand-authored specs already use), else the first meaningful line."""
    body = block.split("\n", 1)[1] if "\n" in block else ""
    body = body.rsplit("```", 1)[0]
    for raw in body.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            return line.lstrip("# ").strip()[:_MAX_GIST_CHARS]
        return line[:_MAX_GIST_CHARS]
    return ""


def describe_visuals(content: "str | None") -> list:
    """Minimal, prompt-facing description of every visual in `content`:
    `[{kind, anchor, gist}]`, in document order. Empty list when there are none —
    callers MUST render nothing at all in that case, so a section without visuals
    produces a byte-identical prompt to before this feature existed."""
    if not content:
        return []
    out = []
    for item in _extract_visuals_with_anchors(content):
        kind_match = _VISUAL_KIND_RE.match(item["block"])
        out.append({
            "kind": kind_match.group(1) if kind_match else "unknown",
            "anchor": (item["anchor"] or "").lstrip("# ").strip()[:_MAX_GIST_CHARS],
            "gist": _spec_gist(item["block"]),
        })
    return out
