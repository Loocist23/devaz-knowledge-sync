from datetime import UTC, datetime
from uuid import UUID

import pytest
from mistralai import agents

from devaz_knowledge_sync.sync_protocol import (
    begin_sync,
    extract_run_ids,
    extract_single_run_id,
    is_not_found_error,
    result_text,
)

RUN_ID = "123e4567-e89b-42d3-a456-426614174000"
OTHER_RUN_ID = "123e4567-e89b-42d3-a456-426614174001"


def marker(run_id: str) -> str:
    return f"<!-- devaz-knowledge-sync:run={run_id} -->"


def test_begin_sync_returns_consistent_run_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agents, "uuid4", lambda: UUID(RUN_ID))
    monkeypatch.setattr(agents, "now", lambda: datetime(2026, 12, 22, 15, 30, tzinfo=UTC))
    result = begin_sync()
    assert result == {
        "run_id": RUN_ID,
        "started_at": "2026-12-22T15:30:00+00:00",
        "marker": marker(RUN_ID),
    }


def test_extract_run_ids_reads_valid_markers_only() -> None:
    content = f"{marker(RUN_ID)}\n<!-- devaz-knowledge-sync:run=invalid -->\n{marker(OTHER_RUN_ID)}"
    assert extract_run_ids(content) == [RUN_ID, OTHER_RUN_ID]


def test_extract_single_run_id_accepts_one_valid_marker() -> None:
    assert extract_single_run_id(f"## Sync\n{marker(RUN_ID)}") == RUN_ID


@pytest.mark.parametrize(
    "content",
    [
        "## Sync sans marqueur",
        f"{marker(RUN_ID)}\n{marker(OTHER_RUN_ID)}",
        "<!-- devaz-knowledge-sync:run=invalid -->",
        f"{marker(RUN_ID)}\n<!-- devaz-knowledge-sync:run=invalid -->",
    ],
)
def test_extract_single_run_id_rejects_missing_multiple_or_invalid_markers(content: str) -> None:
    assert extract_single_run_id(content) is None


def test_result_text_prefers_text_blocks() -> None:
    result = agents.ToolResult(
        content=[agents.TextContentBlock(text="premier"), agents.TextContentBlock(text="second")],
        structured_content={"content": "ignoré"},
    )
    assert result_text(result) == "premier\nsecond"


def test_result_text_reads_structured_markdown() -> None:
    result = agents.ToolResult(structured_content={"markdown": "# Note"})
    assert result_text(result) == "# Note"


@pytest.mark.parametrize("text", ["Note not found", "La note n'existe pas", "Missing note"])
def test_not_found_errors_are_recognized(text: str) -> None:
    assert is_not_found_error(text)


def test_permission_error_is_not_a_missing_note() -> None:
    assert not is_not_found_error("Permission denied")
