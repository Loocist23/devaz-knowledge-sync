import pytest

from devaz_knowledge_sync.cli import build_prompt
from devaz_knowledge_sync.projects import (
    ALLOWED_NOTE_PATHS,
    PROJECT_BY_KEY,
    PROJECTS,
    normalize_note_path,
    project_for_note_path,
)


def test_mapping_contains_nine_unique_projects_and_paths() -> None:
    assert len(PROJECTS) == 9
    assert len(PROJECT_BY_KEY) == 9
    assert len(ALLOWED_NOTE_PATHS) == 9
    assert set(PROJECT_BY_KEY) == {
        "2TB",
        "2TBU",
        "TALT",
        "2TPO",
        "2TT",
        "MINI",
        "PROJ",
        "2TC",
        "AIIHU",
    }


def test_project_paths_have_read_and_append_forms() -> None:
    project = PROJECT_BY_KEY["2TB"]
    assert project.note_path == "projets/2t-bug/2tbug-synthese"
    assert project.read_path == "projets/2t-bug/2tbug-synthese.md"
    assert project_for_note_path(project.read_path) == project
    assert project_for_note_path(project.note_path) == project


@pytest.mark.parametrize(
    "path",
    ["", "/absolute", "../secret", "projets//2t-bug", "projets/../secret", "projets\\2t-bug"],
)
def test_normalize_note_path_rejects_unsafe_paths(path: str) -> None:
    with pytest.raises(ValueError):
        normalize_note_path(path)


def test_normalize_note_path_strips_markdown_extension() -> None:
    assert (
        normalize_note_path(" projets/2t-bug/2tbug-synthese.md ") == "projets/2t-bug/2tbug-synthese"
    )


def test_prompt_defaults_to_all_projects() -> None:
    prompt = build_prompt()
    assert "les 9 projets" in prompt
    assert "begin_sync" in prompt


def test_prompt_can_limit_run_to_one_project() -> None:
    prompt = build_prompt("2TB")
    assert "uniquement le projet 2TB (2T Bug)" in prompt
    assert "les 9 projets" not in prompt
