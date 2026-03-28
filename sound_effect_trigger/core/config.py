"""Configuration management for Sound Effect Trigger.

Handles loading, saving, and validating project configurations
including MIDI mappings, audio settings, and application preferences.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_DIR = Path.home() / ".sound_effect_trigger"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"
DEFAULT_PROJECTS_DIR = DEFAULT_CONFIG_DIR / "projects"


class MIDIMapping(BaseModel):
    """A single MIDI control-to-sound mapping."""

    control_name: str = ""
    midi_channel: int = 0
    midi_note_or_cc: int = 0
    midi_type: str = "note"  # "note" or "cc"
    sound_file: str = ""
    volume: float = Field(default=1.0, ge=0.0, le=1.0)
    loop: bool = False
    label: str = ""

    @property
    def display_name(self) -> str:
        return self.label or self.control_name or f"MIDI {self.midi_type} {self.midi_note_or_cc}"


class ProjectConfig(BaseModel):
    """A project configuration containing all mappings for a show/performance."""

    name: str = "Untitled Project"
    description: str = ""
    mappings: list[MIDIMapping] = Field(default_factory=list)
    master_volume: float = Field(default=0.8, ge=0.0, le=1.0)
    midi_device_name: str = ""

    def add_mapping(self, mapping: MIDIMapping) -> None:
        self.mappings.append(mapping)

    def remove_mapping(self, index: int) -> None:
        if 0 <= index < len(self.mappings):
            self.mappings.pop(index)

    def get_mapping_for_midi(
        self, midi_type: str, channel: int, note_or_cc: int
    ) -> Optional[MIDIMapping]:
        """Find a mapping matching the given MIDI event."""
        for mapping in self.mappings:
            if (
                mapping.midi_type == midi_type
                and mapping.midi_channel == channel
                and mapping.midi_note_or_cc == note_or_cc
                and mapping.sound_file
            ):
                return mapping
        return None


class AppConfig(BaseModel):
    """Global application configuration."""

    theme: str = "dark"
    last_project: str = ""
    window_width: int = 1200
    window_height: int = 800
    audio_buffer_size: int = 2048
    sample_rate: int = 44100


def ensure_config_dirs() -> None:
    """Create configuration directories if they don't exist."""
    DEFAULT_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    DEFAULT_PROJECTS_DIR.mkdir(parents=True, exist_ok=True)


def load_app_config() -> AppConfig:
    """Load the global application configuration."""
    ensure_config_dirs()
    if DEFAULT_CONFIG_FILE.exists():
        try:
            data = json.loads(DEFAULT_CONFIG_FILE.read_text())
            return AppConfig(**data)
        except Exception as e:
            logger.warning("Failed to load app config, using defaults: %s", e)
    return AppConfig()


def save_app_config(config: AppConfig) -> None:
    """Save the global application configuration."""
    ensure_config_dirs()
    DEFAULT_CONFIG_FILE.write_text(config.model_dump_json(indent=2))
    logger.info("App config saved to %s", DEFAULT_CONFIG_FILE)


def load_project(filepath: Path) -> ProjectConfig:
    """Load a project configuration from a JSON file."""
    data = json.loads(filepath.read_text())
    return ProjectConfig(**data)


def save_project(config: ProjectConfig, filepath: Path) -> None:
    """Save a project configuration to a JSON file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(config.model_dump_json(indent=2))
    logger.info("Project saved to %s", filepath)


def list_projects() -> list[Path]:
    """List all saved project files."""
    ensure_config_dirs()
    return sorted(DEFAULT_PROJECTS_DIR.glob("*.json"))
