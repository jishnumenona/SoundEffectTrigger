"""Unit tests for configuration management."""

import json
import tempfile
from pathlib import Path

import pytest

from sound_effect_trigger.core.config import (
    AppConfig,
    MIDIMapping,
    ProjectConfig,
    load_project,
    save_project,
)


class TestMIDIMapping:
    def test_default_values(self):
        mapping = MIDIMapping()
        assert mapping.control_name == ""
        assert mapping.midi_channel == 0
        assert mapping.midi_note_or_cc == 0
        assert mapping.midi_type == "note"
        assert mapping.sound_file == ""
        assert mapping.volume == 1.0
        assert mapping.loop is False

    def test_display_name_with_label(self):
        mapping = MIDIMapping(label="Thunder")
        assert mapping.display_name == "Thunder"

    def test_display_name_with_control_name(self):
        mapping = MIDIMapping(control_name="Pad 1 - Deck 1")
        assert mapping.display_name == "Pad 1 - Deck 1"

    def test_display_name_fallback(self):
        mapping = MIDIMapping(midi_type="note", midi_note_or_cc=36)
        assert "36" in mapping.display_name

    def test_volume_clamping(self):
        mapping = MIDIMapping(volume=0.5)
        assert mapping.volume == 0.5

    def test_serialization_roundtrip(self):
        mapping = MIDIMapping(
            control_name="Pad 1",
            midi_channel=0,
            midi_note_or_cc=36,
            midi_type="note",
            sound_file="/path/to/sound.wav",
            volume=0.75,
            loop=True,
            label="Thunder",
        )
        data = mapping.model_dump()
        restored = MIDIMapping(**data)
        assert restored == mapping


class TestProjectConfig:
    def test_default_project(self):
        project = ProjectConfig()
        assert project.name == "Untitled Project"
        assert project.mappings == []
        assert project.master_volume == 0.8

    def test_add_mapping(self):
        project = ProjectConfig()
        mapping = MIDIMapping(label="Test")
        project.add_mapping(mapping)
        assert len(project.mappings) == 1
        assert project.mappings[0].label == "Test"

    def test_remove_mapping(self):
        project = ProjectConfig()
        project.add_mapping(MIDIMapping(label="A"))
        project.add_mapping(MIDIMapping(label="B"))
        project.remove_mapping(0)
        assert len(project.mappings) == 1
        assert project.mappings[0].label == "B"

    def test_remove_mapping_invalid_index(self):
        project = ProjectConfig()
        project.remove_mapping(5)  # Should not raise
        assert len(project.mappings) == 0

    def test_get_mapping_for_midi(self):
        project = ProjectConfig()
        mapping = MIDIMapping(
            midi_type="note",
            midi_channel=0,
            midi_note_or_cc=36,
            sound_file="/test.wav",
        )
        project.add_mapping(mapping)

        found = project.get_mapping_for_midi("note", 0, 36)
        assert found is not None
        assert found.sound_file == "/test.wav"

    def test_get_mapping_for_midi_not_found(self):
        project = ProjectConfig()
        assert project.get_mapping_for_midi("note", 0, 99) is None

    def test_get_mapping_ignores_empty_sound(self):
        project = ProjectConfig()
        mapping = MIDIMapping(midi_type="note", midi_channel=0, midi_note_or_cc=36)
        project.add_mapping(mapping)
        assert project.get_mapping_for_midi("note", 0, 36) is None

    def test_save_and_load_project(self):
        project = ProjectConfig(name="Test Show")
        project.add_mapping(
            MIDIMapping(
                label="Thunder",
                midi_type="note",
                midi_channel=0,
                midi_note_or_cc=36,
                sound_file="/sounds/thunder.wav",
                volume=0.9,
            )
        )

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            filepath = Path(f.name)

        try:
            save_project(project, filepath)
            loaded = load_project(filepath)
            assert loaded.name == "Test Show"
            assert len(loaded.mappings) == 1
            assert loaded.mappings[0].label == "Thunder"
            assert loaded.mappings[0].volume == 0.9
        finally:
            filepath.unlink(missing_ok=True)


class TestAppConfig:
    def test_default_values(self):
        config = AppConfig()
        assert config.theme == "dark"
        assert config.window_width == 1200
        assert config.window_height == 800
        assert config.audio_buffer_size == 2048
        assert config.sample_rate == 44100

    def test_serialization(self):
        config = AppConfig(window_width=1400)
        data = config.model_dump()
        restored = AppConfig(**data)
        assert restored.window_width == 1400
