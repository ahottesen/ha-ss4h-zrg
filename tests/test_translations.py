"""The Norwegian and English texts must describe the same fields."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TRANSLATIONS = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "ss4h_zrg"
    / "translations"
)


def _keys(node: Any, prefix: str = "") -> set[str]:
    if not isinstance(node, dict):
        return {prefix}
    keys: set[str] = set()
    for key, value in node.items():
        keys |= _keys(value, f"{prefix}.{key}" if prefix else key)
    return keys


def _load(language: str) -> Any:
    return json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))


def test_norwegian_and_english_have_the_same_keys() -> None:
    assert _keys(_load("nb")) == _keys(_load("en"))
