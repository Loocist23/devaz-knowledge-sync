import argparse
import asyncio

from mistralai import agents

from .agent import agent
from .projects import PROJECT_BY_KEY, PROJECTS


def build_prompt(project_key: str | None = None) -> str:
    if project_key is None:
        scope = f"les {len(PROJECTS)} projets dans l'ordre du mapping"
    else:
        project = PROJECT_BY_KEY[project_key]
        scope = f"uniquement le projet {project.key} ({project.name})"
    return (
        f"Synchronise 2tbug vers Devaz Knowledge pour {scope}. "
        "Commence par begin_sync et suis la procédure."
    )


async def run(project_key: str | None = None) -> None:
    state = await agent.run(build_prompt(project_key))
    print(state.text)
    if isinstance(state, agents.Blocked):
        for callback in state.callbacks:
            print(f"Action requise : {callback.title}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Synchronise 2tbug vers Devaz Knowledge en append-only."
    )
    parser.add_argument(
        "--project", choices=sorted(PROJECT_BY_KEY), help="Limite le run à une clé de projet."
    )
    args = parser.parse_args()
    asyncio.run(run(args.project))
