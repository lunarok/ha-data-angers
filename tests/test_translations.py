"""Every key the integration can show has a French and an English label."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).parents[1] / "custom_components" / "data_angers"
FLOW = (ROOT / "config_flow.py").read_text(encoding="utf-8") + (
    ROOT / "flow_common.py"
).read_text(encoding="utf-8")


def _load(lang: str) -> dict:
    return json.loads((ROOT / "translations" / f"{lang}.json").read_text("utf-8"))


ERRORS = set(re.findall(r'errors\[[^\]]+\] = "(\w+)"', FLOW)) | set(
    re.findall(r'return "(\w+)"', FLOW)
)
ABORTS = set(re.findall(r'reason="(\w+)"', FLOW)) | {
    "already_configured",
    "reconfigure_successful",
    "reauth_successful",
}
STEPS = set(re.findall(r'step_id="(\w+)"', FLOW))


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_flow_labels(lang: str) -> None:
    """Errors, aborts and steps of the config flow are translated."""
    strings = _load(lang)
    assert {"invalid_auth", "atmo_cannot_connect", "cannot_connect"} <= ERRORS
    for error in ERRORS:
        assert error in strings["config"]["error"], error
    for error in ("invalid_auth", "atmo_cannot_connect"):
        assert error in strings["config_subentries"]["device"]["error"], error
    for reason in ABORTS:
        assert reason in strings["config"]["abort"], reason
    assert "options" not in strings
    steps = set(strings["config"]["step"])
    assert steps >= STEPS, STEPS - steps


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_modules_and_devices(lang: str) -> None:
    """Each module has a label starting with a capital, and its device a name."""
    strings = _load(lang)
    options = strings["selector"]["modules"]["options"]
    for module in ("waste", "air", "pollen"):
        assert options[module][0].isupper(), module
        assert strings["device"][module]["name"][0].isupper(), module


def test_same_keys() -> None:
    """French and English files have the same keys."""

    def keys(node: dict, prefix: str = "") -> set[str]:
        out = set()
        for key, value in node.items():
            path = f"{prefix}.{key}"
            out |= keys(value, path) if isinstance(value, dict) else {path}
        return out

    assert keys(_load("fr")) == keys(_load("en"))


DEVICE_FLOW = (ROOT / "device_flow.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_device_flow_labels(lang: str) -> None:
    """Steps, menu, errors and aborts of the device flow are translated."""
    strings = _load(lang)["config_subentries"]["device"]
    assert {"user", "reconfigure"} <= set(strings["initiate_flow"])
    for step in set(re.findall(r'step_id="(\w+)"', DEVICE_FLOW)):
        assert step in strings["step"], step
    for error in set(re.findall(r'errors\[[^\]]+\] = "(\w+)"', DEVICE_FLOW)):
        assert error in strings["error"], error
    assert set(strings["step"]["user"]["menu_options"]) == {
        "waste",
        "dropoff",
        "air",
        "pollen",
        "stop",
        "parking",
        "works",
    }
    for reason in set(re.findall(r'reason="(\w+)"', DEVICE_FLOW)):
        assert reason in strings["abort"], reason
