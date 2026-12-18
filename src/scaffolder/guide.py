"""Beginner guidance shared by the setup window and START-HERE.md.

Everything specific to a choice comes from the profiles ("description", "chosen", "first_session",
"recommended") and from layers/glossary.toml, so this module holds no technology knowledge.
"""
import tomllib

from .layers import KIND_ORDER, LAYERS_DIR

GLOSSARY_FILE = LAYERS_DIR / "glossary.toml"

KIND_TITLES = {
    "category": "What you are making", "platform": "Where people will use it", "target": "Host program",
    "stack": "How it is built", "state": "Starting point", "ai": "AI coding tools",
    "distribution": "How you will share it", "feature": "Extras",
}

WORKFLOW_GUIDANCE = {
    "simple": "Work in one main copy and save small, checked changes. A straightforward choice when working on your own.",
    "feature_branches": "Give each task its own line of changes (a branch), then combine it with the main version after checking it.",
    "parallel_agents": "Give each coding assistant its own line of changes and preferably its own working folder, so they can work at the same time.",
}

STARTER_PROMPT = (
    "Read AGENTS.md, PROJECT_SPEC.md and START-HERE.md. Then interview me, one question at a time, "
    "to answer every TO CONFIRM in PROJECT_SPEC.md (use the spec-interview workflow if you have it). "
    "Write my answers into PROJECT_SPEC.md as we go. Do not write any code yet."
)

NO_AI_FIRST_SESSION = ("You did not choose an AI coding tool. Any assistant that reads `AGENTS.md` can work on "
                       "this project: open the project folder in it and start a conversation.")


def load_glossary(path=GLOSSARY_FILE) -> dict:
    """Return {key: (label, text)} in file order; an unreadable glossary gives no terms."""
    try:
        with open(path, "rb") as f:
            terms = tomllib.load(f).get("terms", {})
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    return {key: (entry["label"], entry["text"]) for key, entry in terms.items()
            if isinstance(entry, dict) and isinstance(entry.get("label"), str) and isinstance(entry.get("text"), str)}


def explanation(layer) -> str:
    """What a choice did to the project, falling back to its description."""
    return layer.data.get("chosen") or layer.data.get("description", "")


def chosen_layers(layers, implied=frozenset()) -> list:
    """Visible choices in the order people make them; implied and hidden layers and the starting point are details."""
    order = {kind: n for n, kind in enumerate(KIND_ORDER)}
    shown = [l for l in layers if l.kind not in ("base", "state") and not l.hidden and l.ref not in implied]
    return sorted(shown, key=lambda l: order[l.kind])


def choice_summary(layers, implied=frozenset(), git=None, workflow="simple") -> list:
    """[(heading, label, meaning)] for every visible choice, plus the Git choice when known."""
    rows = [(KIND_TITLES.get(l.kind, l.kind), l.label, explanation(l)) for l in chosen_layers(layers, implied)]
    if git is True:
        rows.append(("Change history", f"Git ({workflow.replace('_', ' ')})",
                     "Git keeps a history of changes on your computer. " + WORKFLOW_GUIDANCE.get(workflow, "")))
    elif git is False:
        rows.append(("Change history", "No Git", "No change history is kept; you can add Git later."))
    return rows


def summary_markdown(rows) -> str:
    return "\n".join(f"- **{heading}: {label}.** {meaning}" for heading, label, meaning in rows)


def first_session_steps(layers) -> list:
    """How to open the project in each chosen AI tool."""
    steps = [(l.label, l.data["first_session"]) for l in layers
             if l.kind == "ai" and not l.hidden and l.data.get("first_session")]
    return steps


def first_session_markdown(layers) -> str:
    steps = first_session_steps(layers)
    if not steps:
        return NO_AI_FIRST_SESSION
    lines = ["Open the project in your AI tool:", ""]
    lines += [f"- **{label}:** {text}" for label, text in steps]
    return "\n".join(lines)


def glossary_markdown(glossary=None) -> str:
    glossary = load_glossary() if glossary is None else glossary
    return "\n".join(f"- **{label}:** {text}" for label, text in glossary.values())
