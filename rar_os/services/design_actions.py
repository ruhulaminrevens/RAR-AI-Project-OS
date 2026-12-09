"""RAR-native Impeccable-inspired advice, not the upstream engine."""
import re

GROUPS = {
    "review": ("critique", "audit"),
    "plan": ("shape", "init", "document", "craft"),
    "refine": ("extract", "polish", "harden", "clarify", "adapt", "optimize", "onboard",
               "bolder", "quieter", "distill", "colorize", "typeset", "layout", "animate",
               "delight", "overdrive"),
    "external": ("live", "generate"),
}
MODES = ("operate", "persuade", "read", "experience")
ACTION = re.compile(r"^\s*[/\$]?impeccable(?:\s+(\S+))?(?:\s|$)", re.I)


def advise(task):
    """Recognize an explicit skill request only; return no raw task or path."""
    match = ACTION.match(task)
    if not match:
        return None
    action = (match.group(1) or "").lower()
    group = next((g for g, actions in GROUPS.items() if action in actions), None)
    status = ("MENU" if not action else "UNKNOWN_ACTION" if group is None else
              "EXTERNAL_TOOL_NOT_ENABLED" if group == "external" else "ADVISORY")
    scope = {
        "review": "read-only review; record evidence, do not edit",
        "plan": "plan or capture context only within explicit owner scope",
        "refine": "review first; edit only authorized target and preserve behavior",
        "external": "optional upstream tooling not installed; separate review required",
    }.get(group, "choose a supported action and concrete target")
    return {
        "source": "RAR-native Impeccable-inspired workflow",
        "status": status,
        "action": action if group else None,
        "group": group,
        "scope": scope,
        "modes": list(MODES),
        "available_actions": {g: list(actions) for g, actions in GROUPS.items()},
        "guide": ".rar-ai/DESIGN_GUIDE.md section 8",
        "execution": "NOT_RUN",
        "detector": "NOT_RUN",
        "upstream_installed": False,
        "review_required": True,
    }
