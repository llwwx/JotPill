"""Tests for plain Markdown todo.md engine, #tags, @due, !1/!2 priority, UndoStack & roundtrips."""

from __future__ import annotations

import os
import random

import pytest

from jotpill.store import (
    PRIORITY_HIGH,
    PRIORITY_MED,
    PRIORITY_NONE,
    Task,
    UndoStack,
    add_task,
    clear_completed,
    count_stats,
    cycle_task_priority,
    filter_and_sort_tasks,
    get_focus_tasks,
    load_tasks,
    parse_inline_meta,
    remove_task,
    save_tasks,
    set_task_done,
    update_task_raw,
)


def test_parse_inline_meta_tags_due_and_priority() -> None:
    title, tags, due, prio = parse_inline_meta("提交成绩表 @12-20 #UCAS #课程 !1")
    assert title == "提交成绩表"
    assert tags == ("UCAS", "课程")
    assert due == "12-20"
    assert prio == PRIORITY_HIGH

    title2, tags2, due2, prio2 = parse_inline_meta("Refactor renderer @今天 !med #Win32 #win32")
    assert title2 == "Refactor renderer"
    assert tags2 == ("Win32",)
    assert due2 == "今天"
    assert prio2 == PRIORITY_MED

    title3, tags3, due3, prio3 = parse_inline_meta(
        "!high Email alice@example.com @18:00 🚀 #release"
    )
    # Email address is NOT treated as a @due token because it doesn't start with '@'
    assert title3 == "Email alice@example.com 🚀"
    assert tags3 == ("release",)
    assert due3 == "18:00"
    assert prio3 == PRIORITY_HIGH


def test_parse_inline_meta_edge_cases() -> None:
    title, tags, due, prio = parse_inline_meta("#solo @周五 !2")
    assert title == "#solo @周五 !2"
    assert tags == ("solo",)
    assert due == "周五"
    assert prio == PRIORITY_MED

    title2, tags2, due2, prio2 = parse_inline_meta("Check # ### @ @@ symbols")
    assert title2 == "Check # ### @ @@ symbols"
    assert tags2 == ()
    assert due2 is None
    assert prio2 == PRIORITY_NONE

    _, _, _, prio3 = parse_inline_meta("Task !2 !1")
    assert prio3 == PRIORITY_HIGH


def test_markdown_roundtrip_utf8_and_atomic_save(tmp_path) -> None:
    todo_path = str(tmp_path / "todo.md")
    t1, idx1 = add_task("修改论文图3图例 @明天 #TGRS !1", todo_path)
    t2, idx2 = add_task("Buy coffee ☕ @14:30 #life !2", todo_path)
    t3, idx3 = add_task("Clean desktop icons", todo_path)
    assert (idx1, idx2, idx3) == (1, 2, 3)
    assert t1.priority == PRIORITY_HIGH and t1.due == "明天"
    assert t2.tags == ("life",) and t2.due == "14:30"
    assert t3.priority == PRIORITY_NONE and t3.due is None

    set_task_done(3, True, todo_path)

    content = (tmp_path / "todo.md").read_text(encoding="utf-8")
    assert "- [ ] 修改论文图3图例 @明天 #TGRS !1" in content
    assert "- [ ] Buy coffee ☕ @14:30 #life !2" in content
    assert "- [x] Clean desktop icons" in content

    assert not [f for f in os.listdir(tmp_path) if f.endswith(".tmp")]

    loaded = load_tasks(todo_path)
    assert len(loaded) == 3
    assert loaded[0].title == "修改论文图3图例"
    assert loaded[0].tags == ("TGRS",)
    assert loaded[0].due == "明天"
    assert loaded[0].priority == PRIORITY_HIGH
    assert loaded[2].done is True
    assert count_stats(loaded) == (3, 2, 1)


def test_in_place_edit_update(tmp_path) -> None:
    todo_path = str(tmp_path / "todo.md")
    add_task("Draft report #work", todo_path)
    updated = update_task_raw(1, "Finalize report @12-20 #UCAS !1", todo_path)
    assert updated.title == "Finalize report"
    assert updated.due == "12-20"
    assert updated.tags == ("UCAS",)
    assert updated.priority == PRIORITY_HIGH

    loaded = load_tasks(todo_path)
    assert loaded[0].raw == "Finalize report @12-20 #UCAS !1"

    with pytest.raises(ValueError):
        update_task_raw(1, "   ", todo_path)
    with pytest.raises(IndexError):
        update_task_raw(9, "Missing", todo_path)


def test_five_step_undo_ring() -> None:
    undo = UndoStack(maxlen=5)
    assert not undo.can_undo
    assert undo.pop() is None

    # Push 7 snapshots -> oldest 2 evicted, latest 5 preserved
    for i in range(1, 8):
        undo.push([Task(f"Task {k} #s{k}", done=(k % 2 == 0)) for k in range(i)])

    assert len(undo) == 5
    assert undo.can_undo

    popped_counts = []
    while undo.can_undo:
        restored = undo.pop()
        assert restored is not None
        popped_counts.append(len(restored))
    assert popped_counts == [7, 6, 5, 4, 3]
    assert undo.pop() is None


