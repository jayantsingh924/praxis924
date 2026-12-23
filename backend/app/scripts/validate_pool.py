# Praxis924 — validate a content pool before contributing (PR check).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
#     python -m app.scripts.validate_pool content_pool
#
# Checks lesson Markdown front-matter + section headings, and quiz YAML schema. For a canonical
# JSON v2 pool (<tech>/<domain>/manifest.json) it checks each technology's skills.json and that
# every lesson/exercise skill tag is defined there (fix-first-learner-onboarding 2.3).
# Exits non-zero if any file is malformed (suitable for CI / pre-PR).

import glob
import os
import sys

import yaml

REQUIRED_FM = ["title", "technology", "framework", "level", "order"]
VALID_LEVELS = {"basic", "intermediate", "advanced"}
VALID_TYPES = {"mcq", "fill_blank", "calculation"}


def validate_markdown(path: str):
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---"):
        raise ValueError("missing YAML front-matter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("malformed front-matter block")
    fm = yaml.safe_load(parts[1]) or {}
    for key in REQUIRED_FM:
        if key not in fm or fm[key] in (None, ""):
            raise ValueError(f"front-matter missing '{key}'")
    if str(fm["level"]) not in VALID_LEVELS:
        raise ValueError(f"invalid level '{fm['level']}' (expected {sorted(VALID_LEVELS)})")
    if "## " not in parts[2]:
        raise ValueError("no sections found (expected '## ' headings)")


def validate_quiz(path: str):
    data = yaml.safe_load(open(path, encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("exercises"), list):
        raise ValueError("missing 'exercises' list")
    for i, ex in enumerate(data["exercises"], start=1):
        if ex.get("type") not in VALID_TYPES:
            raise ValueError(f"exercise {i}: invalid type '{ex.get('type')}'")
        if not ex.get("question"):
            raise ValueError(f"exercise {i}: empty question")
        if ex["type"] == "mcq" and not ex.get("options"):
            raise ValueError(f"exercise {i}: mcq needs non-empty options")


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "content_pool"
    errors = 0
    checked = 0

    for md in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
        if os.path.basename(md).lower() == "readme.md":
            continue
        checked += 1
        try:
            validate_markdown(md)
        except Exception as e:  # noqa: BLE001
            print(f"[ERROR] {md}: {e}")
            errors += 1

    for q in glob.glob(os.path.join(root, "**", "quizzes", "*.yaml"), recursive=True):
        checked += 1
        try:
            validate_quiz(q)
        except Exception as e:  # noqa: BLE001
            print(f"[ERROR] {q}: {e}")
            errors += 1

    if glob.glob(os.path.join(root, "*", "*", "manifest.json")):
        from app.domains.curriculum.services.pool_skills import validate_pool as validate_skills
        for problem in validate_skills(root):
            print(f"[ERROR] {problem}")
            errors += 1
        checked += len(glob.glob(os.path.join(root, "*", "skills.json")))

    print(f"Checked {checked} file(s), {errors} error(s).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
