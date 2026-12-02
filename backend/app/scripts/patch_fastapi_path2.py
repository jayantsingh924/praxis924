# Praxis924 — targeted human corrections to FastAPI Path 2 (one-off content authoring).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# NOT a generator/engine change. These are five domain-specific FastAPI corrections a
# human author makes to an AI draft — the kind every framework needs and prompt
# randomness cannot guarantee (see the "generator drafts, human owns correctness"
# policy). Update-only: edits `lesson_sections.content` and `exercises` fields in
# place, so slot_key / section identity and learner history are untouched.
#
#   python -m app.scripts.patch_fastapi_path2            # dry-run: report match counts
#   python -m app.scripts.patch_fastapi_path2 --commit   # apply

import argparse
import json
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, LessonSection, Exercise, SectionType

FW = "086e1a27-d2ae-441f-b24d-131f43ae9f8d"


# (order_index, section_type, old, new, expected_count)
SECTION_EDITS = [
    # ---- Fix 1: L3 PATCH needs an OPTIONAL model; PUT/PATCH must 404 via HTTPException.
    (2, "practical_explanation",
     "from fastapi import FastAPI\nfrom pydantic import BaseModel\nfrom typing import List, Optional",
     "from fastapi import FastAPI, HTTPException\nfrom pydantic import BaseModel", 1),
    (2, "practical_explanation",
     "    completed: bool\n\n@app.put(\"/tasks/{task_id}\", response_model=Task)",
     "    completed: bool\n\n# Partial model for PATCH — every field OPTIONAL, so a\n"
     "# request may send only the fields it wants to change.\n"
     "class TaskUpdate(BaseModel):\n    title: str | None = None\n"
     "    description: str | None = None\n    completed: bool | None = None\n\n"
     "@app.put(\"/tasks/{task_id}\", response_model=Task)", 1),
    (2, "practical_explanation",
     "    return {\"error\": \"Task not found\"}",
     "    raise HTTPException(status_code=404, detail=\"Task not found\")", 2),
    (2, "practical_explanation",
     "@app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "def partial_update_task(task_id: int, task: Task):\n"
     "    for existing_task in tasks:\n"
     "        if existing_task.id == task_id:\n"
     "            if task.title is not None:\n"
     "                existing_task.title = task.title\n"
     "            if task.description is not None:\n"
     "                existing_task.description = task.description\n"
     "            if task.completed is not None:\n"
     "                existing_task.completed = task.completed\n"
     "            return existing_task",
     "@app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "def partial_update_task(task_id: int, changes: TaskUpdate):\n"
     "    for existing_task in tasks:\n"
     "        if existing_task.id == task_id:\n"
     "            # exclude_unset=True -> only the fields the client actually sent\n"
     "            for field, value in changes.dict(exclude_unset=True).items():\n"
     "                setattr(existing_task, field, value)\n"
     "            return existing_task", 1),

    # ---- Fix 2+3: L4 DELETE — 204 carries no body; delete by id; honest idempotency.
    (3, "main_explanation",
     "tasks = []\n\n@app.delete(\"/tasks/{id}\")\nasync def delete_task(id: int):\n"
     "    if id >= len(tasks) or id < 0:\n"
     "        raise HTTPException(status_code=404, detail=\"Task not found\")\n"
     "    tasks.pop(id)\n    return {\"message\": \"Task deleted successfully\"}",
     "# each task is a dict carrying its own id, e.g. {\"id\": 1, \"title\": \"...\"}\n"
     "tasks = []\n\n@app.delete(\"/tasks/{task_id}\", status_code=204)\n"
     "async def delete_task(task_id: int):\n"
     "    for index, task in enumerate(tasks):\n"
     "        if task[\"id\"] == task_id:\n"
     "            del tasks[index]\n"
     "            return  # 204 No Content — the body must be empty\n"
     "    raise HTTPException(status_code=404, detail=\"Task not found\")", 1),
    (3, "main_explanation",
     "- If you delete a resource and then attempt to delete it again, the state of the server remains the same after the first deletion.\n"
     "- For example, if you delete a task that no longer exists, subsequent DELETE requests for that task will still yield a 204 No Content response, as the task is already deleted.",
     "- Idempotency is about **server state**, not the response code: after the first successful delete, sending the same DELETE again leaves the server in the same state — the task stays gone and nothing else is removed.\n"
     "- The status code may still differ. In the implementation above, the first delete returns **204 No Content** and a second delete of the same id returns **404 Not Found**, because the task is no longer there. Both requests leave the same final state, which is exactly what idempotency guarantees.", 1),
    (3, "practical_explanation",
     "   tasks = [\"Task 1\", \"Task 2\", \"Task 3\"]\n\n"
     "   @app.delete(\"/tasks/{id}\", status_code=204)\n"
     "   async def delete_task(id: int):\n"
     "       if id >= len(tasks) or id < 0:\n"
     "           raise HTTPException(status_code=404, detail=\"Task not found\")\n"
     "       tasks.pop(id)\n       return",
     "   # each task is a dict with its own id\n"
     "   tasks = [{\"id\": 1, \"title\": \"Task 1\"}, {\"id\": 2, \"title\": \"Task 2\"}]\n\n"
     "   @app.delete(\"/tasks/{task_id}\", status_code=204)\n"
     "   async def delete_task(task_id: int):\n"
     "       for index, task in enumerate(tasks):\n"
     "           if task[\"id\"] == task_id:\n"
     "               del tasks[index]\n"
     "               return  # 204 No Content — empty body\n"
     "       raise HTTPException(status_code=404, detail=\"Task not found\")", 1),
    (3, "practical_explanation",
     "   - You should still receive a `204 No Content` status.",
     "   - This time you receive a `404 Not Found`, because the task is already gone. The server state is unchanged — that is what makes DELETE idempotent, even though the status code differs from the first call.", 1),

    # ---- Fix 5: L6 main_explanation — index-as-id bug in PUT/DELETE; PATCH optional model.
    (5, "main_explanation",
     "from pydantic import BaseModel\n\nclass Task(BaseModel):\n    id: int\n    title: str\n    description: str = None",
     "from fastapi import HTTPException\nfrom pydantic import BaseModel\n\n"
     "# Full model — used for PUT (which replaces the whole task)\n"
     "class Task(BaseModel):\n    id: int\n    title: str\n    description: str | None = None\n\n"
     "# Partial model — used for PATCH (which changes only some fields)\n"
     "class TaskUpdate(BaseModel):\n    title: str | None = None\n    description: str | None = None", 1),
    (5, "main_explanation",
     "@app.put(\"/tasks/{task_id}\", response_model=Task)\n"
     "def update_task(task_id: int, task: Task):\n"
     "    tasks[task_id] = task\n    return task",
     "@app.put(\"/tasks/{task_id}\", response_model=Task)\n"
     "def update_task(task_id: int, task: Task):\n"
     "    for index, existing in enumerate(tasks):\n"
     "        if existing.id == task_id:\n"
     "            tasks[index] = task\n            return task\n"
     "    raise HTTPException(status_code=404, detail=\"Task not found\")", 1),
    (5, "main_explanation",
     "@app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "def partial_update_task(task_id: int, task: Task):\n"
     "    for key, value in task.dict(exclude_unset=True).items():\n"
     "        setattr(tasks[task_id], key, value)\n    return tasks[task_id]",
     "@app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "def partial_update_task(task_id: int, changes: TaskUpdate):\n"
     "    for existing in tasks:\n"
     "        if existing.id == task_id:\n"
     "            for key, value in changes.dict(exclude_unset=True).items():\n"
     "                setattr(existing, key, value)\n            return existing\n"
     "    raise HTTPException(status_code=404, detail=\"Task not found\")", 1),
    (5, "main_explanation",
     "@app.delete(\"/tasks/{task_id}\", status_code=204)\n"
     "def delete_task(task_id: int):\n    del tasks[task_id]",
     "@app.delete(\"/tasks/{task_id}\", status_code=204)\n"
     "def delete_task(task_id: int):\n"
     "    for index, existing in enumerate(tasks):\n"
     "        if existing.id == task_id:\n"
     "            del tasks[index]\n            return\n"
     "    raise HTTPException(status_code=404, detail=\"Task not found\")", 1),

    # ---- Fix 1 (cont.): L6 practical PATCH also needs the optional model.
    (5, "practical_explanation",
     "   class Task(BaseModel):\n       id: int\n       title: str\n       description: Optional[str] = None\n\n   tasks: List[Task] = []",
     "   class Task(BaseModel):\n       id: int\n       title: str\n       description: Optional[str] = None\n\n"
     "   # Partial model for PATCH — every field optional\n"
     "   class TaskUpdate(BaseModel):\n       title: Optional[str] = None\n       description: Optional[str] = None\n\n"
     "   tasks: List[Task] = []", 1),
    (5, "practical_explanation",
     "   @app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "   def partial_update_task(task_id: int, task: Task):\n"
     "       for index, existing_task in enumerate(tasks):\n"
     "           if existing_task.id == task_id:\n"
     "               if task.title is not None:\n"
     "                   existing_task.title = task.title\n"
     "               if task.description is not None:\n"
     "                   existing_task.description = task.description\n"
     "               return existing_task\n"
     "       raise HTTPException(status_code=404, detail=\"Task not found\")",
     "   @app.patch(\"/tasks/{task_id}\", response_model=Task)\n"
     "   def partial_update_task(task_id: int, changes: TaskUpdate):\n"
     "       for index, existing_task in enumerate(tasks):\n"
     "           if existing_task.id == task_id:\n"
     "               for field, value in changes.dict(exclude_unset=True).items():\n"
     "                   setattr(existing_task, field, value)\n"
     "               return existing_task\n"
     "       raise HTTPException(status_code=404, detail=\"Task not found\")", 1),
]

