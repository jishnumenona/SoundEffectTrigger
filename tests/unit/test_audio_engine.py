"""Unit tests for audio engine module."""

import pytest
from unittest.mock import patch, MagicMock

from sound_effect_trigger.core.audio_engine import AudioEngine, SoundSlot, SUPPORTED_FORMATS


class TestSupportedFormats:
    def test_wav_supported(self):
        assert ".wav" in SUPPORTED_FORMATS

    def test_mp3_supported(self):
        assert ".mp3" in SUPPORTED_FORMATS

    def test_ogg_supported(self):
        assert ".ogg" in SUPPORTED_FORMATS

    def test_flac_supported(self):
        assert ".flac" in SUPPORTED_FORMATS


class TestSoundSlot:
    def test_initial_state(self):
        slot = SoundSlot("/test/sound.wav", 0)
        assert slot.filepath == "/test/sound.wav"
        assert slot.channel_id == 0
        assert slot.is_loaded is False
        assert slot.is_playing is False

    def test_volume_clamping(self):
        slot = SoundSlot("/test/sound.wav", 0)
        slot.volume = 1.5
        assert slot.volume == 1.0
        slot.volume = -0.5
        assert slot.volume == 0.0
        slot.volume = 0.5
        assert slot.volume == 0.5

    def test_load_nonexistent_file(self):
        slot = SoundSlot("/nonexistent/sound.wav", 0)
        assert slot.load() is False

    def test_load_unsupported_format(self):
        slot = SoundSlot("/test/sound.xyz", 0)
        assert slot.load() is False


class TestAudioEngine:
    def test_initial_state(self):
        engine = AudioEngine()
        assert engine.is_initialized is False
        assert engine.master_volume == 0.8

    def test_master_volume_clamping(self):
        engine = AudioEngine()
        engine.master_volume = 1.5
        assert engine.master_volume == 1.0
        engine.master_volume = -0.5
        assert engine.master_volume == 0.0

    def test_load_without_init(self):
        engine = AudioEngine()
        assert engine.load_sound("key", "/test.wav") is False

    def test_get_loaded_sounds_empty(self):
        engine = AudioEngine()
        assert engine.get_loaded_sounds() == []

    def test_play_nonexistent_key(self):
        engine = AudioEngine()
        # Should not raise
        engine.play_sound("nonexistent")

    def test_stop_nonexistent_key(self):
        engine = AudioEngine()
        # Should not raise
        engine.stop_sound("nonexistent")

    def test_is_playing_nonexistent_key(self):
        engine = AudioEngine()
        assert engine.is_playing("nonexistent") is False

    def test_channel_allocation(self):
        engine = AudioEngine()
        ch1 = engine._allocate_channel()
        ch2 = engine._allocate_channel()
        assert ch1 == 0
        assert ch2 == 1

    def test_channel_wraps_around(self):
        engine = AudioEngine()
        for _ in range(AudioEngine.MAX_CHANNELS):
            engine._allocate_channel()
        ch = engine._allocate_channel()
        assert ch == 0  # Wrapped around