def test_randomized_unicode_cjk_emoji_crlf_roundtrip(tmp_path) -> None:
    rng = random.Random(2026020)
    words = ["论文", "实验", "Refactor", "Win32", "🚀", "☕", "中文测试", "GDI+", "数据表", "✨"]
    tags = ["#TGRS", "#UCAS", "#代码", "#UI", "#perf"]
    dues = ["@今天", "@明天", "@周五", "@12-20", "@18:00"]
    prios = ["!1", "!2", ""]

    todo_path = tmp_path / "todo.md"
    for _ in range(10):
        expected_lines: list[str] = []
        for _ in range(rng.randint(1, 8)):
            parts = rng.sample(words, k=rng.randint(1, 3))
            if rng.random() < 0.7:
                parts.append(rng.choice(dues))
            if rng.random() < 0.8:
                parts.append(rng.choice(tags))
            p = rng.choice(prios)
            if p:
                parts.append(p)
            mark = "x" if rng.random() < 0.35 else " "
            expected_lines.append(f"- [{mark}] {' '.join(parts)}")

        # Write with CRLF + BOM to stress-test Windows editor interop
        todo_path.write_bytes(
            ("\ufeff# Random Test\r\n\r\n" + "\r\n".join(expected_lines) + "\r\n").encode("utf-8")
        )
        loaded = load_tasks(str(todo_path))
        assert len(loaded) == len(expected_lines)
        save_tasks(loaded, str(todo_path))
        reloaded = load_tasks(str(todo_path))
        assert [(t.raw, t.done, t.title, t.tags, t.due, t.priority) for t in reloaded] == [
            (t.raw, t.done, t.title, t.tags, t.due, t.priority) for t in loaded
        ]


def test_preserve_custom_markdown_header_and_asterisk_bullets(tmp_path) -> None:
    todo_path = tmp_path / "todo.md"
    todo_path.write_text(
        "# My Personal List\n> Notes stay intact\n\n* [ ] Alpha !2\n- [X] Beta #done\n",
        encoding="utf-8",
    )
    tasks = load_tasks(str(todo_path))
    assert len(tasks) == 2
    assert tasks[0].title == "Alpha"
    assert tasks[0].done is False
    assert tasks[1].title == "Beta"
    assert tasks[1].done is True

    save_tasks(tasks, str(todo_path))
    updated = todo_path.read_text(encoding="utf-8")
    assert updated.startswith("# My Personal List\n> Notes stay intact\n\n")


def test_filter_sort_and_focus_order() -> None:
    tasks = [
        Task("Normal pending"),
        Task("Done high !1", done=True),
        Task("Medium pending !2 #work"),
        Task("Urgent pending !1 #TGRS"),
        Task("Normal done #work", done=True),
    ]

    all_sorted = filter_and_sort_tasks(tasks, mode="all")
    assert [t.title for _, t in all_sorted] == [
        "Urgent pending",
        "Medium pending",
        "Normal pending",
        "Done high",
        "Normal done",
    ]

    active_sorted = filter_and_sort_tasks(tasks, mode="active")
    assert [idx for idx, _ in active_sorted] == [3, 2, 0]

    done_sorted = filter_and_sort_tasks(tasks, mode="done")
    assert [idx for idx, _ in done_sorted] == [1, 4]

    work_only = filter_and_sort_tasks(tasks, mode="all", tag="#WORK")
    assert [t.title for _, t in work_only] == ["Medium pending", "Normal done"]

    focus = get_focus_tasks(tasks)
    assert focus[0][1].title == "Urgent pending"


def test_cycle_priority_remove_and_clear(tmp_path) -> None:
    todo_path = str(tmp_path / "todo.md")
    t = Task("Write docs @周五 #oss")
    assert cycle_task_priority(t) == PRIORITY_HIGH
    assert "!1" in t.raw and t.priority == PRIORITY_HIGH and t.due == "周五"
    assert cycle_task_priority(t) == PRIORITY_MED
    assert "!2" in t.raw and "!1" not in t.raw and t.priority == PRIORITY_MED
    assert cycle_task_priority(t) == PRIORITY_NONE
    assert "!2" not in t.raw and t.priority == PRIORITY_NONE
    assert t.tags == ("oss",) and t.due == "周五"

    add_task("Keep me", todo_path)
    add_task("Finish me", todo_path)
    add_task("Delete me", todo_path)
    set_task_done(2, True, todo_path)
    removed = remove_task(3, todo_path)
    assert removed.title == "Delete me"

    cleared = clear_completed(todo_path)
    assert cleared == 1
    remaining = load_tasks(todo_path)
    assert [x.title for x in remaining] == ["Keep me"]

    with pytest.raises(IndexError):
        remove_task(5, todo_path)
    with pytest.raises(ValueError):
        add_task("   ", todo_path)
