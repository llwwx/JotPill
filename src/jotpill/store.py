"""Plain Markdown todo.md engine with #tag, @due, !1/!2 priority & 5-step UndoStack (zero regex)."""

from __future__ import annotations

import os

from .config import get_todo_path

PRIORITY_NONE = 0
PRIORITY_HIGH = 1
PRIORITY_MED = 2

_DEFAULT_HEADER = "# JotPill\n\n"


class Task:
    """A single todo item backed by a Markdown checklist line."""

    __slots__ = ("raw", "done", "title", "tags", "due", "priority")

    def __init__(self, raw: str, done: bool = False) -> None:
        self.raw = raw.strip()
        self.done = bool(done)
        title, tags, due, priority = parse_inline_meta(self.raw)
        self.title = title
        self.tags = tags
        self.due = due
        self.priority = priority

    def refresh(self) -> None:
        """Re-parse display title, tags, due, and priority from raw text."""
        self.raw = self.raw.strip()
        title, tags, due, priority = parse_inline_meta(self.raw)
        self.title = title
        self.tags = tags
        self.due = due
        self.priority = priority

    def update_raw(self, new_raw: str) -> None:
        """Update raw Markdown text in-place and re-parse inline tokens."""
        cleaned = new_raw.strip()
        if not cleaned:
            raise ValueError("Task text cannot be empty")
        self.raw = cleaned
        self.refresh()

    def to_markdown_line(self) -> str:
        mark = "x" if self.done else " "
        return f"- [{mark}] {self.raw}"

    def __repr__(self) -> str:
        return (
            f"Task(raw={self.raw!r}, done={self.done!r}, title={self.title!r}, "
            f"tags={self.tags!r}, due={self.due!r}, priority={self.priority!r})"
        )


class UndoStack:
    """Ultra-lightweight 5-snapshot undo ring (< 2 KB RAM)."""

    __slots__ = ("_ring", "_maxlen")

    def __init__(self, maxlen: int = 5) -> None:
        self._ring: list[tuple[tuple[str, bool], ...]] = []
        self._maxlen = max(1, int(maxlen))

    @property
    def can_undo(self) -> bool:
        return len(self._ring) > 0

    def __len__(self) -> int:
        return len(self._ring)

    def clear(self) -> None:
        self._ring.clear()

    def push(self, tasks: list[Task]) -> None:
        """Snapshot current task list into the ring buffer."""
        snap = tuple((t.raw, t.done) for t in tasks)
        self._ring.append(snap)
        if len(self._ring) > self._maxlen:
            del self._ring[0]

    def pop(self) -> list[Task] | None:
        """Pop and materialize the most recent task list snapshot, or None."""
        if not self._ring:
            return None
        snap = self._ring.pop()
        return [Task(raw=raw, done=done) for raw, done in snap]


def parse_inline_meta(raw: str) -> tuple[str, tuple[str, ...], str | None, int]:
    """Extract clean display title, #tags, @due schedule token, and !1/!2 priority.

    Uses pure Python string scanning (zero `re` import) while preserving `raw`
    verbatim in `todo.md`.
    """
    tokens = raw.strip().split()
    if not tokens:
        return "", (), None, PRIORITY_NONE

    title_parts: list[str] = []
    tags: list[str] = []
    seen_tags: set[str] = set()
    due: str | None = None
    priority = PRIORITY_NONE

    for tok in tokens:
        low = tok.lower()
        if low in ("!1", "!high"):
            priority = PRIORITY_HIGH
            continue
        if low in ("!2", "!med", "!medium"):
            if priority != PRIORITY_HIGH:
                priority = PRIORITY_MED
            continue
        if tok.startswith("#") and len(tok) > 1:
            tag_name = tok[1:]
            if tag_name.strip("#"):
                tag_key = tag_name.lower()
                if tag_key not in seen_tags:
                    seen_tags.add(tag_key)
                    tags.append(tag_name)
                continue
        if tok.startswith("@") and len(tok) > 1:
            due_val = tok[1:]
            if due_val.strip("@"):
                due = due_val
                continue
        title_parts.append(tok)

    title = " ".join(title_parts).strip()
    if not title:
        title = raw.strip()
    return title, tuple(tags), due, priority


def _parse_checklist_line(line: str) -> Task | None:
    """Parse a Markdown task line like '- [ ] text' or '* [x] text', or None."""
    s = line.lstrip()
    if len(s) < 6:
        return None
    if s[0] not in ("-", "*"):
        return None
    if s[1] != " " or s[2] != "[" or s[4] != "]":
        return None
    mark = s[3]
    if mark not in (" ", "x", "X"):
        return None
    if s[5] != " ":
        return None
    text = s[6:].strip()
    if not text:
        return None
    return Task(raw=text, done=(mark in ("x", "X")))


