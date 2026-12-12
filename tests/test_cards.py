"""The Lovelace cards shipped with the integration."""

from __future__ import annotations

from unittest.mock import patch

from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.data_angers import CARDS, CARDS_URL
from custom_components.data_angers.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component


async def test_cards_served(
    hass: HomeAssistant, hass_client: ClientSessionGenerator
) -> None:
    """The cards are served, and loaded in dashboards with the version."""
    hass.config.components.add("frontend")
    with patch("custom_components.data_angers.add_extra_js_url") as add_url:
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
    version = (await async_get_integration(hass, DOMAIN)).version
    assert [call.args[1] for call in add_url.call_args_list] == [
        f"{CARDS_URL}/{card}?v={version}" for card in CARDS
    ]

    client = await hass_client()
    response = await client.get(f"{CARDS_URL}/{CARDS[0]}")
    assert response.status == 200
    script = await response.text()
    for card in (
        "data-angers-air-card",
        "data-angers-pollen-card",
        "data-angers-waste-card",
    ):
        assert f'type: "{card}"' in script
