Data Angers **1.1.0**: Data Angers answers in Assist.

### New
- Six intents, in French and English: **where to dispose of a waste** (sorting guide, closest bin, recycling centre, tip), **next collections**, **next Irigo departures**, **free car park spaces**, **roadworks nearby** and **air quality and pollen**.
- **LLM agents** (OpenAI, Anthropic, Google, Ollama…) with the Assist API: each intent is a `data_angers__…` tool the agent calls by itself. Nothing to set up.
- **Built-in agent without an LLM**: sentences ready to copy into `config/custom_sentences/` (`docs/assist/custom_sentences/fr` and `en`), for example "where do I throw a pile", "when are the bins collected", "next tram at Ralliement".
- README: how to expose the useful entities to Assist.

### Change
- Home Assistant **2026.10** minimum (instead of 2026.3): the version of the current LLM tools system for integrations.

### Good to know
- The sorting guide is in French: even in English, name the waste in French ("pile", "bouteille").
- Entity names in the answers follow the language of Home Assistant.
