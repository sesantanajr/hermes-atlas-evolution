"""Hermes directory plugin entry point for Atlas Evolution."""

from .hermes_atlas_evolution import __version__
from .hermes_atlas_evolution.integration import register

__all__ = ["__version__", "register"]
