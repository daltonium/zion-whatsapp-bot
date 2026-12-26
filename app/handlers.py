from app.config import get_bot_config
from app.menu_engine import MenuEngine, MenuResponse
from app.schemas import BotConfig


class MessageHandler:

    def __init__(
        self,
        config: BotConfig | None = None,
    ):

        self.config = config or get_bot_config()

        self.engine = MenuEngine(self.config)

        self.triggers = {
            self.normalize_text(trigger)
            for trigger in self.config.menus.triggers
        }

    # --------------------------------------------------
    # Text normalization
    # --------------------------------------------------

    @staticmethod
    def normalize_text(text: str) -> str:

        text = text.strip().casefold()

        text = text.rstrip("!?.").strip()

        return " ".join(text.split())

    # --------------------------------------------------
    # Incoming text messages
    # --------------------------------------------------

    def handle_text(
        self,
        text: str,
    ) -> MenuResponse:

        if not isinstance(text, str):
            return self.engine.fallback()

        normalized = self.normalize_text(text)

        if normalized in self.triggers:
            return self.engine.get_main_menu()

        return self.engine.fallback()

    # --------------------------------------------------
    # Interactive selections
    # --------------------------------------------------

    def handle_interactive(
        self,
        selection_id: str,
    ) -> MenuResponse:

        return self.engine.handle_selection(
            selection_id
        )

    # --------------------------------------------------
    # Incoming WhatsApp message
    # --------------------------------------------------

    def handle_message(
        self,
        message: dict,
    ) -> MenuResponse | None:

        if not isinstance(message, dict):
            return None

        message_type = message.get("type")

        match message_type:

            case "text":

                text = message.get("text", {})

                if not isinstance(text, dict):
                    return self.engine.fallback()

                return self.handle_text(
                    text.get("body", "")
                )

            case "interactive":

                interactive = message.get(
                    "interactive", {}
                )

                if not isinstance(interactive, dict):
                    return self.engine.invalid_selection()

                reply_type = interactive.get("type")

                if reply_type not in {
                    "button_reply",
                    "list_reply",
                }:
                    return self.engine.invalid_selection()

                selection = interactive.get(
                    reply_type, {}
                )

                if not isinstance(selection, dict):
                    return self.engine.invalid_selection()

                selection_id = selection.get("id")

                if not isinstance(selection_id, str):
                    return self.engine.invalid_selection()

                return self.handle_interactive(
                    selection_id
                )

            case "button":

                button = message.get("button", {})

                if not isinstance(button, dict):
                    return self.engine.invalid_selection()

                return self.handle_interactive(
                    button.get("payload", "")
                )

            case "image" | "video" | "audio" | "document":
                return self.engine.fallback()

            case _:
                return None