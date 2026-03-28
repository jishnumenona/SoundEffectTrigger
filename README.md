# Sound Effect Trigger

A professional sound effect trigger tool for live theatrical performances using the **Pioneer DDJ-FLX4** DJ controller.

## Overview

Sound Effect Trigger is a Python-based desktop application that maps MIDI inputs from a DJ controller to sound effects, enabling seamless audio triggering during live theatrical performances. The application features an aesthetic dark-themed UI with real-time visual feedback, MIDI learn functionality, and comprehensive hardware diagnostics.

## Features

- **Live Performance Mode** - Visual pad grid with real-time trigger feedback
- **MIDI Learn** - One-click MIDI mapping by pressing any button on your controller
- **Pioneer DDJ-FLX4 Support** - Pre-configured control names for all pads, faders, and knobs
- **Multi-format Audio** - Supports WAV, MP3, OGG, FLAC, and AIFF
- **Concurrent Playback** - Up to 32 simultaneous sound effects
- **Project Management** - Save/load show configurations as JSON files
- **Calibration Tools** - MIDI device detection, signal monitoring, and troubleshooting
- **Master Volume** - Global volume control with per-sound volume settings
- **Loop Support** - Toggle looping for ambient/continuous effects
- **Emergency Stop** - Panic button to silence all sounds instantly

## Requirements

- **Python** 3.10 - 3.12
- **macOS** (primary target) or Linux
- **Pioneer DDJ-FLX4** DJ controller (or any USB MIDI controller)
- **Poetry** for dependency management

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/jishnumenona/SoundEffectTrigger.git
cd SoundEffectTrigger
```

### 2. Install Poetry (if not already installed)

```bash
pip install poetry
```

### 3. Install dependencies

```bash
poetry install
```

### 4. Run the application

```bash
poetry run sound-trigger
```

Or run directly:

```bash
poetry run python -m sound_effect_trigger.main
```

## Quick Start Guide

### 1. Connect Your Controller

1. Plug in your Pioneer DDJ-FLX4 via USB
2. Open the app and go to the **Calibration** tab
3. Click **Scan for Devices** to detect your controller
4. Click **Connect** to establish the connection

### 2. Set Up Sound Mappings

1. Go to the **Mapping** tab
2. Click **+ Add Mapping** to create a new mapping
3. Click **Learn** and press a pad/button on your controller
4. Click **Browse** to select a sound file
5. Adjust volume and loop settings as needed
6. Add labels for easy identification during performance

### 3. Go Live

1. Save your project (toolbar > **Save**)
2. Click **GO LIVE** in the toolbar
3. The app switches to the **Performance** view
4. Press mapped buttons on your controller to trigger sounds
5. Use **STOP ALL** for emergency silence

## Project Structure

```
SoundEffectTrigger/
├── sound_effect_trigger/
│   ├── core/
│   │   ├── audio_engine.py     # Audio playback engine (pygame)
│   │   ├── config.py           # Configuration & project management
│   │   ├── midi_controller.py  # MIDI device handling (python-rtmidi)
│   │   └── trigger_engine.py   # MIDI-to-sound orchestration
│   ├── gui/
│   │   ├── app.py              # Main application window
│   │   ├── calibration_panel.py # Hardware diagnostics
│   │   ├── mapping_panel.py    # MIDI mapping editor
│   │   ├── performance_panel.py # Live performance view
│   │   └── theme.py            # UI theme & colors
│   ├── utils/
│   │   └── logger.py           # Logging configuration
│   └── main.py                 # Application entry point
├── tests/
│   ├── unit/                   # Unit tests
│   └── integration/            # Integration tests
├── DOCs/                       # Documentation
├── assets/sounds/              # Sample sound files
├── pyproject.toml              # Poetry project config
└── README.md
```

## Configuration

Projects are saved as JSON files in `~/.sound_effect_trigger/projects/`. Each project contains:

- Project name and description
- MIDI-to-sound mappings (MIDI type, channel, note/CC, sound file, volume, loop)
- Master volume setting
- MIDI device preference

## Troubleshooting

### Controller not detected

1. Ensure the DDJ-FLX4 is powered on and connected via USB
2. Go to **Calibration > Scan for Devices**
3. Check macOS **System Preferences > Security & Privacy** for USB permissions
4. Try unplugging and reconnecting the controller

### No sound output

1. Check macOS audio output settings
2. Verify sound files exist at the configured paths
3. Check master volume and per-sound volume sliders
4. Ensure the app is in **LIVE** mode (not Standby)

### MIDI events not triggering sounds

1. Use **Calibration > MIDI Monitor** to verify signals are received
2. Check that mappings have sound files assigned
3. Re-learn MIDI assignments if channel/note numbers don't match

## Running Tests

```bash
poetry run pytest
```

With coverage report:

```bash
poetry run pytest --cov=sound_effect_trigger --cov-report=html
```

## License

MIT License
