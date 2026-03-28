"""Unit tests for trigger engine module."""

from unittest.mock import MagicMock, patch

import pytest

from sound_effect_trigger.core.config import MIDIMapping, ProjectConfig
from sound_effect_trigger.core.midi_controller import MIDIEvent, MIDIEventType
from sound_effect_trigger.core.trigger_engine import TriggerEngine


@pytest.fixture
def mock_midi():
    midi = MagicMock()
    midi.is_connected = True
    return midi


@pytest.fixture
def mock_audio():
    audio = MagicMock()
    audio.is_initialized = True
    audio.load_sound.return_value = True
    audio.is_playing.return_value = False
    return audio


@pytest.fixture
def trigger(mock_midi, mock_audio):
    return TriggerEngine(mock_midi, mock_audio)


class TestTriggerEngine:
    def test_initial_state(self, trigger):
        assert trigger.is_active is False
        assert trigger.project is None

    def test_load_project(self, trigger, mock_audio):
        project = ProjectConfig(name="Test")
        project.add_mapping(
            MIDIMapping(
                midi_type="note",
                midi_channel=0,
                midi_note_or_cc=36,
                sound_file="/test.wav",
            )
        )
        loaded = trigger.load_project(project)
        assert loaded == 1
        mock_audio.load_sound.assert_called_once()

    def test_load_project_no_sounds(self, trigger):
        project = ProjectConfig(name="Empty")
        loaded = trigger.load_project(project)
        assert loaded == 0

    def test_start_without_project(self, trigger):
        trigger.start()
        assert trigger.is_active is False

    def test_start_with_project(self, trigger, mock_midi):
        trigger.load_project(ProjectConfig(name="Test"))
        trigger.start()
        assert trigger.is_active is True
        mock_midi.register_callback.assert_called()

    def test_stop(self, trigger, mock_midi):
        trigger.load_project(ProjectConfig(name="Test"))
        trigger.start()
        trigger.stop()
        assert trigger.is_active is False
        mock_midi.unregister_callback.assert_called()

    def test_stop_all_sounds(self, trigger, mock_audio):
        trigger.stop_all_sounds()
        mock_audio.stop_all.assert_called_once()

    def test_mapping_key_generation(self):
        mapping = MIDIMapping(midi_type="note", midi_channel=0, midi_note_or_cc=36)
        key = TriggerEngine._mapping_key(mapping)
        assert key == "note_0_36"

    def test_on_midi_event_triggers_sound(self, trigger, mock_audio):
        project = ProjectConfig()
        project.add_mapping(
            MIDIMapping(
                midi_type="note",
                midi_channel=0,
                midi_note_or_cc=36,
                sound_file="/test.wav",
            )
        )
        trigger.load_project(project)
        trigger.start()

        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0,
            note_or_cc=36,
            value=127,
            timestamp=0.0,
        )
        trigger._on_midi_event(event)
        mock_audio.play_sound.assert_called_once()

    def test_on_midi_event_ignores_when_inactive(self, trigger, mock_audio):
        project = ProjectConfig()
        project.add_mapping(
            MIDIMapping(
                midi_type="note",
                midi_channel=0,
                midi_note_or_cc=36,
                sound_file="/test.wav",
            )
        )
        trigger.load_project(project)
        # Don't start - should ignore events

        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0,
            note_or_cc=36,
            value=127,
            timestamp=0.0,
        )
        trigger._on_midi_event(event)
        mock_audio.play_sound.assert_not_called()

    def test_trigger_callback(self, trigger, mock_audio):
        callback = MagicMock()
        trigger.register_trigger_callback(callback)

        project = ProjectConfig()
        project.add_mapping(
            MIDIMapping(
                midi_type="note",
                midi_channel=0,
                midi_note_or_cc=36,
                sound_file="/test.wav",
            )
        )
        trigger.load_project(project)
        trigger.start()

        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0,
            note_or_cc=36,
            value=127,
            timestamp=0.0,
        )
        trigger._on_midi_event(event)
        callback.assert_called_once()
