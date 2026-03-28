"""Mapping Panel - UI for configuring MIDI-to-sound mappings.

Allows users to assign sound files to MIDI controls, set volumes,
configure looping, and label each mapping.
"""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Callable, Optional

import customtkinter as ctk

from sound_effect_trigger.core.config import MIDIMapping
from sound_effect_trigger.core.midi_controller import (
    MIDIController,
    MIDIEvent,
    MIDIEventType,
    get_control_name,
)
from sound_effect_trigger.gui.theme import COLORS, FONTS, PADDING

logger = logging.getLogger(__name__)


class MappingRow(ctk.CTkFrame):
    """A single mapping row in the mapping editor."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        index: int,
        mapping: MIDIMapping,
        on_delete: Callable[[int], None],
        on_learn: Callable[[int], None],
        on_update: Callable[[int, MIDIMapping], None],
    ) -> None:
        super().__init__(parent, fg_color=COLORS["bg_card"], corner_radius=8)
        self._index = index
        self._mapping = mapping
        self._on_delete = on_delete
        self._on_learn = on_learn
        self._on_update = on_update
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        pad = PADDING["small"]

        # Index label
        idx_label = ctk.CTkLabel(
            self,
            text=f"#{self._index + 1}",
            font=FONTS.get("body_bold"),
            text_color=COLORS["text_muted"],
            width=35,
        )
        idx_label.grid(row=0, column=0, padx=pad, pady=pad, rowspan=2)

        # Label entry
        self._label_entry = ctk.CTkEntry(
            self,
            placeholder_text="Label (e.g., Thunder)",
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            width=180,
        )
        if self._mapping.label:
            self._label_entry.insert(0, self._mapping.label)
        self._label_entry.grid(row=0, column=1, padx=pad, pady=(pad, 2), sticky="w")
        self._label_entry.bind("<FocusOut>", lambda e: self._save_changes())

        # MIDI Learn button + display
        midi_frame = ctk.CTkFrame(self, fg_color="transparent")
        midi_frame.grid(row=0, column=2, padx=pad, pady=(pad, 2))

        self._midi_label = ctk.CTkLabel(
            midi_frame,
            text=self._get_midi_display(),
            font=FONTS.get("mono_small"),
            text_color=COLORS["accent"],
            width=160,
        )
        self._midi_label.pack(side="left", padx=(0, 5))

        learn_btn = ctk.CTkButton(
            midi_frame,
            text="Learn",
            width=60,
            height=28,
            fg_color=COLORS["accent_secondary"],
            hover_color=COLORS["accent"],
            font=FONTS.get("small"),
            command=lambda: self._on_learn(self._index),
        )
        learn_btn.pack(side="left")

        # Sound file selector
        sound_frame = ctk.CTkFrame(self, fg_color="transparent")
        sound_frame.grid(row=0, column=3, padx=pad, pady=(pad, 2))

        self._sound_label = ctk.CTkLabel(
            sound_frame,
            text=self._get_sound_display(),
            font=FONTS.get("small"),
            text_color=COLORS["text_secondary"],
            width=180,
            anchor="w",
        )
        self._sound_label.pack(side="left", padx=(0, 5))

        browse_btn = ctk.CTkButton(
            sound_frame,
            text="Browse",
            width=65,
            height=28,
            fg_color=COLORS["bg_secondary"],
            hover_color=COLORS["border"],
            font=FONTS.get("small"),
            command=self._browse_sound,
        )
        browse_btn.pack(side="left")

        # Volume slider
        vol_frame = ctk.CTkFrame(self, fg_color="transparent")
        vol_frame.grid(row=1, column=1, columnspan=2, padx=pad, pady=(2, pad), sticky="w")

        ctk.CTkLabel(
            vol_frame,
            text="Vol:",
            font=FONTS.get("small"),
            text_color=COLORS["text_muted"],
        ).pack(side="left")

        self._volume_slider = ctk.CTkSlider(
            vol_frame,
            from_=0,
            to=1,
            width=150,
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            progress_color=COLORS["accent_secondary"],
            command=self._on_volume_change,
        )
        self._volume_slider.set(self._mapping.volume)
        self._volume_slider.pack(side="left", padx=5)

        self._vol_label = ctk.CTkLabel(
            vol_frame,
            text=f"{int(self._mapping.volume * 100)}%",
            font=FONTS.get("small"),
            text_color=COLORS["text_secondary"],
            width=40,
        )
        self._vol_label.pack(side="left")

        # Loop checkbox
        self._loop_var = ctk.BooleanVar(value=self._mapping.loop)
        loop_cb = ctk.CTkCheckBox(
            vol_frame,
            text="Loop",
            variable=self._loop_var,
            font=FONTS.get("small"),
            text_color=COLORS["text_secondary"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._save_changes,
        )
        loop_cb.pack(side="left", padx=(15, 0))

        # Delete button
        del_btn = ctk.CTkButton(
            self,
            text="X",
            width=30,
            height=30,
            fg_color=COLORS["error"],
            hover_color="#c0392b",
            font=FONTS.get("body_bold"),
            command=lambda: self._on_delete(self._index),
        )
        del_btn.grid(row=0, column=4, padx=pad, pady=pad, rowspan=2)

    def _get_midi_display(self) -> str:
        if self._mapping.control_name:
            return self._mapping.control_name
        if self._mapping.midi_note_or_cc > 0:
            return f"{self._mapping.midi_type.upper()} {self._mapping.midi_note_or_cc} Ch{self._mapping.midi_channel}"
        return "Not assigned"

    def _get_sound_display(self) -> str:
        if self._mapping.sound_file:
            return Path(self._mapping.sound_file).name
        return "No sound selected"

    def _browse_sound(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Select Sound File",
            filetypes=[
                ("Audio Files", "*.wav *.mp3 *.ogg *.flac *.aiff *.aif"),
                ("WAV Files", "*.wav"),
                ("MP3 Files", "*.mp3"),
                ("All Files", "*.*"),
            ],
        )
        if filepath:
            self._mapping.sound_file = filepath
            self._sound_label.configure(text=Path(filepath).name)
            self._save_changes()

    def _on_volume_change(self, value: float) -> None:
        self._vol_label.configure(text=f"{int(value * 100)}%")
        self._mapping.volume = value
        self._save_changes()

    def _save_changes(self) -> None:
        self._mapping.label = self._label_entry.get()
        self._mapping.loop = self._loop_var.get()
        self._on_update(self._index, self._mapping)

    def update_midi_assignment(self, event: MIDIEvent) -> None:
        """Update this mapping with a learned MIDI assignment."""
        if event.event_type in (MIDIEventType.NOTE_ON, MIDIEventType.NOTE_OFF):
            self._mapping.midi_type = "note"
        else:
            self._mapping.midi_type = "cc"
        self._mapping.midi_channel = event.channel
        self._mapping.midi_note_or_cc = event.note_or_cc
        self._mapping.control_name = get_control_name(event)
        self._midi_label.configure(text=self._get_midi_display())
        self._save_changes()


class MappingPanel(ctk.CTkScrollableFrame):
    """Panel for editing all MIDI-to-sound mappings in a project."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        midi_controller: MIDIController,
        on_mappings_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(
            parent,
            fg_color=COLORS["bg_primary"],
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["accent"],
        )
        self._midi = midi_controller
        self._on_mappings_changed = on_mappings_changed
        self._mappings: list[MIDIMapping] = []
        self._rows: list[MappingRow] = []
        self._learning_index: Optional[int] = None

        self._build_header()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=PADDING["medium"], pady=PADDING["medium"])

        ctk.CTkLabel(
            header,
            text="MIDI Mappings",
            font=FONTS.get("subheading"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        add_btn = ctk.CTkButton(
            header,
            text="+ Add Mapping",
            width=120,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS.get("button"),
            command=self._add_mapping,
        )
        add_btn.pack(side="right")

    def load_mappings(self, mappings: list[MIDIMapping]) -> None:
        """Load a list of mappings into the panel."""
        self._mappings = list(mappings)
        self._rebuild_rows()

    def get_mappings(self) -> list[MIDIMapping]:
        """Get the current list of mappings."""
        return list(self._mappings)

    def _add_mapping(self) -> None:
        self._mappings.append(MIDIMapping())
        self._rebuild_rows()
        self._notify_changed()

    def _delete_mapping(self, index: int) -> None:
        if 0 <= index < len(self._mappings):
            self._mappings.pop(index)
            self._rebuild_rows()
            self._notify_changed()

    def _update_mapping(self, index: int, mapping: MIDIMapping) -> None:
        if 0 <= index < len(self._mappings):
            self._mappings[index] = mapping
            self._notify_changed()

    def _start_learn(self, index: int) -> None:
        """Start MIDI learn mode for a specific mapping."""
        self._learning_index = index
        self._midi.register_callback(self._on_learn_event)
        logger.info("MIDI Learn started for mapping #%d", index + 1)

    def _on_learn_event(self, event: MIDIEvent) -> None:
        """Handle MIDI event during learn mode."""
        if self._learning_index is None:
            return
        if event.event_type not in (MIDIEventType.NOTE_ON, MIDIEventType.CONTROL_CHANGE):
            return
        if event.event_type == MIDIEventType.NOTE_ON and event.value == 0:
            return

        idx = self._learning_index
        self._learning_index = None
        self._midi.unregister_callback(self._on_learn_event)

        if 0 <= idx < len(self._rows):
            self._rows[idx].update_midi_assignment(event)
        logger.info("MIDI Learn completed for mapping #%d", idx + 1)

    def _rebuild_rows(self) -> None:
        """Rebuild all mapping rows."""
        for row in self._rows:
            row.destroy()
        self._rows.clear()

        for i, mapping in enumerate(self._mappings):
            row = MappingRow(
                self,
                index=i,
                mapping=mapping,
                on_delete=self._delete_mapping,
                on_learn=self._start_learn,
                on_update=self._update_mapping,
            )
            row.pack(fill="x", padx=PADDING["medium"], pady=(0, PADDING["small"]))
            self._rows.append(row)

    def _notify_changed(self) -> None:
        if self._on_mappings_changed:
            self._on_mappings_changed()
