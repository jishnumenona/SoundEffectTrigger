"""Performance Panel - Live performance view with visual pad triggers.

Displays a grid of pads that light up when triggered, showing
real-time feedback during a live performance.
"""

from __future__ import annotations

import logging
from typing import Optional

import customtkinter as ctk

from sound_effect_trigger.core.config import MIDIMapping, ProjectConfig
from sound_effect_trigger.core.midi_controller import MIDIEvent
from sound_effect_trigger.gui.theme import COLORS, FONTS, PADDING

logger = logging.getLogger(__name__)


class SoundPad(ctk.CTkButton):
    """A visual pad representing a mapped sound trigger."""

    FLASH_DURATION_MS = 300

    def __init__(self, parent: ctk.CTkFrame, mapping: MIDIMapping, index: int) -> None:
        self._mapping = mapping
        self._is_active = False
        self._flash_job: Optional[str] = None

        label = mapping.display_name
        sublabel = ""
        if mapping.sound_file:
            from pathlib import Path
            sublabel = f"\n{Path(mapping.sound_file).stem}"

        fg = COLORS["pad_mapped"] if mapping.sound_file else COLORS["pad_idle"]

        super().__init__(
            parent,
            text=f"{label}{sublabel}",
            width=140,
            height=100,
            fg_color=fg,
            hover_color=COLORS["accent_hover"],
            font=FONTS.get("pad_label"),
            text_color=COLORS["text_primary"],
            corner_radius=12,
        )

    def flash_active(self) -> None:
        """Briefly flash the pad to indicate it was triggered."""
        self.configure(fg_color=COLORS["pad_active"])
        self._is_active = True
        if self._flash_job:
            self.after_cancel(self._flash_job)
        self._flash_job = self.after(self.FLASH_DURATION_MS, self._reset_color)

    def _reset_color(self) -> None:
        fg = COLORS["pad_mapped"] if self._mapping.sound_file else COLORS["pad_idle"]
        self.configure(fg_color=fg)
        self._is_active = False
        self._flash_job = None


class PerformancePanel(ctk.CTkFrame):
    """Live performance view with a grid of sound pads and controls."""

    PADS_PER_ROW = 4

    def __init__(self, parent: ctk.CTkFrame) -> None:
        super().__init__(parent, fg_color=COLORS["bg_primary"])
        self._pads: dict[str, SoundPad] = {}
        self._project: Optional[ProjectConfig] = None
        self._build_ui()

    def _build_ui(self) -> None:
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=PADDING["large"], pady=PADDING["medium"])

        ctk.CTkLabel(
            header,
            text="LIVE PERFORMANCE",
            font=FONTS.get("heading"),
            text_color=COLORS["accent"],
        ).pack(side="left")

        # Status indicator
        self._status_label = ctk.CTkLabel(
            header,
            text="  STANDBY",
            font=FONTS.get("body_bold"),
            text_color=COLORS["warning"],
        )
        self._status_label.pack(side="right")

        # Panic button
        self._panic_btn = ctk.CTkButton(
            header,
            text="STOP ALL",
            width=100,
            height=35,
            fg_color=COLORS["error"],
            hover_color="#c0392b",
            font=FONTS.get("button"),
            command=self._on_panic,
        )
        self._panic_btn.pack(side="right", padx=PADDING["medium"])

        # Pad grid container
        self._grid_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._grid_frame.pack(fill="both", expand=True, padx=PADDING["large"], pady=PADDING["medium"])

        # Empty state
        self._empty_label = ctk.CTkLabel(
            self._grid_frame,
            text="No mappings configured.\nGo to the Mapping tab to set up sound triggers.",
            font=FONTS.get("body"),
            text_color=COLORS["text_muted"],
        )
        self._empty_label.pack(expand=True)

        self._panic_callback = None

    def set_panic_callback(self, callback) -> None:
        self._panic_callback = callback

    def _on_panic(self) -> None:
        if self._panic_callback:
            self._panic_callback()

    def load_project(self, project: ProjectConfig) -> None:
        """Load project mappings and build the pad grid."""
        self._project = project
        self._rebuild_pads()

    def set_active(self, active: bool) -> None:
        """Update the performance status display."""
        if active:
            self._status_label.configure(text="  LIVE", text_color=COLORS["success"])
        else:
            self._status_label.configure(text="  STANDBY", text_color=COLORS["warning"])

    def on_trigger(self, mapping: MIDIMapping, event: MIDIEvent) -> None:
        """Called when a sound is triggered - flash the corresponding pad."""
        key = f"{mapping.midi_type}_{mapping.midi_channel}_{mapping.midi_note_or_cc}"
        pad = self._pads.get(key)
        if pad:
            pad.flash_active()

    def _rebuild_pads(self) -> None:
        """Rebuild the pad grid from current project mappings."""
        for widget in self._grid_frame.winfo_children():
            widget.destroy()
        self._pads.clear()

        if not self._project or not self._project.mappings:
            self._empty_label = ctk.CTkLabel(
                self._grid_frame,
                text="No mappings configured.\nGo to the Mapping tab to set up sound triggers.",
                font=FONTS.get("body"),
                text_color=COLORS["text_muted"],
            )
            self._empty_label.pack(expand=True)
            return

        for i, mapping in enumerate(self._project.mappings):
            row = i // self.PADS_PER_ROW
            col = i % self.PADS_PER_ROW

            self._grid_frame.grid_columnconfigure(col, weight=1)
            self._grid_frame.grid_rowconfigure(row, weight=1)

            pad = SoundPad(self._grid_frame, mapping, i)
            pad.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

            key = f"{mapping.midi_type}_{mapping.midi_channel}_{mapping.midi_note_or_cc}"
            self._pads[key] = pad
