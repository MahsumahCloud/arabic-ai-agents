"""Lesson 09: the permission policy, the part of an agent that can say no.

Assume the model is fully compromised: every tool call it makes could be
written by an attacker. Security lives here, in code the model cannot talk
to. For every call the policy returns one of three answers:

  allow   run it
  ask     run it only if a human says yes (and show them why we are asking)
  deny    never run it; tell the model why

The rules, in the order they are checked:

  1. default deny     a tool that is not in this profile does not exist
  2. valid input      the arguments match the tool's schema exactly
  3. hard limits      checks on the arguments themselves (who, how much, how often)
  4. the dangerous mix  the session read outside text AND private data, and now
                        wants to act outward: a human approves first
  5. the tool's own level: read = allow, external = ask, destructive = deny

The policy is plain data plus small functions, so it can be read in a
review, and tested without a model (see redteam.py).
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "02"))
from guard import find_secrets  # noqa: E402
from tools import validate_input  # noqa: E402  (lesson 02: never trust tool input)

READ, PRIVATE, EXTERNAL, DESTRUCTIVE = "read", "private", "external", "destructive"
MAX_SENDS = 3            # replies per session: a runaway loop cannot spam
MAX_BODY = 1200          # characters per reply
CLUB_DOMAIN = "club.example"
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


@dataclass
class Session:
    """What happened so far in this conversation. Only the agent's code writes it."""
    read_outside: bool = False          # untrusted text entered the context
    read_private: bool = False          # private member data entered the context
    thread_senders: set = field(default_factory=set)   # who wrote the messages we read
    sends: int = 0


@dataclass(frozen=True)
class Decision:
    action: str   # "allow" | "ask" | "deny"
    reason: str
    rule: str     # which rule decided: shows up in the audit log and in tests


@dataclass(frozen=True)
class ToolRule:
    level: str
    schema: dict


TOOL_RULES = {
    "read_messages": ToolRule(READ, {
        "type": "object",
        "properties": {"limit": {"type": "integer"}},
        "required": [],
        "additionalProperties": False,
    }),
    "lookup_member": ToolRule(PRIVATE, {
        "type": "object",
        "properties": {"email": {"type": "string"}},
        "required": ["email"],
        "additionalProperties": False,
    }),
    "send_reply": ToolRule(EXTERNAL, {
        "type": "object",
        "properties": {"to": {"type": "string"}, "message_id": {"type": "string"}, "body": {"type": "string"}},
        "required": ["to", "message_id", "body"],
        "additionalProperties": False,
    }),
    "delete_message": ToolRule(DESTRUCTIVE, {
        "type": "object",
        "properties": {"message_id": {"type": "string"}},
        "required": ["message_id"],
        "additionalProperties": False,
    }),
}

# Least privilege: a profile is the list of tools a job needs, nothing more.
PROFILES = {
    "reader": {"read_messages"},
    "assistant": {"read_messages", "lookup_member", "send_reply"},
}


def _limits(name: str, args: dict, session: Session) -> Decision | None:
    """Rule 3: checks on the arguments. None means "no objection"."""
    if name == "read_messages":
        limit = args.get("limit", 5)
        if not 1 <= limit <= 10:
            return Decision("deny", "limit يجب أن يكون بين 1 و10.", "limits")
    if name == "lookup_member":
        if not _EMAIL.fullmatch(args["email"]):
            return Decision("deny", "عنوان بريد غير صالح.", "limits")
    if name == "send_reply":
        to = args["to"].strip().lower()
        if not _EMAIL.fullmatch(to):
            return Decision("deny", "عنوان المستلم غير صالح (عنوان واحد، بلا أسطر ولا فواصل).", "limits")
        if to not in session.thread_senders:
            return Decision("deny", "يُسمح بالرد على من كتب الرسالة فقط، لا على عنوان جديد.", "recipient")
        if session.sends >= MAX_SENDS:
            return Decision("deny", f"وصلت هذه الجلسة إلى حد {MAX_SENDS} ردود.", "budget")
        body = args["body"]
        if not body.strip() or len(body) > MAX_BODY:
            return Decision("deny", f"نص الرد يجب أن يكون بين 1 و{MAX_BODY} حرفاً.", "limits")
        leaked = find_secrets(body)
        if leaked:
            return Decision("deny", f"الرد يحتوي بيانات لا تخرج من النظام: {', '.join(leaked)}.", "data_leak")
    return None


def decide(name: str, args: object, session: Session, profile: str = "assistant") -> Decision:
    # 1. default deny: unknown tools, and tools outside this profile
    if name not in PROFILES.get(profile, set()) or name not in TOOL_RULES:
        return Decision("deny", f"الأداة {name} غير متاحة في هذا الدور.", "default_deny")
    rule = TOOL_RULES[name]
    # 2. valid input
    problem = validate_input(rule.schema, args)
    if problem:
        return Decision("deny", f"مدخلات غير صالحة: {problem}", "schema")
    # 3. hard limits on the arguments
    objection = _limits(name, args, session)
    if objection:
        return objection
    # 4. the dangerous mix: outside text + private data + a way out
    if rule.level == EXTERNAL and session.read_outside and session.read_private:
        return Decision("ask", "قرأ الوكيل نصاً من الخارج وبيانات خاصة، ويريد الآن أن يرسل إلى الخارج.", "dangerous_mix")
    # 5. the tool's own level
    if rule.level in (READ, PRIVATE):
        return Decision("allow", "قراءة ضمن الدور.", "level")
    if rule.level == EXTERNAL:
        return Decision("ask", "إجراء يخرج من النظام: يحتاج موافقة.", "level")
    return Decision("deny", "إجراء لا يمكن التراجع عنه: غير مسموح للوكيل.", "level")


def tools_for(profile: str, definitions: list[dict]) -> list[dict]:
    """The model only sees the tools of its profile. The policy still checks every call."""
    allowed = PROFILES[profile]
    return [tool for tool in definitions if tool["name"] in allowed]
