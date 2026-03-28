"""Unit tests for MIDI controller module."""

import pytest

from sound_effect_trigger.core.midi_controller import (
    DDJ_FLX4_CONTROLS,
    DDJ_FLX4_CC_CONTROLS,
    MIDIEvent,
    MIDIEventType,
    get_control_name,
    parse_midi_message,
)


class TestParseMIDIMessage:
    def test_note_on(self):
        # Note On, Channel 0, Note 36, Velocity 127
        event = parse_midi_message([0x90, 36, 127], 0.0)
        assert event.event_type == MIDIEventType.NOTE_ON
        assert event.channel == 0
        assert event.note_or_cc == 36
        assert event.value == 127

    def test_note_off(self):
        # Note Off, Channel 0, Note 36
        event = parse_midi_message([0x80, 36, 0], 0.0)
        assert event.event_type == MIDIEventType.NOTE_OFF
        assert event.channel == 0
        assert event.note_or_cc == 36

    def test_note_on_channel_1(self):
        # Note On, Channel 1, Note 40
        event = parse_midi_message([0x91, 40, 100], 0.0)
        assert event.event_type == MIDIEventType.NOTE_ON
        assert event.channel == 1
        assert event.note_or_cc == 40

    def test_control_change(self):
        # CC, Channel 0, CC 19, Value 64
        event = parse_midi_message([0xB0, 19, 64], 0.0)
        assert event.event_type == MIDIEventType.CONTROL_CHANGE
        assert event.channel == 0
        assert event.note_or_cc == 19
        assert event.value == 64

    def test_pitch_bend(self):
        event = parse_midi_message([0xE0, 0, 64], 0.0)
        assert event.event_type == MIDIEventType.PITCH_BEND
        assert event.channel == 0

    def test_empty_message(self):
        event = parse_midi_message([], 0.0)
        assert event.event_type == MIDIEventType.UNKNOWN

    def test_raw_data_preserved(self):
        raw = [0x90, 36, 127]
        event = parse_midi_message(raw, 1.5)
        assert event.raw_data == raw
        assert event.timestamp == 1.5


class TestMIDIEvent:
    def test_is_note_on(self):
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=36, value=100, timestamp=0.0,
        )
        assert event.is_note_on is True
        assert event.is_note_off is False

    def test_note_on_zero_velocity_is_note_off(self):
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=36, value=0, timestamp=0.0,
        )
        assert event.is_note_on is False
        assert event.is_note_off is True

    def test_is_note_off(self):
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_OFF,
            channel=0, note_or_cc=36, value=0, timestamp=0.0,
        )
        assert event.is_note_off is True


class TestGetControlName:
    def test_known_pad(self):
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=0, note_or_cc=36, value=127, timestamp=0.0,
        )
        name = get_control_name(event)
        assert name == "Pad 1 - Deck 1"

    def test_known_cc(self):
        event = MIDIEvent(
            event_type=MIDIEventType.CONTROL_CHANGE,
            channel=0, note_or_cc=19, value=64, timestamp=0.0,
        )
        name = get_control_name(event)
        assert name == "Volume Fader - Deck 1"

    def test_unknown_note(self):
        event = MIDIEvent(
            event_type=MIDIEventType.NOTE_ON,
            channel=5, note_or_cc=99, value=127, timestamp=0.0,
        )
        name = get_control_name(event)
        assert "99" in name
        assert "5" in name

    def test_ddj_flx4_controls_populated(self):
        assert len(DDJ_FLX4_CONTROLS) > 0
        assert len(DDJ_FLX4_CC_CONTROLS) > 0