def load_tasks(path: str | None = None) -> list[Task]:
    """Load checklist tasks from todo.md in exact file order."""
    todo_path = path or get_todo_path()
    if not os.path.isfile(todo_path):
        return []
    try:
        with open(todo_path, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError:
        return []

    tasks: list[Task] = []
    for line in lines:
        task = _parse_checklist_line(line)
        if task is not None:
            tasks.append(task)
    return tasks


def _extract_preserved_header(path: str) -> str:
    """Keep leading non-task header lines (e.g. '# JotPill') if file already exists."""
    if not os.path.isfile(path):
        return _DEFAULT_HEADER
    try:
        with open(path, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError:
        return _DEFAULT_HEADER

    header_lines: list[str] = []
    for line in lines:
        if _parse_checklist_line(line) is not None:
            break
        header_lines.append(line)

    while header_lines and not header_lines[-1].strip():
        header_lines.pop()
    if not header_lines:
        return ""
    return "\n".join(header_lines) + "\n\n"


def save_tasks(tasks: list[Task], path: str | None = None) -> None:
    """Atomically write tasks to todo.md via temp file + os.replace."""
    todo_path = path or get_todo_path()
    parent = os.path.dirname(todo_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    header = _extract_preserved_header(todo_path)
    body = "\n".join(t.to_markdown_line() for t in tasks)
    content = f"{header}{body}\n" if body else (header or _DEFAULT_HEADER)

    tmp_path = f"{todo_path}.{os.getpid()}.tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, todo_path)


def add_task(raw: str, path: str | None = None) -> tuple[Task, int]:
    """Append a new task and save atomically. Returns (task, 1-based index)."""
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("Task text cannot be empty")
    tasks = load_tasks(path)
    task = Task(raw=cleaned, done=False)
    tasks.append(task)
    save_tasks(tasks, path)
    return task, len(tasks)


def set_task_done(index_1based: int, done: bool, path: str | None = None) -> Task:
    """Mark a 1-based task index as done or active and save atomically."""
    tasks = load_tasks(path)
    if index_1based < 1 or index_1based > len(tasks):
        raise IndexError(f"Task #{index_1based} out of range (1..{len(tasks)})")
    task = tasks[index_1based - 1]
    task.done = bool(done)
    save_tasks(tasks, path)
    return task


def update_task_raw(index_1based: int, new_raw: str, path: str | None = None) -> Task:
    """Update a 1-based task's raw text in-place and save atomically."""
    tasks = load_tasks(path)
    if index_1based < 1 or index_1based > len(tasks):
        raise IndexError(f"Task #{index_1based} out of range (1..{len(tasks)})")
    task = tasks[index_1based - 1]
    task.update_raw(new_raw)
    save_tasks(tasks, path)
    return task


def remove_task(index_1based: int, path: str | None = None) -> Task:
    """Delete a 1-based task index and save atomically."""
    tasks = load_tasks(path)
    if index_1based < 1 or index_1based > len(tasks):
        raise IndexError(f"Task #{index_1based} out of range (1..{len(tasks)})")
    removed = tasks.pop(index_1based - 1)
    save_tasks(tasks, path)
    return removed


def clear_completed(path: str | None = None) -> int:
    """Remove all completed tasks and save atomically. Returns removed count."""
    tasks = load_tasks(path)
    remaining = [t for t in tasks if not t.done]
    removed = len(tasks) - len(remaining)
    if removed > 0:
        save_tasks(remaining, path)
    return removed


def cycle_task_priority(task: Task) -> int:
    """Cycle task priority: normal -> !1 -> !2 -> normal, updating raw text."""
    kept: list[str] = []
    for tok in task.raw.split():
        if tok.lower() in ("!1", "!high", "!2", "!med", "!medium"):
            continue
        kept.append(tok)

    if task.priority == PRIORITY_NONE:
        new_prio = PRIORITY_HIGH
        kept.append("!1")
    elif task.priority == PRIORITY_HIGH:
        new_prio = PRIORITY_MED
        kept.append("!2")
    else:
        new_prio = PRIORITY_NONE

    task.raw = " ".join(kept).strip()
    task.refresh()
    return new_prio


def priority_rank(priority: int) -> int:
    """Sort key: !1 (0) < !2 (1) < normal (2)."""
    if priority == PRIORITY_HIGH:
        return 0
    if priority == PRIORITY_MED:
        return 1
    return 2


def filter_and_sort_tasks(
    tasks: list[Task],
    mode: str = "all",
    tag: str | None = None,
) -> list[tuple[int, Task]]:
    """Return list of (0-based original index, Task) filtered and sorted for UI display.

    Order: incomplete before completed, then !1 -> !2 -> normal, preserving
    original file order within the same priority bucket.
    """
    tag_low = tag.strip().lstrip("#").lower() if tag else None
    indexed: list[tuple[int, Task]] = []
    for idx, task in enumerate(tasks):
        if mode == "active" and task.done:
            continue
        if mode == "done" and not task.done:
            continue
        if tag_low and not any(t.lower() == tag_low for t in task.tags):
            continue
        indexed.append((idx, task))

    indexed.sort(
        key=lambda pair: (1 if pair[1].done else 0, priority_rank(pair[1].priority), pair[0])
    )
    return indexed


def get_focus_tasks(tasks: list[Task]) -> list[tuple[int, Task]]:
    """Return active tasks prioritized (!1 -> !2 -> normal) for Focus-Peek pill."""
    return filter_and_sort_tasks(tasks, mode="active")


def count_stats(tasks: list[Task]) -> tuple[int, int, int]:
    """Return (total, pending, done)."""
    total = len(tasks)
    done = sum(1 for t in tasks if t.done)
    return total, total - done, done
