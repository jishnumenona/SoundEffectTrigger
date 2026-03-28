"""Entry point for Sound Effect Trigger application."""

from __future__ import annotations

import logging
import sys

from sound_effect_trigger.utils.logger import setup_logging


def main() -> None:
    """Launch the Sound Effect Trigger application."""
    setup_logging(level=logging.INFO)
    logger = logging.getLogger(__name__)
    logger.info("Starting Sound Effect Trigger v1.0.0")

    try:
        from sound_effect_trigger.gui.app import App
        app = App()
        app.mainloop()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.exception("Fatal error: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
