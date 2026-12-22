from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Project:
    key: str
    name: str
    slug: str

    @property
    def note_path(self) -> str:
        return f"projets/{self.slug}/2tbug-synthese"

    @property
    def read_path(self) -> str:
        return f"{self.note_path}.md"


PROJECTS = (
    Project("2TB", "2T Bug", "2t-bug"),
    Project("2TBU", "2T Budget", "2t-budget"),
    Project("TALT", "2T Alternance", "2t-alternance"),
    Project("2TPO", "2T Post", "2t-post"),
    Project("2TT", "2T Transport", "2t-transport"),
    Project("MINI", "MinimalistLauncher", "minimalist-launcher"),
    Project("PROJ", "2T Design", "2t-design"),
    Project("2TC", "2T Chantier", "2t-chantier"),
    Project("AIIHU", "AIIHUB", "aiihub"),
)

PROJECT_BY_KEY = {project.key: project for project in PROJECTS}
ALLOWED_NOTE_PATHS = frozenset(project.note_path for project in PROJECTS)


def normalize_note_path(path: str) -> str:
    candidate = path.strip()
    if not candidate or candidate.startswith("/") or "\\" in candidate:
        raise ValueError("Le chemin de note doit être relatif et POSIX.")
    if any(part in {"", ".", ".."} for part in candidate.split("/")):
        raise ValueError("Le chemin de note contient un segment invalide.")
    if candidate.endswith(".md"):
        candidate = candidate[:-3]
    return candidate


def project_for_note_path(path: str) -> Project | None:
    try:
        normalized = normalize_note_path(path)
    except ValueError:
        return None
    return next((project for project in PROJECTS if project.note_path == normalized), None)
