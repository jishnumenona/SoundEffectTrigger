"""Theme and styling constants for the application UI."""

# Color palette - Dark theatrical theme
COLORS = {
    "bg_primary": "#1a1a2e",
    "bg_secondary": "#16213e",
    "bg_card": "#1f2b47",
    "bg_input": "#0f1626",
    "accent": "#e94560",
    "accent_hover": "#ff6b81",
    "accent_secondary": "#533483",
    "text_primary": "#eaeaea",
    "text_secondary": "#a0a0b0",
    "text_muted": "#6c6c80",
    "success": "#2ecc71",
    "warning": "#f39c12",
    "error": "#e74c3c",
    "border": "#2a3a5c",
    "highlight": "#e94560",
    "pad_idle": "#1f2b47",
    "pad_active": "#e94560",
    "pad_mapped": "#533483",
}

FONTS = {
    "heading": ("SF Pro Display", 24, "bold"),
    "subheading": ("SF Pro Display", 16, "bold"),
    "body": ("SF Pro Text", 13),
    "body_bold": ("SF Pro Text", 13, "bold"),
    "small": ("SF Pro Text", 11),
    "mono": ("SF Mono", 12),
    "mono_small": ("SF Mono", 10),
    "button": ("SF Pro Text", 13, "bold"),
    "pad_label": ("SF Pro Display", 11, "bold"),
}

# Fallback fonts for non-macOS
FONTS_FALLBACK = {
    "heading": ("Helvetica", 24, "bold"),
    "subheading": ("Helvetica", 16, "bold"),
    "body": ("Helvetica", 13),
    "body_bold": ("Helvetica", 13, "bold"),
    "small": ("Helvetica", 11),
    "mono": ("Courier", 12),
    "mono_small": ("Courier", 10),
    "button": ("Helvetica", 13, "bold"),
    "pad_label": ("Helvetica", 11, "bold"),
}

PADDING = {
    "small": 5,
    "medium": 10,
    "large": 20,
    "xl": 30,
}
