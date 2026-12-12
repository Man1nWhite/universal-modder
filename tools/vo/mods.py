"""The mod registry: `--mod` name -> config and mod module.

A new voice is a new mod module (`hila.py`, `geralt.py`, `arivus.py`), one entry in each
map here, and a takes table plus sources — no backend changes. The value for
`--mod` is the map key.
"""
from __future__ import annotations

from . import arivus, geralt, hila
from .config import BeardlibMod, StreamMod

#: `--mod` name -> the config the backends build from
CONFIGS: dict[str, StreamMod | BeardlibMod] = {
    "hila": hila.CONFIG,
    "geralt": geralt.CONFIG,
    "arivus": arivus.CONFIG,
}

#: `--mod` name -> the mod module (takes, heuristics, renderers, fitting)
MODULES = {
    "hila": hila,
    "geralt": geralt,
    "arivus": arivus,
}

assert set(CONFIGS) == set(MODULES), "a mod needs both a config and a module"
