"""The Assist sentences shipped in docs/assist reach the right intents."""

from __future__ import annotations

from pathlib import Path

from hassil import Intents, recognize
import pytest
import yaml

from custom_components.data_angers.intents import HANDLERS

SENTENCES = Path(__file__).parents[1] / "docs" / "assist" / "custom_sentences"

CASES = {
    "fr": [
        ("où jeter une pile", "DataAngersWhereToDispose", {"waste": "pile"}),
        (
            "dans quelle poubelle va le carton pizza",
            "DataAngersWhereToDispose",
            {"waste": "carton pizza"},
        ),
        ("quand passent les poubelles", "DataAngersNextCollection", {}),
        (
            "quand est la prochaine collecte du tri",
            "DataAngersNextCollection",
            {"waste": "tri"},
        ),
        (
            "prochain tram à Ralliement",
            "DataAngersNextDeparture",
            {"name": "Ralliement"},
        ),
        ("prochains passages", "DataAngersNextDeparture", {}),
        (
            "combien de places au parking Mail",
            "DataAngersParking",
            {"name": "Mail"},
        ),
        ("y a-t-il des travaux près de chez moi", "DataAngersWorks", {}),
        ("quelle est la qualité de l'air aujourd'hui", "DataAngersAirPollen", {}),
        ("comment est le pollen", "DataAngersAirPollen", {}),
    ],
    "en": [
        ("where do I throw a pile", "DataAngersWhereToDispose", {"waste": "pile"}),
        ("when are the bins collected", "DataAngersNextCollection", {}),
        ("next tram at Ralliement", "DataAngersNextDeparture", {"name": "Ralliement"}),
        ("how many spaces at the Mail car park", "DataAngersParking", {"name": "Mail"}),
        ("are there roadworks near me", "DataAngersWorks", {}),
        ("what is the air quality today", "DataAngersAirPollen", {}),
    ],
}


@pytest.mark.parametrize("language", ["fr", "en"])
def test_sentences(language: str) -> None:
    """Each sample sentence gives its intent and its slot."""
    data = yaml.safe_load(
        (SENTENCES / language / "data_angers.yaml").read_text(encoding="utf-8")
    )
    assert set(data["intents"]) == {h.intent_type for h in HANDLERS}
    intents = Intents.from_dict(data)
    for sentence, intent_type, slots in CASES[language]:
        result = recognize(sentence, intents)
        assert result is not None, sentence
        assert result.intent.name == intent_type, sentence
        found = {name: str(e.value).strip() for name, e in result.entities.items()}
        assert found == slots, sentence
