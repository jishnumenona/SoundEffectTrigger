# Architecture Documentation

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    GUI Layer (customtkinter)              │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐ │
│  │ Performance   │ │   Mapping    │ │   Calibration    │ │
│  │    Panel      │ │    Panel     │ │     Panel        │ │
│  └──────┬───────┘ └──────┬───────┘ └────────┬─────────┘ │
│         │                │                   │           │
│  ┌──────┴────────────────┴───────────────────┴─────────┐ │
│  │              Main App Window (app.py)                │ │
│  └──────────────────────┬──────────────────────────────┘ │
└─────────────────────────┼────────────────────────────────┘
                          │
┌─────────────────────────┼────────────────────────────────┐
│              Core Layer  │                                │
│  ┌───────────────────────┴───────────────────────────┐   │
│  │            Trigger Engine (trigger_engine.py)       │   │
│  │         Maps MIDI events → Sound playback           │   │
│  └────────────┬──────────────────────┬───────────────┘   │
│               │                      │                    │
│  ┌────────────┴────────┐  ┌─────────┴──────────────┐    │
│  │  MIDI Controller     │  │   Audio Engine          │    │
│  │  (midi_controller.py)│  │   (audio_engine.py)     │    │
│  │                      │  │                         │    │
│  │  - Device detection  │  │  - Sound loading        │    │
│  │  - USB connection    │  │  - Multi-channel play    │    │
│  │  - Event parsing     │  │  - Volume control       │    │
│  │  - DDJ-FLX4 maps     │  │  - Loop support         │    │
│  └──────────┬───────────┘  └──────────┬──────────────┘    │
│             │                         │                    │
│  ┌──────────┴───────────┐  ┌─────────┴──────────────┐    │
│  │   python-rtmidi      │  │     pygame.mixer        │    │
│  │   (MIDI I/O)         │  │     (Audio I/O)         │    │
│  └──────────────────────┘  └────────────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

## Module Descriptions

### Core Layer

#### `config.py`
- **MIDIMapping**: Pydantic model for a single MIDI-to-sound binding
- **ProjectConfig**: Collection of mappings for a show/performance
- **AppConfig**: Global application settings (window size, audio params)
- Project save/load functions (JSON serialization)

#### `midi_controller.py`
- **MIDIController**: Manages USB MIDI device connection lifecycle
- **parse_midi_message()**: Converts raw MIDI bytes to structured events
- **DDJ_FLX4_CONTROLS**: Pre-mapped control names for Pioneer DDJ-FLX4
- Thread-safe event dispatching via callback registration

#### `audio_engine.py`
- **AudioEngine**: Manages pygame mixer initialization and sound slots
- **SoundSlot**: Individual sound with load/play/stop/volume control
- Supports 32 concurrent channels with automatic allocation
- Thread-safe operations for real-time performance

#### `trigger_engine.py`
- **TriggerEngine**: Central orchestrator connecting MIDI → Audio
- Loads project configurations and prepares sound mappings
- Handles note-on triggers and CC threshold-based triggers
- Provides callback hooks for UI visual feedback

### GUI Layer

#### `app.py`
- Main window with toolbar, tabview, and status bar
- Project management (New, Open, Save, Load Last)
- Transport controls (Go Live, Stop All, Master Volume)
- Coordinates all panels and core components

#### `performance_panel.py`
- Grid of visual pads that flash on trigger
- Real-time status display (LIVE/STANDBY)
- Panic stop button

#### `mapping_panel.py`
- Scrollable list of mapping rows
- MIDI Learn integration
- Sound file browser
- Volume slider and loop toggle per mapping

#### `calibration_panel.py`
- MIDI device scanning and connection
- Real-time MIDI signal monitor
- Last event detail display
- Connection status indicators

## Data Flow

1. **MIDI Input**: Pioneer DDJ-FLX4 → USB → python-rtmidi → MIDIController
2. **Event Parsing**: Raw bytes → MIDIEvent (type, channel, note, value)
3. **Trigger Matching**: TriggerEngine looks up MIDIMapping in ProjectConfig
4. **Sound Playback**: AudioEngine plays matched SoundSlot via pygame.mixer
5. **Visual Feedback**: TriggerEngine callbacks → PerformancePanel pad flash

## Threading Model

- **Main Thread**: GUI event loop (tkinter mainloop)
- **MIDI Poll Thread**: 1ms polling loop reading MIDI input (daemon thread)
- **Audio Thread**: pygame.mixer handles audio playback internally
- Thread safety via `threading.Lock` on shared state (callbacks, sound slots)