# slot_key -> full replacement fields (Fix 3 & 4: the two wrong MCQs)
EXERCISE_EDITS = {
    (2, "mcq.std.05"): {  # L3 #5 — "request.method='PATCH'" is nonsense
        "question": "Which FastAPI decorator defines a route that performs a partial update of a task?",
        "options": ["@app.patch(\"/tasks/{task_id}\")", "@app.put(\"/tasks/{task_id}\")",
                    "@app.post(\"/tasks/{task_id}\")", "@app.update(\"/tasks/{task_id}\")"],
        "answer": "@app.patch(\"/tasks/{task_id}\")",
        "solution": "A partial update uses the PATCH method, declared with the @app.patch(...) "
                    "decorator. In FastAPI the HTTP method is chosen by the decorator you use — "
                    "there is no request.method to assign.",
    },
    (3, "mcq.std.01"): {  # L4 #1 — a 204 must not return a body
        "question": "A DELETE route is declared with status_code=204. What should its handler "
                    "return on a successful deletion?",
        "options": ["Nothing — a 204 No Content response has an empty body",
                    "return {'message': 'Task deleted successfully'}",
                    "return {'status': 'success'}",
                    "return the deleted task"],
        "answer": "Nothing — a 204 No Content response has an empty body",
        "solution": "A 204 No Content response must have an empty body. The handler simply returns "
                    "with no value and FastAPI sends the 204 status. Returning a JSON message would "
                    "contradict the 204 status code.",
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply targeted FastAPI Path 2 corrections.")
    parser.add_argument("--commit", action="store_true", help="Apply (default is dry-run report)")
    args = parser.parse_args()

    db = SessionLocal()
    ok = True
    try:
        idx_to_id = {
            ci.order_index: ci.id
            for ci in db.query(ContentItem).filter(ContentItem.framework_id == FW).all()
        }

        for order_index, stype, old, new, expected in SECTION_EDITS:
            lid = idx_to_id.get(order_index)
            sec = (db.query(LessonSection)
                   .filter(LessonSection.lesson_id == lid,
                           LessonSection.section_type == SectionType(stype))
                   .first())
            count = sec.content.count(old) if sec and sec.content else 0
            tag = "OK " if count == expected else "MISS"
            if count != expected:
                ok = False
            print(f"[{tag}] L{order_index+1}/{stype}: found {count}, expected {expected}  ({old[:45]!r}...)")
            if count == expected and args.commit:
                sec.content = sec.content.replace(old, new)

        for (order_index, slot_key), fields in EXERCISE_EDITS.items():
            lid = idx_to_id.get(order_index)
            ex = (db.query(Exercise)
                  .filter(Exercise.lesson_id == lid, Exercise.slot_key == slot_key)
                  .first())
            if not ex:
                ok = False
                print(f"[MISS] L{order_index+1}/{slot_key}: exercise not found")
                continue
            print(f"[OK ] L{order_index+1}/{slot_key}: {ex.question[:50]!r} -> rewrite")
            if args.commit:
                ex.question = fields["question"]
                ex.options = json.dumps(fields["options"])
                ex.answer = fields["answer"]
                ex.solution = fields["solution"]

        if args.commit and ok:
            db.commit()
            print("\nCOMMITTED all edits.")
        elif args.commit and not ok:
            db.rollback()
            print("\nSome edits did not match — ROLLED BACK, nothing changed. Fix the misses and retry.")
            return 1
        else:
            print("\n[dry-run] nothing written. Re-run with --commit when all rows are OK.")
        return 0 if ok else 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
