"""The plugin interface.

A plugin is any object with a ``name`` and a ``register_cli`` method. Plugins are
found through the ``replicnyainator.plugins`` entry-point group, so a plugin can
live in its own repo and package, and only needs to depend on this interface.
The core talks to Hermes (or any other harness) through adapters, so plugins never
import a harness directly.
"""

from __future__ import annotations

import argparse
from importlib.metadata import entry_points
from typing import Protocol, runtime_checkable

ENTRY_POINT_GROUP = "replicnyainator.plugins"


@runtime_checkable
class Plugin(Protocol):
    name: str
    description: str

    def register_cli(self, subparsers: argparse._SubParsersAction) -> None:
        """Add this plugin's subcommand (and its own subcommands) to the CLI."""


def discover_plugins() -> list[Plugin]:
    plugins: list[Plugin] = []
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        obj = ep.load()
        if isinstance(obj, Plugin):
            plugins.append(obj)
    return sorted(plugins, key=lambda p: p.name)
