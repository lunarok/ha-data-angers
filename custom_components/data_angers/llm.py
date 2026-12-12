"""LLM tools of Data Angers: one tool per intent, for the Assist API.

LLM agents (OpenAI, Anthropic, Ollama…) using the "Assist" API call them to
answer questions about waste, transport, car parks, roadworks and air.
"""

from __future__ import annotations

from homeassistant.components.llm import LLMTools
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import intent
from homeassistant.helpers.llm import LLM_API_ASSIST, IntentTool, LLMContext

from .const import DOMAIN
from .intents import HANDLERS


@callback
def async_get_tools(
    hass: HomeAssistant, llm_context: LLMContext, api_id: str
) -> LLMTools | None:
    """One tool per Data Angers intent, while a place is set up."""
    if api_id != LLM_API_ASSIST or not hass.config_entries.async_loaded_entries(DOMAIN):
        return None
    types = {handler.intent_type for handler in HANDLERS}
    tools = [
        IntentTool(
            f"{DOMAIN}__{_snake(handler.intent_type)}",
            handler,
            integration=DOMAIN,
        )
        for handler in intent.async_get(hass)
        if handler.intent_type in types
    ]
    return LLMTools(tools=tools) if tools else None


def _snake(intent_type: str) -> str:
    """ "DataAngersNextCollection" -> "next_collection"."""
    name = intent_type.removeprefix("DataAngers")
    return "".join(f"_{c.lower()}" if c.isupper() else c for c in name).lstrip("_")
