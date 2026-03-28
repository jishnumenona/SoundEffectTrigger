"""Trigger Engine - Connects MIDI inputs to sound playback.

The central orchestrator that maps MIDI events from the controller
to sound effect playback via the audio engine.
"""

from __future__ import annotations

import logging
from typing import Callable, Optional

from sound_effect_trigger.core.audio_engine import AudioEngine
from sound_effect_trigger.core.config import MIDIMapping, ProjectConfig
from sound_effect_trigger.core.midi_controller import (
    MIDIController,
    MIDIEvent,
    MIDIEventType,
)

logger = logging.getLogger(__name__)

TriggerCallback = Callable[[MIDIMapping, MIDIEvent], None]


class TriggerEngine:
    """Orchestrates MIDI input to sound playback mapping.

    Loads a project configuration, sets up MIDI-to-sound mappings,
    and handles real-time triggering during a performance.
    """

    def __init__(
        self,
        midi_controller: MIDIController,
        audio_engine: AudioEngine,
    ) -> None:
        self._midi = midi_controller
        self._audio = audio_engine
        self._project: Optional[ProjectConfig] = None
        self._active = False
        self._trigger_callbacks: list[TriggerCallback] = []

    @property
    def is_active(self) -> bool:
        return self._active

    @property
    def project(self) -> Optional[ProjectConfig]:
        return self._project

    def register_trigger_callback(self, callback: TriggerCallback) -> None:
        """Register a callback invoked when a sound is triggered."""
        self._trigger_callbacks.append(callback)

    def load_project(self, project: ProjectConfig) -> int:
        """Load a project configuration and prepare all sound mappings.

        Returns the number of sounds successfully loaded.
        """
        self._project = project
        self._audio.master_volume = project.master_volume
        loaded = 0

        for i, mapping in enumerate(project.mappings):
            if mapping.sound_file:
                key = self._mapping_key(mapping)
                if self._audio.load_sound(key, mapping.sound_file, mapping.volume):
                    loaded += 1
                else:
                    logger.warning(
                        "Failed to load sound for mapping %d: %s",
                        i,
                        mapping.sound_file,
                    )

        logger.info("Loaded %d/%d sounds from project '%s'", loaded, len(project.mappings), project.name)
        return loaded

    def start(self) -> None:
        """Start listening for MIDI events and triggering sounds."""
        if not self._project:
            logger.error("No project loaded - cannot start trigger engine")
            return
        self._midi.register_callback(self._on_midi_event)
        self._active = True
        logger.info("Trigger engine started")

    def stop(self) -> None:
        """Stop listening for MIDI events."""
        self._midi.unregister_callback(self._on_midi_event)
        self._active = False
        logger.info("Trigger engine stopped")

    def stop_all_sounds(self) -> None:
        """Emergency stop - silence all playing sounds."""
        self._audio.stop_all()

    def _on_midi_event(self, event: MIDIEvent) -> None:
        """Handle incoming MIDI events and trigger appropriate sounds."""
        if not self._active or not self._project:
            return

        # Determine MIDI type for mapping lookup
        if event.event_type == MIDIEventType.NOTE_ON and event.value > 0:
            midi_type = "note"
        elif event.event_type == MIDIEventType.CONTROL_CHANGE:
            midi_type = "cc"
        else:
            return  # Ignore note-off and other events

        mapping = self._project.get_mapping_for_midi(
            midi_type, event.channel, event.note_or_cc
        )
        if not mapping:
            return

        key = self._mapping_key(mapping)

        # For CC, only trigger on high values (like a button press)
        if midi_type == "cc" and event.value < 64:
            self._audio.stop_sound(key)
            return

        # Toggle behavior: if already playing, stop it
        if self._audio.is_playing(key) and not mapping.loop:
            self._audio.stop_sound(key)
        else:
            self._audio.play_sound(key, loop=mapping.loop)

        # Notify UI callbacks
        for callback in self._trigger_callbacks:
            try:
                callback(mapping, event)
            except Exception as e:
                logger.error("Error in trigger callback: %s", e)

    @staticmethod
    def _mapping_key(mapping: MIDIMapping) -> str:
        """Generate a unique key for a mapping."""
        return f"{mapping.midi_type}_{mapping.midi_channel}_{mapping.midi_note_or_cc}"
