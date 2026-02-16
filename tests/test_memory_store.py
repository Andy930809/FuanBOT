from __future__ import annotations

from pathlib import Path

from fuanagent.agent.memory import MemoryStore


def test_memory_store_long_term(tmp_path: Path):
    store = MemoryStore(tmp_path)
    store.write_long_term("hello")

    assert store.read_long_term() == "hello"
    assert (tmp_path / "memory" / "MEMORY.md").exists()


def test_memory_store_today(tmp_path: Path):
    store = MemoryStore(tmp_path)
    store.append_today("note")

    today_file = store.get_today_file()
    assert today_file.exists()
    assert "note" in today_file.read_text(encoding="utf-8")


def test_memory_context(tmp_path: Path):
    store = MemoryStore(tmp_path)
    store.write_long_term("keep")
    store.append_today("daily")

    context = store.get_memory_context()
    assert "Long-term" in context
    assert "Today's Notes" in context


def test_append_long_term_with_source(tmp_path: Path):
    store = MemoryStore(tmp_path)
    store.append_long_term("remember this", source="discord:chan")
    content = store.read_long_term()
    assert "remember this" in content
    assert "source: discord:chan" in content
