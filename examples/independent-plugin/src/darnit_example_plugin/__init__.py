"""Independent example Darnit plugin."""

from importlib.resources import files
from pathlib import Path

from .implementation import ExampleSecurityImplementation


def get_framework_path() -> Path:
    """Return path to the bundled example.toml framework definition."""
    return Path(str(files(__package__) / "example.toml"))


def register() -> ExampleSecurityImplementation:
    """Entry point for darnit.implementations."""
    return ExampleSecurityImplementation()


__all__ = ["ExampleSecurityImplementation", "get_framework_path", "register"]
