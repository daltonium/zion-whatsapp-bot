"""Offline simulator. Numbers select options locally, like taps on WhatsApp."""
import argparse
import json

from app.handlers import MessageHandler
from app.message_builder import build_messages


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    bot = MessageHandler()
    response = bot.handle_text("Hi")
    while True:
        payloads = build_messages("SIMULATOR", response, bot.config.menus.navigation.list_button)
        if args.debug:
            print(json.dumps(payloads, indent=2, ensure_ascii=False))
        print("\n" + response.message)
        for payload in payloads:
            if payload["type"] in ("location", "document"):
                print(payload[payload["type"]])
        for i, option in enumerate(response.options, 1):
            print(f"{i}. {option.title}", option.description or "")
        try:
            choice = input("Number, Hi or quit > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if choice.lower() in ("quit", "exit", "q"):
            break
        if choice.isdecimal() and len(choice) < 3 and 1 <= int(choice) <= len(response.options):
            response = bot.handle_interactive(response.options[int(choice)-1].id)
        else:
            response = bot.handle_text(choice)


if __name__ == "__main__":
    main()
