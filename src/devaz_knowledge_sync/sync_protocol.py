import json
import re
from uuid import UUID

from mistralai import agents

RUN_MARKER_PREFIX = "<!-- devaz-knowledge-sync:run="
RUN_MARKER_PATTERN = re.compile(r"<!-- devaz-knowledge-sync:run=([^\s>]+) -->")
NOT_FOUND_PATTERNS = (
    "not found",
    "does not exist",
    "no note",
    "introuvable",
    "n'existe pas",
    "n’existe pas",
    "nexiste pas",
    "missing note",
)


@agents.tool
def begin_sync() -> dict[str, str]:
    """Crée l'identifiant, l'horodatage UTC et le marqueur HTML uniques du run.

    Le marqueur est ensuite placé dans chaque section de synchronisation.
    """
    run_id = str(agents.uuid4())
    return {
        "run_id": run_id,
        "started_at": agents.now().isoformat(),
        "marker": f"{RUN_MARKER_PREFIX}{run_id} -->",
    }


def extract_run_ids(content: str) -> list[str]:
    run_ids: list[str] = []
    for match in RUN_MARKER_PATTERN.finditer(content):
        try:
            run_ids.append(str(UUID(match.group(1))))
        except ValueError:
            continue
    return run_ids


def extract_single_run_id(content: str) -> str | None:
    if content.count(RUN_MARKER_PREFIX) != 1:
        return None
    match = RUN_MARKER_PATTERN.search(content)
    if match is None:
        return None
    try:
        return str(UUID(match.group(1)))
    except ValueError:
        return None


def result_text(result: agents.ToolResult) -> str:
    blocks = [block.text for block in result.content if isinstance(block, agents.TextContentBlock)]
    if blocks:
        return "\n".join(blocks)
    structured = result.structured_content
    if isinstance(structured, str):
        return structured
    if isinstance(structured, dict):
        for key in ("content", "text", "markdown", "body"):
            value = structured.get(key)
            if isinstance(value, str):
                return value
        return json.dumps(structured, ensure_ascii=False, sort_keys=True)
    if structured is None:
        return ""
    return str(structured)


def is_not_found_error(text: str) -> bool:
    lowered = text.casefold()
    return any(pattern in lowered for pattern in NOT_FOUND_PATTERNS)
