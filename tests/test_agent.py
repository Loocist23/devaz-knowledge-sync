from mistralai import agents

from devaz_knowledge_sync.agent import INSTRUCTIONS, agent, create_agent
from devaz_knowledge_sync.guardrail import ALLOWED_TOOL_IDS, SyncGuardrail


def test_agent_has_append_only_guardrail() -> None:
    assert isinstance(agent, agents.Agent)
    guardrails = agent._bundle.harness.guardrails
    assert len(guardrails) == 1
    assert isinstance(guardrails[0], SyncGuardrail)


def test_agent_disables_subagents_skills_and_background_processes() -> None:
    builtins = agent.builtins
    assert builtins is not None
    assert not builtins.subagents
    assert not builtins.skills
    assert not builtins.background_processes


def test_instructions_cover_mapping_notifications_and_append_only() -> None:
    assert "list_notifications" in INSTRUCTIONS
    assert "write_note" in INSTRUCTIONS
    assert "projets/2t-bug/2tbug-synthese" in INSTRUCTIONS
    assert "projets/aiihub/2tbug-synthese" in INSTRUCTIONS


def test_required_connector_tools_are_allowed() -> None:
    assert "connector_2tbug_68c3.list_notifications" in ALLOWED_TOOL_IDS
    assert "connector_devaz_knowledge_1eb9.append_note" in ALLOWED_TOOL_IDS
    assert "connector_devaz_knowledge_1eb9.write_note" not in ALLOWED_TOOL_IDS


def test_agent_uses_current_2tbug_connector_and_credential() -> None:
    connectors = agent._bundle.harness.connectors or ()
    by_name = {connector.connector_name: connector for connector in connectors}
    assert by_name["2tbug_68c3"].credentials_name == "default"
    assert "2tbug_e04f" not in by_name


def test_create_agent_returns_independent_agent() -> None:
    other = create_agent()
    assert other is not agent
    assert other.name == "devaz-knowledge-sync"
