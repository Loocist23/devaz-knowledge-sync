from typing import override

from mistralai import agents
from pydantic import Field

from .projects import ALLOWED_NOTE_PATHS, normalize_note_path, project_for_note_path
from .sync_protocol import extract_run_ids, extract_single_run_id, is_not_found_error, result_text

READ_NOTE_TOOL = "connector_devaz_knowledge_1eb9.read_note"
APPEND_NOTE_TOOL = "connector_devaz_knowledge_1eb9.append_note"
ALLOWED_TOOL_IDS = frozenset(
    {
        "client.begin_sync",
        "builtin.auth.list_unauthenticated_sources",
        "builtin.auth.request_sign_in",
        "connector_2tbug_68c3.list_projects",
        "connector_2tbug_68c3.list_tickets",
        "connector_2tbug_68c3.get_ticket",
        "connector_2tbug_68c3.get_ticket_history",
        "connector_2tbug_68c3.list_notifications",
        "connector_devaz_knowledge_1eb9.search",
        "connector_devaz_knowledge_1eb9.read_note",
        "connector_devaz_knowledge_1eb9.list_notes",
        APPEND_NOTE_TOOL,
    }
)


class SyncGuardrail(agents.Hook):
    read_path: str | None = None
    read_missing: bool = False
    read_error: str | None = None
    read_run_ids: list[str] = Field(default_factory=list)

    @override
    async def pre_tool_call(
        self,
        ctx: agents.HookCallbackContext,
        call: agents.hook.PreToolCall,
    ) -> agents.HookDecision | None:
        if call.tool_id not in ALLOWED_TOOL_IDS:
            return agents.skip(f"Outil refusé par la politique append-only : {call.tool_id}.")
        if call.tool_id == READ_NOTE_TOOL:
            self._clear_read()
            return None
        if call.tool_id != APPEND_NOTE_TOOL:
            return None

        path_value = call.arguments.get("path")
        content = call.arguments.get("content")
        if not isinstance(path_value, str) or not isinstance(content, str) or not content.strip():
            return agents.skip("append_note exige un path et un content Markdown non vide.")
        if path_value.strip().endswith(".md"):
            return agents.skip("append_note attend un chemin sans extension .md.")
        try:
            path = normalize_note_path(path_value)
        except ValueError as error:
            return agents.skip(str(error))
        if path not in ALLOWED_NOTE_PATHS:
            return agents.skip(f"Chemin de note non autorisé : {path}.")
        if self.read_path != path:
            return agents.skip(f"Lis d'abord {path}.md avec read_note avant tout ajout.")
        if self.read_error is not None:
            return agents.skip(f"La lecture précédente a échoué : {self.read_error}")

        run_id = extract_single_run_id(content)
        if run_id is None:
            return agents.skip(
                "Le contenu doit contenir exactement un marqueur de run UUID valide."
            )
        if run_id in self.read_run_ids:
            return agents.skip(
                f"Le run {run_id} est déjà présent dans cette note ; aucun doublon ajouté."
            )

        project = project_for_note_path(path)
        if self.read_missing:
            expected_title = f"# Synchronisation 2tbug — {project.name if project else path}"
            if not content.startswith(f"{expected_title}\n"):
                return agents.skip(
                    f"Pour une nouvelle note, commence par le titre : {expected_title}"
                )
        elif not content.lstrip().startswith("## Synchronisation 2tbug"):
            return agents.skip(
                "Pour une note existante, le contenu doit commencer par une section "
                "## Synchronisation 2tbug."
            )
        if "## Synchronisation 2tbug" not in content:
            return agents.skip("Il manque la section ## Synchronisation 2tbug.")

        self._clear_read()
        return None

    @override
    async def post_tool_call(
        self,
        ctx: agents.HookCallbackContext,
        result: agents.hook.PostToolCall,
    ) -> None:
        if result.tool_id != READ_NOTE_TOOL:
            return None
        path_value = result.arguments.get("path")
        if not isinstance(path_value, str):
            self._clear_read()
            return None
        try:
            path = normalize_note_path(path_value)
        except ValueError:
            self._clear_read()
            return None
        if path not in ALLOWED_NOTE_PATHS:
            self._clear_read()
            return None

        text = result_text(result.tool_result) or (result.error.message if result.error else "")
        self.read_path = path
        self.read_missing = False
        self.read_error = None
        self.read_run_ids = extract_run_ids(text)
        if result.tool_result.is_error or result.error is not None:
            self.read_run_ids = []
            if is_not_found_error(text):
                self.read_missing = True
            else:
                self.read_error = text or (
                    result.error.message if result.error else "read_note a échoué."
                )
        return None

    def _clear_read(self) -> None:
        self.read_path = None
        self.read_missing = False
        self.read_error = None
        self.read_run_ids = []
