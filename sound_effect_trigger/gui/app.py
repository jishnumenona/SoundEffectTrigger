"""Main Application Window - The primary GUI for Sound Effect Trigger.

Provides a tabbed interface with Performance, Mapping, and Calibration views,
along with project management and transport controls.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Optional

import customtkinter as ctk

from sound_effect_trigger.core.audio_engine import AudioEngine
from sound_effect_trigger.core.config import (
    AppConfig,
    ProjectConfig,
    load_app_config,
    load_project,
    save_app_config,
    save_project,
    DEFAULT_PROJECTS_DIR,
    ensure_config_dirs,
)
from sound_effect_trigger.core.midi_controller import MIDIController
from sound_effect_trigger.core.trigger_engine import TriggerEngine
from sound_effect_trigger.gui.calibration_panel import CalibrationPanel
from sound_effect_trigger.gui.mapping_panel import MappingPanel
from sound_effect_trigger.gui.performance_panel import PerformancePanel
from sound_effect_trigger.gui.theme import COLORS, FONTS, PADDING

logger = logging.getLogger(__name__)


class App(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()

        # Core components
        self._app_config = load_app_config()
        self._midi = MIDIController()
        self._audio = AudioEngine(
            sample_rate=self._app_config.sample_rate,
            buffer_size=self._app_config.audio_buffer_size,
        )
        self._trigger = TriggerEngine(self._midi, self._audio)
        self._project = ProjectConfig()
        self._project_path: Optional[Path] = None

        # Initialize audio
        if not self._audio.initialize():
            messagebox.showerror("Error", "Failed to initialize audio engine.")

        # Window setup
        self.title("Sound Effect Trigger - Live Performance Tool")
        self.geometry(f"{self._app_config.window_width}x{self._app_config.window_height}")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS["bg_primary"])

        # Set appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self._build_ui()
        self._load_last_project()

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        """Build the main application layout."""
        # Top toolbar
        self._build_toolbar()

        # Main content - Tabbed interface
        self._tabview = ctk.CTkTabview(
            self,
            fg_color=COLORS["bg_primary"],
            segmented_button_fg_color=COLORS["bg_secondary"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["bg_secondary"],
            segmented_button_unselected_hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
        )
        self._tabview.pack(fill="both", expand=True, padx=PADDING["medium"], pady=(0, PADDING["medium"]))

        # Performance tab
        perf_tab = self._tabview.add("Performance")
        self._perf_panel = PerformancePanel(perf_tab)
        self._perf_panel.pack(fill="both", expand=True)
        self._perf_panel.set_panic_callback(self._panic_stop)

        # Mapping tab
        map_tab = self._tabview.add("Mapping")
        self._map_panel = MappingPanel(
            map_tab,
            midi_controller=self._midi,
            on_mappings_changed=self._on_mappings_changed,
        )
        self._map_panel.pack(fill="both", expand=True)

        # Calibration tab
        cal_tab = self._tabview.add("Calibration")
        self._cal_panel = CalibrationPanel(cal_tab, self._midi)
        self._cal_panel.pack(fill="both", expand=True)

        # Register trigger callback for visual feedback
        self._trigger.register_trigger_callback(self._on_sound_triggered)

        # Status bar
        self._build_statusbar()

    def _build_toolbar(self) -> None:
        """Build the top toolbar with project and transport controls."""
        toolbar = ctk.CTkFrame(self, fg_color=COLORS["bg_secondary"], height=50, corner_radius=0)
        toolbar.pack(fill="x", padx=0, pady=0)
        toolbar.pack_propagate(False)

        # App title
        ctk.CTkLabel(
            toolbar,
            text="SFX Trigger",
            font=FONTS.get("heading"),
            text_color=COLORS["accent"],
        ).pack(side="left", padx=PADDING["large"])

        # Project controls
        proj_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        proj_frame.pack(side="left", padx=PADDING["medium"])

        ctk.CTkButton(
            proj_frame,
            text="New",
            width=60,
            height=32,
            fg_color=COLORS["bg_primary"],
            hover_color=COLORS["border"],
            font=FONTS.get("small"),
            command=self._new_project,
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            proj_frame,
            text="Open",
            width=60,
            height=32,
            fg_color=COLORS["bg_primary"],
            hover_color=COLORS["border"],
            font=FONTS.get("small"),
            command=self._open_project,
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            proj_frame,
            text="Save",
            width=60,
            height=32,
            fg_color=COLORS["bg_primary"],
            hover_color=COLORS["border"],
            font=FONTS.get("small"),
            command=self._save_project,
        ).pack(side="left", padx=2)

        # Project name
        self._project_label = ctk.CTkLabel(
            toolbar,
            text="Untitled Project",
            font=FONTS.get("body_bold"),
            text_color=COLORS["text_secondary"],
        )
        self._project_label.pack(side="left", padx=PADDING["medium"])

        # Transport controls (right side)
        transport = ctk.CTkFrame(toolbar, fg_color="transparent")
        transport.pack(side="right", padx=PADDING["large"])

        self._go_live_btn = ctk.CTkButton(
            transport,
            text="GO LIVE",
            width=100,
            height=36,
            fg_color=COLORS["success"],
            hover_color="#27ae60",
            font=FONTS.get("button"),
            command=self._toggle_live,
        )
        self._go_live_btn.pack(side="left", padx=5)

        self._stop_btn = ctk.CTkButton(
            transport,
            text="STOP ALL",
            width=90,
            height=36,
            fg_color=COLORS["error"],
            hover_color="#c0392b",
            font=FONTS.get("button"),
            command=self._panic_stop,
        )
        self._stop_btn.pack(side="left", padx=5)

        # Master volume
        vol_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        vol_frame.pack(side="right", padx=PADDING["medium"])

        ctk.CTkLabel(
            vol_frame,
            text="Master",
            font=FONTS.get("small"),
            text_color=COLORS["text_muted"],
        ).pack(side="left")

        self._master_vol = ctk.CTkSlider(
            vol_frame,
            from_=0,
            to=1,
            width=120,
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            progress_color=COLORS["accent_secondary"],
            command=self._on_master_volume,
        )
        self._master_vol.set(self._project.master_volume)
        self._master_vol.pack(side="left", padx=5)

        self._vol_label = ctk.CTkLabel(
            vol_frame,
            text=f"{int(self._project.master_volume * 100)}%",
            font=FONTS.get("small"),
            text_color=COLORS["text_secondary"],
            width=35,
        )
        self._vol_label.pack(side="left")

    def _build_statusbar(self) -> None:
        """Build the bottom status bar."""
        status = ctk.CTkFrame(self, fg_color=COLORS["bg_secondary"], height=28, corner_radius=0)
        status.pack(fill="x", side="bottom")
        status.pack_propagate(False)

        self._midi_status = ctk.CTkLabel(
            status,
            text="MIDI: Disconnected",
            font=FONTS.get("small"),
            text_color=COLORS["text_muted"],
        )
        self._midi_status.pack(side="left", padx=PADDING["medium"])

        self._audio_status = ctk.CTkLabel(
            status,
            text=f"Audio: {self._audio._sample_rate}Hz / {self._audio._buffer_size} buffer",
            font=FONTS.get("small"),
            text_color=COLORS["text_muted"],
        )
        self._audio_status.pack(side="right", padx=PADDING["medium"])

        # Poll MIDI status
        self._poll_status()

    def _poll_status(self) -> None:
        """Periodically update status indicators."""
        if self._midi.is_connected:
            self._midi_status.configure(
                text=f"MIDI: {self._midi.device_name}",
                text_color=COLORS["success"],
            )
        else:
            self._midi_status.configure(
                text="MIDI: Disconnected",
                text_color=COLORS["text_muted"],
            )
        self.after(1000, self._poll_status)

    # --- Project Management ---

    def _new_project(self) -> None:
        """Create a new empty project."""
        if self._trigger.is_active:
            self._toggle_live()
        self._project = ProjectConfig()
        self._project_path = None
        self._project_label.configure(text="Untitled Project")
        self._map_panel.load_mappings([])
        self._perf_panel.load_project(self._project)

    def _open_project(self) -> None:
        """Open a project file."""
        filepath = filedialog.askopenfilename(
            title="Open Project",
            initialdir=str(DEFAULT_PROJECTS_DIR),
            filetypes=[("SFX Project", "*.json"), ("All Files", "*.*")],
        )
        if not filepath:
            return
        try:
            self._project = load_project(Path(filepath))
            self._project_path = Path(filepath)
            self._project_label.configure(text=self._project.name)
            self._map_panel.load_mappings(self._project.mappings)
            self._perf_panel.load_project(self._project)
            self._master_vol.set(self._project.master_volume)
            self._vol_label.configure(text=f"{int(self._project.master_volume * 100)}%")

            # Save as last project
            self._app_config.last_project = filepath
            save_app_config(self._app_config)

            logger.info("Opened project: %s", self._project.name)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open project:\n{e}")
            logger.error("Failed to open project: %s", e)

    def _save_project(self) -> None:
        """Save the current project."""
        # Update project from current UI state
        self._project.mappings = self._map_panel.get_mappings()
        self._project.master_volume = self._master_vol.get()

        if not self._project_path:
            filepath = filedialog.asksaveasfilename(
                title="Save Project",
                initialdir=str(DEFAULT_PROJECTS_DIR),
                defaultextension=".json",
                filetypes=[("SFX Project", "*.json")],
            )
            if not filepath:
                return
            self._project_path = Path(filepath)
            # Use filename as project name if untitled
            if self._project.name == "Untitled Project":
                self._project.name = self._project_path.stem

        ensure_config_dirs()
        save_project(self._project, self._project_path)
        self._project_label.configure(text=self._project.name)

        self._app_config.last_project = str(self._project_path)
        save_app_config(self._app_config)

        logger.info("Project saved: %s", self._project.name)

    def _load_last_project(self) -> None:
        """Try to load the last opened project."""
        if self._app_config.last_project:
            path = Path(self._app_config.last_project)
            if path.exists():
                try:
                    self._project = load_project(path)
                    self._project_path = path
                    self._project_label.configure(text=self._project.name)
                    self._map_panel.load_mappings(self._project.mappings)
                    self._perf_panel.load_project(self._project)
                    self._master_vol.set(self._project.master_volume)
                    logger.info("Loaded last project: %s", self._project.name)
                except Exception as e:
                    logger.warning("Failed to load last project: %s", e)

    # --- Transport Controls ---

    def _toggle_live(self) -> None:
        """Toggle between live and standby mode."""
        if self._trigger.is_active:
            self._trigger.stop()
            self._go_live_btn.configure(text="GO LIVE", fg_color=COLORS["success"])
            self._perf_panel.set_active(False)
            logger.info("Performance mode: STANDBY")
        else:
            # Save current mappings and load into trigger engine
            self._project.mappings = self._map_panel.get_mappings()
            self._project.master_volume = self._master_vol.get()
            self._perf_panel.load_project(self._project)

            loaded = self._trigger.load_project(self._project)
            if loaded == 0 and self._project.mappings:
                messagebox.showwarning(
                    "Warning",
                    "No sounds could be loaded. Check your sound file paths.",
                )
                return

            self._trigger.start()
            self._go_live_btn.configure(text="STANDBY", fg_color=COLORS["warning"])
            self._perf_panel.set_active(True)
            self._tabview.set("Performance")
            logger.info("Performance mode: LIVE (%d sounds loaded)", loaded)

    def _panic_stop(self) -> None:
        """Emergency stop all sounds."""
        self._trigger.stop_all_sounds()
        logger.info("PANIC STOP - all sounds stopped")

    def _on_master_volume(self, value: float) -> None:
        """Handle master volume slider change."""
        self._audio.master_volume = value
        self._vol_label.configure(text=f"{int(value * 100)}%")

    def _on_mappings_changed(self) -> None:
        """Handle mapping changes from the mapping panel."""
        self._project.mappings = self._map_panel.get_mappings()

    def _on_sound_triggered(self, mapping, event) -> None:
        """Visual feedback when a sound is triggered."""
        try:
            self._perf_panel.on_trigger(mapping, event)
        except Exception:
            pass  # UI may not be ready

    # --- Cleanup ---

    def _on_close(self) -> None:
        """Handle window close - cleanup resources."""
        if self._trigger.is_active:
            self._trigger.stop()
        self._cal_panel.cleanup()
        self._midi.disconnect()
        self._audio.shutdown()

        # Save window size
        self._app_config.window_width = self.winfo_width()
        self._app_config.window_height = self.winfo_height()
        save_app_config(self._app_config)

        self.destroy()
