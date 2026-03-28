"""MIDI Controller integration for Pioneer DDJ-FLX4 and other MIDI devices.

Handles USB MIDI device detection, connection management, and input reading.
Provides real-time MIDI event dispatching via callbacks.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

import rtmidi

logger = logging.getLogger(__name__)


class MIDIEventType(Enum):
    NOTE_ON = "note_on"
    NOTE_OFF = "note_off"
    CONTROL_CHANGE = "cc"
    PITCH_BEND = "pitch_bend"
    UNKNOWN = "unknown"


@dataclass
class MIDIEvent:
    """Represents a parsed MIDI event."""

    event_type: MIDIEventType
    channel: int
    note_or_cc: int
    value: int
    timestamp: float
    raw_data: list[int] = field(default_factory=list)

    @property
    def is_note_on(self) -> bool:
        return self.event_type == MIDIEventType.NOTE_ON and self.value > 0

    @property
    def is_note_off(self) -> bool:
        return self.event_type == MIDIEventType.NOTE_OFF or (
            self.event_type == MIDIEventType.NOTE_ON and self.value == 0
        )


# Known Pioneer DDJ-FLX4 control mappings (common defaults)
DDJ_FLX4_CONTROLS: dict[tuple[int, int], str] = {
    # Performance Pads - Deck 1 (Channel 0)
    (0, 36): "Pad 1 - Deck 1",
    (0, 37): "Pad 2 - Deck 1",
    (0, 38): "Pad 3 - Deck 1",
    (0, 39): "Pad 4 - Deck 1",
    (0, 40): "Pad 5 - Deck 1",
    (0, 41): "Pad 6 - Deck 1",
    (0, 42): "Pad 7 - Deck 1",
    (0, 43): "Pad 8 - Deck 1",
    # Performance Pads - Deck 2 (Channel 1)
    (1, 36): "Pad 1 - Deck 2",
    (1, 37): "Pad 2 - Deck 2",
    (1, 38): "Pad 3 - Deck 2",
    (1, 39): "Pad 4 - Deck 2",
    (1, 40): "Pad 5 - Deck 2",
    (1, 41): "Pad 6 - Deck 2",
    (1, 42): "Pad 7 - Deck 2",
    (1, 43): "Pad 8 - Deck 2",
    # Play/Cue buttons
    (0, 44): "Play - Deck 1",
    (0, 45): "Cue - Deck 1",
    (1, 44): "Play - Deck 2",
    (1, 45): "Cue - Deck 2",
    # Headphone Cue
    (0, 46): "Headphone Cue - Deck 1",
    (1, 46): "Headphone Cue - Deck 2",
}

# Known DDJ-FLX4 CC controls
DDJ_FLX4_CC_CONTROLS: dict[tuple[int, int], str] = {
    # Volume faders
    (0, 19): "Volume Fader - Deck 1",
    (1, 19): "Volume Fader - Deck 2",
    # EQ Knobs - Deck 1
    (0, 7): "EQ High - Deck 1",
    (0, 11): "EQ Mid - Deck 1",
    (0, 15): "EQ Low - Deck 1",
    # EQ Knobs - Deck 2
    (1, 7): "EQ High - Deck 2",
    (1, 11): "EQ Mid - Deck 2",
    (1, 15): "EQ Low - Deck 2",
    # Crossfader
    (0, 31): "Crossfader",
    # Trim knobs
    (0, 3): "Trim - Deck 1",
    (1, 3): "Trim - Deck 2",
    # Filter knobs
    (0, 23): "Filter - Deck 1",
    (1, 23): "Filter - Deck 2",
}

MIDICallback = Callable[[MIDIEvent], None]


def parse_midi_message(message: list[int], timestamp: float) -> MIDIEvent:
    """Parse raw MIDI bytes into a MIDIEvent."""
    if not message:
        return MIDIEvent(
            event_type=MIDIEventType.UNKNOWN,
            channel=0,
            note_or_cc=0,
            value=0,
            timestamp=timestamp,
            raw_data=message,
        )

    status = message[0]
    channel = status & 0x0F
    msg_type = status & 0xF0

    if msg_type == 0x90 and len(message) >= 3:
        event_type = MIDIEventType.NOTE_ON
        return MIDIEvent(
            event_type=event_type,
            channel=channel,
            note_or_cc=message[1],
            value=message[2],
            timestamp=timestamp,
            raw_data=message,
        )
    elif msg_type == 0x80 and len(message) >= 3:
        return MIDIEvent(
            event_type=MIDIEventType.NOTE_OFF,
            channel=channel,
            note_or_cc=message[1],
            value=message[2],
            timestamp=timestamp,
            raw_data=message,
        )
    elif msg_type == 0xB0 and len(message) >= 3:
        return MIDIEvent(
            event_type=MIDIEventType.CONTROL_CHANGE,
            channel=channel,
            note_or_cc=message[1],
            value=message[2],
            timestamp=timestamp,
            raw_data=message,
        )
    elif msg_type == 0xE0 and len(message) >= 3:
        value = (message[2] << 7) | message[1]
        return MIDIEvent(
            event_type=MIDIEventType.PITCH_BEND,
            channel=channel,
            note_or_cc=0,
            value=value,
            timestamp=timestamp,
            raw_data=message,
        )

    return MIDIEvent(
        event_type=MIDIEventType.UNKNOWN,
        channel=channel,
        note_or_cc=message[1] if len(message) > 1 else 0,
        value=message[2] if len(message) > 2 else 0,
        timestamp=timestamp,
        raw_data=message,
    )


def get_control_name(event: MIDIEvent) -> str:
    """Get a human-readable name for a MIDI event based on known DDJ-FLX4 mappings."""
    key = (event.channel, event.note_or_cc)
    if event.event_type in (MIDIEventType.NOTE_ON, MIDIEventType.NOTE_OFF):
        return DDJ_FLX4_CONTROLS.get(key, f"Note {event.note_or_cc} Ch{event.channel}")
    elif event.event_type == MIDIEventType.CONTROL_CHANGE:
        return DDJ_FLX4_CC_CONTROLS.get(key, f"CC {event.note_or_cc} Ch{event.channel}")
    return f"MIDI {event.event_type.value} Ch{event.channel}"


class MIDIController:
    """Manages connection to a MIDI controller and dispatches events."""

    def __init__(self) -> None:
        self._midi_in: Optional[rtmidi.MidiIn] = None
        self._callbacks: list[MIDICallback] = []
        self._connected = False
        self._device_name = ""
        self._polling_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def device_name(self) -> str:
        return self._device_name

    @staticmethod
    def list_devices() -> list[str]:
        """List all available MIDI input devices."""
        try:
            midi_in = rtmidi.MidiIn()
            ports = midi_in.get_ports()
            del midi_in
            return ports
        except Exception as e:
            logger.error("Failed to list MIDI devices: %s", e)
            return []

    def register_callback(self, callback: MIDICallback) -> None:
        """Register a callback to receive MIDI events."""
        with self._lock:
            self._callbacks.append(callback)

    def unregister_callback(self, callback: MIDICallback) -> None:
        """Remove a previously registered callback."""
        with self._lock:
            self._callbacks = [cb for cb in self._callbacks if cb is not callback]

    def connect(self, port_index: int = 0) -> bool:
        """Connect to a MIDI input device by port index."""
        self.disconnect()
        try:
            self._midi_in = rtmidi.MidiIn()
            ports = self._midi_in.get_ports()
            if port_index >= len(ports):
                logger.error("Port index %d out of range (available: %d)", port_index, len(ports))
                return False

            self._midi_in.open_port(port_index)
            self._device_name = ports[port_index]
            self._connected = True
            self._stop_event.clear()

            self._polling_thread = threading.Thread(
                target=self._poll_midi, daemon=True, name="midi-poll"
            )
            self._polling_thread.start()

            logger.info("Connected to MIDI device: %s", self._device_name)
            return True
        except Exception as e:
            logger.error("Failed to connect to MIDI device: %s", e)
            self._connected = False
            return False

    def connect_by_name(self, name_fragment: str) -> bool:
        """Connect to a MIDI device whose name contains the given fragment."""
        devices = self.list_devices()
        for i, device in enumerate(devices):
            if name_fragment.lower() in device.lower():
                return self.connect(i)
        logger.warning("No MIDI device found matching '%s'", name_fragment)
        return False

    def disconnect(self) -> None:
        """Disconnect from the current MIDI device."""
        self._stop_event.set()
        if self._polling_thread and self._polling_thread.is_alive():
            self._polling_thread.join(timeout=2.0)
        if self._midi_in:
            self._midi_in.close_port()
            del self._midi_in
            self._midi_in = None
        self._connected = False
        self._device_name = ""
        logger.info("MIDI device disconnected")

    def _poll_midi(self) -> None:
        """Poll for MIDI messages in a background thread."""
        while not self._stop_event.is_set():
            if self._midi_in:
                msg = self._midi_in.get_message()
                if msg:
                    message, delta_time = msg
                    event = parse_midi_message(message, time.time())
                    self._dispatch_event(event)
            time.sleep(0.001)  # 1ms polling interval for low latency

    def _dispatch_event(self, event: MIDIEvent) -> None:
        """Send a MIDI event to all registered callbacks."""
        with self._lock:
            callbacks = list(self._callbacks)
        for callback in callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error("Error in MIDI callback: %s", e)

    def __del__(self) -> None:
        self.disconnect()
