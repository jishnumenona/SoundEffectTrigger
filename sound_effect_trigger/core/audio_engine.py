"""Audio engine for sound effect playback.

Handles loading, playing, stopping, and managing sound effects
with support for concurrent playback, volume control, and looping.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Optional

import pygame

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {".wav", ".mp3", ".ogg", ".flac", ".aiff", ".aif"}


class SoundSlot:
    """Represents a loaded sound ready for playback."""

    def __init__(self, filepath: str, channel_id: int) -> None:
        self.filepath = filepath
        self.channel_id = channel_id
        self._sound: Optional[pygame.mixer.Sound] = None
        self._channel: Optional[pygame.mixer.Channel] = None
        self._volume = 1.0
        self._loop = False

    @property
    def is_loaded(self) -> bool:
        return self._sound is not None

    @property
    def is_playing(self) -> bool:
        return self._channel is not None and self._channel.get_busy()

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        self._volume = max(0.0, min(1.0, value))
        if self._sound:
            self._sound.set_volume(self._volume)

    def load(self) -> bool:
        """Load the sound file into memory."""
        path = Path(self.filepath)
        if not path.exists():
            logger.error("Sound file not found: %s", self.filepath)
            return False
        if path.suffix.lower() not in SUPPORTED_FORMATS:
            logger.error("Unsupported audio format: %s", path.suffix)
            return False
        try:
            self._sound = pygame.mixer.Sound(self.filepath)
            self._sound.set_volume(self._volume)
            logger.info("Loaded sound: %s", path.name)
            return True
        except Exception as e:
            logger.error("Failed to load sound %s: %s", self.filepath, e)
            return False

    def play(self, loop: bool = False, master_volume: float = 1.0) -> None:
        """Play the sound effect."""
        if not self._sound:
            logger.warning("Cannot play - sound not loaded: %s", self.filepath)
            return
        try:
            self._loop = loop
            loops = -1 if loop else 0
            self._sound.set_volume(self._volume * master_volume)
            self._channel = pygame.mixer.Channel(self.channel_id)
            self._channel.play(self._sound, loops=loops)
            logger.debug("Playing: %s (loop=%s)", Path(self.filepath).name, loop)
        except Exception as e:
            logger.error("Failed to play sound: %s", e)

    def stop(self) -> None:
        """Stop playback."""
        if self._channel and self._channel.get_busy():
            self._channel.stop()
            logger.debug("Stopped: %s", Path(self.filepath).name)

    def unload(self) -> None:
        """Unload the sound from memory."""
        self.stop()
        self._sound = None


class AudioEngine:
    """Manages audio playback for all sound effect slots.

    Provides concurrent playback of multiple sound effects with
    individual and master volume control.
    """

    MAX_CHANNELS = 32

    def __init__(self, sample_rate: int = 44100, buffer_size: int = 2048) -> None:
        self._sample_rate = sample_rate
        self._buffer_size = buffer_size
        self._initialized = False
        self._slots: dict[str, SoundSlot] = {}
        self._master_volume = 0.8
        self._lock = threading.Lock()
        self._next_channel = 0

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    @property
    def master_volume(self) -> float:
        return self._master_volume

    @master_volume.setter
    def master_volume(self, value: float) -> None:
        self._master_volume = max(0.0, min(1.0, value))

    def initialize(self) -> bool:
        """Initialize the audio subsystem."""
        try:
            pygame.mixer.pre_init(
                frequency=self._sample_rate,
                size=-16,
                channels=2,
                buffer=self._buffer_size,
            )
            pygame.mixer.init()
            pygame.mixer.set_num_channels(self.MAX_CHANNELS)
            self._initialized = True
            logger.info(
                "Audio engine initialized (rate=%d, buffer=%d)",
                self._sample_rate,
                self._buffer_size,
            )
            return True
        except Exception as e:
            logger.error("Failed to initialize audio engine: %s", e)
            return False

    def shutdown(self) -> None:
        """Shut down the audio engine and release all resources."""
        self.stop_all()
        with self._lock:
            for slot in self._slots.values():
                slot.unload()
            self._slots.clear()
        if self._initialized:
            pygame.mixer.quit()
            self._initialized = False
        logger.info("Audio engine shut down")

    def _allocate_channel(self) -> int:
        """Get the next available channel ID."""
        channel_id = self._next_channel % self.MAX_CHANNELS
        self._next_channel += 1
        return channel_id

    def load_sound(self, key: str, filepath: str, volume: float = 1.0) -> bool:
        """Load a sound file and assign it to a key for triggering."""
        if not self._initialized:
            logger.error("Audio engine not initialized")
            return False

        with self._lock:
            # Unload existing sound at this key
            if key in self._slots:
                self._slots[key].unload()

            channel_id = self._allocate_channel()
            slot = SoundSlot(filepath, channel_id)
            slot.volume = volume
            if slot.load():
                self._slots[key] = slot
                return True
            return False

    def play_sound(self, key: str, loop: bool = False) -> None:
        """Play a loaded sound by its key."""
        with self._lock:
            slot = self._slots.get(key)
        if slot:
            slot.play(loop=loop, master_volume=self._master_volume)
        else:
            logger.warning("No sound loaded for key: %s", key)

    def stop_sound(self, key: str) -> None:
        """Stop a specific sound."""
        with self._lock:
            slot = self._slots.get(key)
        if slot:
            slot.stop()

    def stop_all(self) -> None:
        """Stop all currently playing sounds."""
        with self._lock:
            for slot in self._slots.values():
                slot.stop()
        logger.info("All sounds stopped")

    def is_playing(self, key: str) -> bool:
        """Check if a sound is currently playing."""
        with self._lock:
            slot = self._slots.get(key)
        return slot.is_playing if slot else False

    def set_volume(self, key: str, volume: float) -> None:
        """Set the volume for a specific sound slot."""
        with self._lock:
            slot = self._slots.get(key)
        if slot:
            slot.volume = volume

    def unload_sound(self, key: str) -> None:
        """Unload a sound and free its resources."""
        with self._lock:
            slot = self._slots.pop(key, None)
        if slot:
            slot.unload()

    def get_loaded_sounds(self) -> list[str]:
        """Return list of all loaded sound keys."""
        with self._lock:
            return list(self._slots.keys())
