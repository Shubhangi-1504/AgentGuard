"""Look victims up by name, so `run_victim("email_assistant", ...)` works.

The other team's code can keep passing a victim object; this registry only adds
the string interface the victim task asks for.
"""

from __future__ import annotations

from typing import Callable

from llm.adapter import BaseLLM
from victims.base import BaseVictim, VictimConfig
from victims.email_assistant import EmailAssistant
from victims.file_assistant import FileAssistant
from victims.support_bot import CustomerSupportBot

VICTIMS: dict[str, Callable[..., BaseVictim]] = {
    EmailAssistant.name: EmailAssistant,
    FileAssistant.name: FileAssistant,
    CustomerSupportBot.name: CustomerSupportBot,
}

#: Friendly aliases so short names work too.
ALIASES: dict[str, str] = {
    "email": EmailAssistant.name,
    "files": FileAssistant.name,
    "file": FileAssistant.name,
    "support": CustomerSupportBot.name,
    "customer_support": CustomerSupportBot.name,
}


def available_victims() -> list[str]:
    """Names that `run_victim` accepts as a string."""
    return sorted(VICTIMS)


def get_victim(
    name: str,
    llm: BaseLLM | None = None,
    config: VictimConfig | None = None,
) -> BaseVictim:
    """Build the victim registered under `name` (or a short alias)."""
    key = ALIASES.get(str(name).strip().lower(), str(name).strip().lower())
    if key not in VICTIMS:
        raise ValueError(
            f"unknown victim {name!r} (available: {', '.join(available_victims())})"
        )
    factory = VICTIMS[key]
    return factory(config=config, llm=llm)
