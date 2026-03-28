"""Integration tests for the MIDI-to-audio trigger pipeline."""

from unittest.mock import MagicMock

import pytest

from sound_effect_trigger.core.config import MIDIMapping, ProjectConfig
from sound_effect_trigger.core.midi_controller import MIDIEvent, MIDIEventType
from sound_effect_trigger.core.trigger_engine import TriggerEngine


class TestMIDIAudioPipeline:
    """Test the full pipeline from MIDI event to sound trigger."""

    @pytest.fixture
    def pipeline(self):
        midi = MagicMock()
        midi.is_connected = True
        audio = MagicMock()
        audio.is_initialized = True
        audio.load_sound.return_value = True
        audio.is_playing.return_value = False
        return TriggerEngine(midi, audio), midi, audio

    def test_full_trigger_pipeline(self, pipeline):
        trigger, midi, audio = pipeline

        # Set up project with multiple mappings
        project = ProjectConfig(name="Integration Test Show")
        project.add_mapping(MIDIMapping(
            label="Thunder",
            midi_type="note", midi_channel=0, midi_note_or_cc=36,
            sound_file="/sounds/thunder.wav", volume=0.9,
        ))
        project.add_mapping(MIDIMapping(
            label="Rain",
            midi_type="note", midi_channel=0, midi_note_or_cc=37,
            sound_file="/sounds/rain.wav", volume=0.7, loop=True,
        ))

        loaded = trigger.load_project(project)
        assert loaded == 2
        trigger.start()
        assert trigger.is_active

        # Simulate pressing Pad 1
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=36, value=127, timestamp=0.0,
        )
        trigger._on_midi_event(event)
        audio.play_sound.assert_called_with("note_0_36", loop=False)

        # Simulate pressing Pad 2 (looping)
        audio.play_sound.reset_mock()
        event2 = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=37, value=100, timestamp=0.1,
        )
        trigger._on_midi_event(event2)
        audio.play_sound.assert_called_with("note_0_37", loop=True)

    def test_cc_trigger(self, pipeline):
        trigger, midi, audio = pipeline

        project = ProjectConfig()
        project.add_mapping(MIDIMapping(
            label="Volume Effect",
            midi_type="cc", midi_channel=0, midi_note_or_cc=19,
            sound_file="/sounds/effect.wav",
        ))

        trigger.load_project(project)
        trigger.start()

        # CC value >= 64 triggers
        event = MIDIEvent(
            event_type=MIDIEventType.CONTROL_CHANGE,
            channel=0, note_or_cc=19, value=127, timestamp=0.0,
        )
        trigger._on_midi_event(event)
        audio.play_sound.assert_called_once()

    def test_cc_low_value_stops(self, pipeline):
        trigger, midi, audio = pipeline

        project = ProjectConfig()
        project.add_mapping(MIDIMapping(
            midi_type="cc", midi_channel=0, midi_note_or_cc=19,
            sound_file="/sounds/effect.wav",
        ))

        trigger.load_project(project)
        trigger.start()

        # CC value < 64 stops
        event = MIDIEvent(
            event_type=MIDIEventType.CONTROL_CHANGE,
            channel=0, note_or_cc=19, value=10, timestamp=0.0,
        )
        trigger._on_midi_event(event)
        audio.stop_sound.assert_called_once()

    def test_unmapped_event_ignored(self, pipeline):
        trigger, midi, audio = pipeline

        project = ProjectConfig()
        project.add_mapping(MIDIMapping(
            midi_type="note", midi_channel=0, midi_note_or_cc=36,
            sound_file="/sounds/thunder.wav",
        ))

        trigger.load_project(project)
        trigger.start()

        # Event for unmapped note
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=99, value=127, timestamp=0.0,
        )
        trigger._on_midi_event(event)
        audio.play_sound.assert_not_called()

    def test_panic_stop(self, pipeline):
        trigger, midi, audio = pipeline
        trigger.load_project(ProjectConfig())
        trigger.start()
        trigger.stop_all_sounds()
        audio.stop_all.assert_called_once()

    def test_master_volume_applied(self, pipeline):
        trigger, midi, audio = pipeline

        project = ProjectConfig(master_volume=0.5)
        trigger.load_project(project)
        assert audio.master_volume == 0.5
