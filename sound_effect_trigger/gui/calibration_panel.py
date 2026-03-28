"""Calibration Panel - Hardware diagnostics and troubleshooting.

Provides tools for detecting MIDI devices, testing button inputs,
monitoring raw MIDI data, and debugging connection issues.
"""

from __future__ import annotations

import logging
from collections import deque
from typing import Optional

import customtkinter as ctk

from sound_effect_trigger.core.midi_controller import (
    MIDIController,
    MIDIEvent,
    MIDIEventType,
    get_control_name,
)
from sound_effect_trigger.gui.theme import COLORS, FONTS, PADDING

logger = logging.getLogger(__name__)


class CalibrationPanel(ctk.CTkFrame):
    """Hardware calibration and diagnostics panel."""

    MAX_LOG_LINES = 200

    def __init__(self, parent: ctk.CTkFrame, midi_controller: MIDIController) -> None:
        super().__init__(parent, fg_color=COLORS["bg_primary"])
        self._midi = midi_controller
        self._monitoring = False
        self._event_log: deque[str] = deque(maxlen=self.MAX_LOG_LINES)
        self._build_ui()

    def _build_ui(self) -> None:
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=PADDING["large"], pady=PADDING["medium"])

        ctk.CTkLabel(
            header,
            text="Calibration & Diagnostics",
            font=FONTS.get("heading"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        # --- Device Detection Section ---
        device_section = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=10)
        device_section.pack(fill="x", padx=PADDING["large"], pady=PADDING["medium"])

        ctk.CTkLabel(
            device_section,
            text="MIDI Device Detection",
            font=FONTS.get("subheading"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=PADDING["medium"], pady=(PADDING["medium"], 5))

        # Device list
        self._device_list = ctk.CTkTextbox(
            device_section,
            height=80,
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            font=FONTS.get("mono"),
            state="disabled",
        )
        self._device_list.pack(fill="x", padx=PADDING["medium"], pady=5)

        btn_frame = ctk.CTkFrame(device_section, fg_color="transparent")
        btn_frame.pack(fill="x", padx=PADDING["medium"], pady=PADDING["medium"])

        self._scan_btn = ctk.CTkButton(
            btn_frame,
            text="Scan for Devices",
            width=140,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS.get("button"),
            command=self._scan_devices,
        )
        self._scan_btn.pack(side="left", padx=(0, 10))

        self._connect_btn = ctk.CTkButton(
            btn_frame,
            text="Connect",
            width=100,
            fg_color=COLORS["success"],
            hover_color="#27ae60",
            font=FONTS.get("button"),
            command=self._connect_device,
        )
        self._connect_btn.pack(side="left", padx=(0, 10))

        self._disconnect_btn = ctk.CTkButton(
            btn_frame,
            text="Disconnect",
            width=100,
            fg_color=COLORS["error"],
            hover_color="#c0392b",
            font=FONTS.get("button"),
            command=self._disconnect_device,
        )
        self._disconnect_btn.pack(side="left")

        # Connection status
        self._conn_status = ctk.CTkLabel(
            btn_frame,
            text="Disconnected",
            font=FONTS.get("body_bold"),
            text_color=COLORS["error"],
        )
        self._conn_status.pack(side="right")

        # --- MIDI Monitor Section ---
        monitor_section = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=10)
        monitor_section.pack(fill="both", expand=True, padx=PADDING["large"], pady=PADDING["medium"])

        monitor_header = ctk.CTkFrame(monitor_section, fg_color="transparent")
        monitor_header.pack(fill="x", padx=PADDING["medium"], pady=(PADDING["medium"], 5))

        ctk.CTkLabel(
            monitor_header,
            text="MIDI Signal Monitor",
            font=FONTS.get("subheading"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        self._monitor_btn = ctk.CTkButton(
            monitor_header,
            text="Start Monitor",
            width=120,
            fg_color=COLORS["accent_secondary"],
            hover_color=COLORS["accent"],
            font=FONTS.get("button"),
            command=self._toggle_monitor,
        )
        self._monitor_btn.pack(side="right", padx=(10, 0))

        clear_btn = ctk.CTkButton(
            monitor_header,
            text="Clear",
            width=70,
            fg_color=COLORS["bg_secondary"],
            hover_color=COLORS["border"],
            font=FONTS.get("button"),
            command=self._clear_log,
        )
        clear_btn.pack(side="right")

        # Monitor output
        self._monitor_text = ctk.CTkTextbox(
            monitor_section,
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            font=FONTS.get("mono_small"),
            state="disabled",
        )
        self._monitor_text.pack(
            fill="both", expand=True, padx=PADDING["medium"], pady=PADDING["medium"]
        )

        # --- Last Event Display ---
        self._last_event_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=10)
        self._last_event_frame.pack(
            fill="x", padx=PADDING["large"], pady=(0, PADDING["medium"])
        )

        ctk.CTkLabel(
            self._last_event_frame,
            text="Last MIDI Event",
            font=FONTS.get("subheading"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=PADDING["medium"], pady=(PADDING["medium"], 5))

        self._event_detail = ctk.CTkLabel(
            self._last_event_frame,
            text="No events received yet. Connect a device and start the monitor.",
            font=FONTS.get("mono"),
            text_color=COLORS["text_secondary"],
            anchor="w",
            justify="left",
        )
        self._event_detail.pack(
            fill="x", padx=PADDING["medium"], pady=(0, PADDING["medium"])
        )

        # Initial scan
        self._scan_devices()

    def _scan_devices(self) -> None:
        """Scan for available MIDI devices."""
        devices = MIDIController.list_devices()
        self._device_list.configure(state="normal")
        self._device_list.delete("1.0", "end")
        if devices:
            for i, device in enumerate(devices):
                self._device_list.insert("end", f"  [{i}] {device}\n")
        else:
            self._device_list.insert("end", "  No MIDI devices found.\n")
            self._device_list.insert("end", "  Make sure your Pioneer DDJ-FLX4 is connected via USB.\n")
        self._device_list.configure(state="disabled")
        self._update_connection_status()

    def _connect_device(self) -> None:
        """Connect to the first available MIDI device (or DDJ-FLX4 if found)."""
        devices = MIDIController.list_devices()
        if not devices:
            self._log_event("ERROR: No MIDI devices found")
            return

        # Try to find DDJ-FLX4 first
        connected = self._midi.connect_by_name("DDJ")
        if not connected:
            connected = self._midi.connect(0)

        if connected:
            self._log_event(f"Connected to: {self._midi.device_name}")
        else:
            self._log_event("ERROR: Failed to connect to MIDI device")
        self._update_connection_status()

    def _disconnect_device(self) -> None:
        """Disconnect from the current MIDI device."""
        self._stop_monitoring()
        self._midi.disconnect()
        self._log_event("Disconnected from MIDI device")
        self._update_connection_status()

    def _update_connection_status(self) -> None:
        """Update the connection status display."""
        if self._midi.is_connected:
            self._conn_status.configure(
                text=f"Connected: {self._midi.device_name}",
                text_color=COLORS["success"],
            )
        else:
            self._conn_status.configure(text="Disconnected", text_color=COLORS["error"])

    def _toggle_monitor(self) -> None:
        """Toggle MIDI signal monitoring."""
        if self._monitoring:
            self._stop_monitoring()
        else:
            self._start_monitoring()

    def _start_monitoring(self) -> None:
        """Start monitoring MIDI input signals."""
        if not self._midi.is_connected:
            self._log_event("ERROR: Connect a MIDI device first")
            return
        self._monitoring = True
        self._midi.register_callback(self._on_monitor_event)
        self._monitor_btn.configure(text="Stop Monitor", fg_color=COLORS["error"])
        self._log_event("--- Monitor started ---")

    def _stop_monitoring(self) -> None:
        """Stop monitoring MIDI input signals."""
        self._monitoring = False
        self._midi.unregister_callback(self._on_monitor_event)
        self._monitor_btn.configure(
            text="Start Monitor", fg_color=COLORS["accent_secondary"]
        )
        self._log_event("--- Monitor stopped ---")

    def _on_monitor_event(self, event: MIDIEvent) -> None:
        """Handle MIDI events during monitoring."""
        control = get_control_name(event)
        line = (
            f"[{event.event_type.value:>5}] Ch:{event.channel} "
            f"{'Note' if event.event_type in (MIDIEventType.NOTE_ON, MIDIEventType.NOTE_OFF) else 'CC  '}:"
            f"{event.note_or_cc:>3}  Val:{event.value:>3}  |  {control}"
        )
        self._log_event(line)

        # Update last event detail
        detail = (
            f"Type: {event.event_type.value}\n"
            f"Channel: {event.channel}\n"
            f"Note/CC: {event.note_or_cc}\n"
            f"Value: {event.value}\n"
            f"Control: {control}\n"
            f"Raw: {event.raw_data}"
        )
        try:
            self._event_detail.configure(text=detail)
        except Exception:
            pass  # Widget may be destroyed

    def _log_event(self, text: str) -> None:
        """Add a line to the monitor log."""
        self._event_log.append(text)
        try:
            self._monitor_text.configure(state="normal")
            self._monitor_text.insert("end", text + "\n")
            self._monitor_text.see("end")
            self._monitor_text.configure(state="disabled")
        except Exception:
            pass  # Widget may be destroyed

    def _clear_log(self) -> None:
        """Clear the monitor log."""
        self._event_log.clear()
        self._monitor_text.configure(state="normal")
        self._monitor_text.delete("1.0", "end")
        self._monitor_text.configure(state="disabled")

    def cleanup(self) -> None:
        """Stop monitoring when panel is destroyed."""
        if self._monitoring:
            self._stop_monitoring()
