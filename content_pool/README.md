# Praxis924 Content Pool

An open, git-friendly pool of developer learning content — **reading**, **practice**, and
material the app grounds its **AI tutor / doubt-solving** on — organised per technology.

This folder is the shareable source of truth. Fork it, add or improve content, and open a PR.
See [CONTRIBUTING](#contributing) below.

## Layout

```
content_pool/
  <technology>/
    technology.json
    <framework>/
      framework.json
      README.md                 # lesson index
      01-<lesson>.md            # reading: front-matter + sections
      quizzes/
        01-<lesson>.yaml        # practice exercises
```

## Lesson Markdown

Each lesson starts with a YAML front-matter block, then one `## ` heading per section:

```markdown
---
title: Decorators
technology: Python
framework: Python Core
level: advanced        # basic | intermediate | advanced
topic: Functions
order: 15
summary: Wrapping functions to extend behaviour.
---

# Decorators

## Main Explanation
...

## Practical Example
...

## Key Principles
...

## Summary
...
```

## Quiz YAML

```yaml
topic: "Decorators"
level: "advanced"
exercises:
  - type: mcq            # mcq | fill_blank | calculation
    question: "What does @wraps preserve?"
    options: ["Name & docstring", "Return type", "Arguments", "Nothing"]
    answer: "Name & docstring"
    solution: "functools.wraps copies __name__/__doc__ to the wrapper."
```

## Contributing

1. Fork the repo and add/edit files under `content_pool/` following the format above.
2. Run the validator: `python -m app.scripts.validate_pool content_pool`.
3. Open a PR. Once merged, the content can be imported into any Praxis924 instance.

> This pool is exported from Praxis924 via the admin **Export pool** action
> (`GET /api/v1/admin/pool/export`) or `python -m app.scripts.export_pool`.
