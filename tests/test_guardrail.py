from collections.abc import Mapping

import pytest
from mistralai import agents

from devaz_knowledge_sync.guardrail import (
    ALLOWED_TOOL_IDS,
    APPEND_NOTE_TOOL,
    READ_NOTE_TOOL,
    SyncGuardrail,
)
from devaz_knowledge_sync.sync_protocol import result_text

RUN_ID = "123e4567-e89b-42d3-a456-426614174000"
OTHER_RUN_ID = "123e4567-e89b-42d3-a456-426614174001"
READ_PATH = "projets/2t-bug/2tbug-synthese.md"
APPEND_PATH = "projets/2t-bug/2tbug-synthese"
CTX = agents.HookCallbackContext(agents.CallbackSession(id="session", turn_id="turn"))


def marker(run_id: str) -> str:
    return f"<!-- devaz-knowledge-sync:run={run_id} -->"


def existing_append(run_id: str = OTHER_RUN_ID) -> str:
    return (
        f"## Synchronisation 2tbug — 2026-12-22T15:30:00+00:00\n{marker(run_id)}"
        "\n\n### État\nÀ jour."
    )


def new_note(run_id: str = OTHER_RUN_ID) -> str:
    return f"# Synchronisation 2tbug — 2T Bug\n{existing_append(run_id)}"


def make_call(
    tool_id: str, arguments: Mapping[str, object] | None = None
) -> agents.hook.PreToolCall:
    return agents.hook.PreToolCall(
        turn_id="turn",
        tool_name=tool_id.rsplit(".", 1)[-1],
        tool_id=tool_id,
        tool_call_id="call",
        arguments=dict(arguments or {}),
    )


def make_post(
    call: agents.hook.PreToolCall,
    tool_result: agents.ToolResult,
    error: agents.ProtocolError | None = None,
) -> agents.hook.PostToolCall:
    return agents.hook.PostToolCall(
        turn_id=call.turn_id,
        tool_name=call.tool_name,
        tool_id=call.tool_id,
        tool_call_id=call.tool_call_id,
        arguments=call.arguments,
        tool_result=tool_result,
        error=error,
    )


async def read_note(
    guard: SyncGuardrail, content: str, *, path: str = READ_PATH, error: bool = False
) -> None:
    call = make_call(READ_NOTE_TOOL, {"path": path})
    await guard.pre_tool_call(CTX, call)
    result = agents.ToolResult(
        content=[agents.TextContentBlock(text=content)],
        is_error=error,
    )
    await guard.post_tool_call(CTX, make_post(call, result))


async def append(
    guard: SyncGuardrail, content: str, *, path: str = APPEND_PATH
) -> agents.HookDecision | None:
    return await guard.pre_tool_call(
        CTX, make_call(APPEND_NOTE_TOOL, {"path": path, "content": content})
    )


@pytest.mark.parametrize("tool_id", sorted(ALLOWED_TOOL_IDS - {APPEND_NOTE_TOOL, READ_NOTE_TOOL}))
async def test_allowed_non_write_tools_pass(tool_id: str) -> None:
    guard = SyncGuardrail()
    assert await guard.pre_tool_call(CTX, make_call(tool_id)) is None


@pytest.mark.parametrize(
    "tool_id",
    [
        "connector_devaz_knowledge_1eb9.write_note",
        "connector_devaz_knowledge_1eb9.reindex",
        "connector_2tbug_e04f.update_ticket",
        "connector_2tbug_e04f.create_ticket",
        "connector_2tbug_e04f.delete_ticket",
        "file_system.bash",
        "client.unknown",
    ],
)
async def test_forbidden_tools_are_blocked(tool_id: str) -> None:
    guard = SyncGuardrail()
    decision = await guard.pre_tool_call(CTX, make_call(tool_id))
    assert decision is not None
    assert "refusé" in decision.message


async def test_append_without_read_is_blocked() -> None:
    decision = await append(SyncGuardrail(), existing_append())
    assert decision is not None
    assert "Lis d'abord" in decision.message


async def test_append_to_unmapped_path_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Note", path="projets/autre/note.md")
    decision = await append(guard, existing_append(), path="projets/autre/note")
    assert decision is not None
    assert "Lis d'abord" in decision.message or "non autorisé" in decision.message


async def test_valid_append_to_existing_note_passes() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    assert await append(guard, existing_append()) is None


async def test_duplicate_run_marker_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, f"# Existante\n{marker(RUN_ID)}")
    decision = await append(guard, existing_append(RUN_ID))
    assert decision is not None
    assert "déjà présent" in decision.message


async def test_second_append_requires_a_fresh_read() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    assert await append(guard, existing_append()) is None
    decision = await append(guard, existing_append(RUN_ID))
    assert decision is not None
    assert "Lis d'abord" in decision.message


async def test_explicitly_missing_note_can_be_created_with_title() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "Note not found", error=True)
    assert await append(guard, new_note()) is None


async def test_not_found_protocol_error_without_content_allows_creation() -> None:
    guard = SyncGuardrail()
    call = make_call(READ_NOTE_TOOL, {"path": READ_PATH})
    await guard.pre_tool_call(CTX, call)
    error = agents.ProtocolError(message="Note not found", code="not_found")
    await guard.post_tool_call(CTX, make_post(call, agents.ToolResult(), error=error))
    assert await append(guard, new_note()) is None


async def test_new_note_without_expected_title_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "Note not found", error=True)
    decision = await append(guard, existing_append())
    assert decision is not None
    assert "titre" in decision.message


async def test_existing_note_append_with_wrong_heading_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    decision = await append(guard, f"## Autre section\n{marker(OTHER_RUN_ID)}")
    assert decision is not None
    assert "commencer par" in decision.message


async def test_read_permission_error_blocks_append() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "Permission denied", error=True)
    decision = await append(guard, existing_append())
    assert decision is not None
    assert "lecture précédente a échoué" in decision.message


@pytest.mark.parametrize(
    "content",
    [
        "## Synchronisation 2tbug — sans marqueur",
        f"## Synchronisation 2tbug\n{marker(RUN_ID)}\n{marker(OTHER_RUN_ID)}",
        "## Synchronisation 2tbug\n<!-- devaz-knowledge-sync:run=invalid -->",
    ],
)
async def test_invalid_run_markers_are_blocked(content: str) -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    decision = await append(guard, content)
    assert decision is not None
    assert "marqueur" in decision.message


async def test_valid_read_after_error_allows_append() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "Permission denied", error=True)
    await read_note(guard, "# Existante")
    assert await append(guard, existing_append()) is None


async def test_read_of_another_project_does_not_authorize_append() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Budget", path="projets/2t-budget/2tbug-synthese.md")
    decision = await append(guard, existing_append())
    assert decision is not None
    assert "Lis d'abord" in decision.message


async def test_list_notes_does_not_clear_fresh_read() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    call = make_call("connector_devaz_knowledge_1eb9.list_notes", {"dir": "projets/2t-bug"})
    assert await guard.pre_tool_call(CTX, call) is None
    assert await append(guard, existing_append()) is None


async def test_append_path_with_markdown_extension_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    decision = await append(guard, existing_append(), path=READ_PATH)
    assert decision is not None
    assert "sans extension" in decision.message


async def test_empty_append_content_is_blocked() -> None:
    guard = SyncGuardrail()
    await read_note(guard, "# Existante")
    decision = await append(guard, "")
    assert decision is not None
    assert "non vide" in decision.message


def test_result_text_helper_is_used_for_read_results() -> None:
    result = agents.ToolResult(content=[agents.TextContentBlock(text="contenu")])
    assert result_text(result) == "contenu"
