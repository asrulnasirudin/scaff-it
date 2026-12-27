"""Beginner guidance shared by the setup window and START-HERE.md.

Everything specific to a choice comes from the profiles ("description", "chosen", "first_session",
"recommended") and from layers/glossary.toml, so this module holds no technology knowledge.
"""
import tomllib
from dataclasses import dataclass

from .layers import KIND_ORDER, LAYERS_DIR

GLOSSARY_FILE = LAYERS_DIR / "glossary.toml"

KIND_TITLES = {
    "category": "What you are making", "platform": "Where people will use it", "target": "Host program",
    "stack": "How it is built", "state": "Starting point", "ai": "AI coding tools",
    "distribution": "How you will share it", "privacy": "Information about people", "versioning": "Version numbers",
    "guide": "User guide", "guide_when": "When to update the guide", "guide_style": "Guide style", "feature": "Extras",
}

# Broad kinds of project, in menu order. A profile joins one or more with `group`; one without it stands alone.
GROUPS = {
    "visuals": ("Creative visuals and audio", "Posters, illustration, video, motion, 3D, screen designs, social media and music."),
    "stories": ("Creative writing", "Novels, stories, scripts, social media posts and course books."),
    "apps": ("Applications", "Apps for computers, phones or the web, games, and plugins for other programs."),
    "web": ("Website", "Pages people mostly read, such as a company site, portfolio or blog. For accounts, bookings or a shop, "
            "choose Applications, then Web app."),
    "academic": ("Academic and teaching", "A thesis, article, report or research project, or lessons and training."),
    "engineering": ("Engineering and simulation", "Parts and products with exact sizes, and simulations of how something behaves."),
    "unsure": ("Not sure yet", "You are still exploring your idea. You get a general starting folder, and your AI assistant "
               "helps you decide."),
}

WORKFLOW_GUIDANCE = {
    "simple": "Work in one main copy and save small, checked changes. A straightforward choice when working on your own.",
    "feature_branches": "Give each task its own line of changes (a branch), then combine it with the main version after checking it.",
    "parallel_agents": "Give each coding assistant its own line of changes and preferably its own working folder, so they can work at the same time.",
}

STARTER_PROMPT = (
    "Read AGENTS.md, PROJECT_SPEC.md and START-HERE.md. Then interview me, one question at a time, "
    "to fill in every TODO and TO CONFIRM in the documents START-HERE.md lists (use the spec-interview "
    "workflow if you have it). Write my answers into those documents as we go. Do not write any code yet."
)

NO_AI_FIRST_SESSION = ("You did not choose an AI coding tool. Any assistant that reads `AGENTS.md` can work on "
                       "this project: open the project folder in it and start a conversation.")

HANDOFF_PROMPT = "I'm switching to another assistant. Run the handoff workflow."
RESUME_PROMPT = "Run the start-session workflow and tell me where things stand. Do not change anything yet."
SWITCH_STEPS = (
    "Tell the current assistant you are switching, using the first message. It cannot tell by itself.",
    "Read its summary. If it says the changes are ready to commit, save a commit. Then close that session.",
    "Open the new assistant in the same project folder and send the second message.",
    "Check that its summary sounds right before you let it continue.",
)

SWITCHING = f"""
## Switching to another assistant

**After every finished task**, the assistant saves a checkpoint. You do not need a handoff for that.
**Only when you switch** to another assistant, or start a new session, ask for a handoff. An assistant
cannot tell that you are about to switch, so tell it first, even if the task is unfinished.

1. **Tell the current assistant:**

   > {HANDOFF_PROMPT}

2. **Read its summary.** If it says the changes are ready to commit, save a commit before you switch.
   Then close that session, so two assistants never change the same files.
3. **Open the new assistant in @@FOLDER@@** and send:

   > {RESUME_PROMPT}

4. **Check that its summary sounds right** before you let it continue.

**Forgot to hand off, or the assistant stopped suddenly?** Go to step 3. The new assistant checks who
worked last and which files changed since. If the handoff was missed, it tells you and asks before it
continues. Work done after the last checkpoint may need explaining, so tell it what you remember.

That check needs Python, and Git to see which files changed. Its record stays on this computer, so it
cannot see a handoff missed on another one.
"""


@dataclass
class Group:
    """A broad kind of project and the project types in it."""
    id: str
    label: str
    description: str
    types: list


def groups_of(layer) -> list:
    """The ids of the broad kinds a project type belongs to."""
    group = layer.data.get("group", [])
    return [group] if isinstance(group, str) else list(group)


def grouped(types) -> list:
    """Sort project types into broad groups: named groups, then types that stand alone, catch-alls last."""
    groups = [Group(key, label, text, [t for t in types if key in groups_of(t)])
              for key, (label, text) in GROUPS.items()]
    alone = [Group(t.id, t.label, t.data.get("description", ""), [t]) for t in types
             if not set(groups_of(t)) & set(GROUPS)]
    return [g for g in groups if g.types] + sorted(alone, key=lambda g: bool(g.types[0].data.get("last")))


def switching_markdown(has_agent, git=False, workflow="simple") -> str:
    """How to change assistants safely; empty when the project has no handoff workflows."""
    if not has_agent:
        return ""
    if git and workflow == "parallel_agents":
        return SWITCHING.replace("@@FOLDER@@", "the working folder that holds the unfinished task")
    return SWITCHING.replace("@@FOLDER@@", "this same project folder")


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
