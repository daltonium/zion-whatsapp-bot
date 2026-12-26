import json
import os

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import (
    BaseModel,
    Field,
    SecretStr,
    model_validator,
)

from app.schemas import (
    BotConfig,
    ContactConfig,
    CoursesConfig,
    MenusConfig,
    PrayerConfig,
)


# --------------------------------------------------
# Project paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

ASSETS_DIR = BASE_DIR / "assets"

DOCUMENTS_DIR = ASSETS_DIR / "documents"


# --------------------------------------------------
# Environment variables
# --------------------------------------------------

load_dotenv(BASE_DIR / ".env")


class Settings(BaseModel):
    app_name: str
    app_env: Literal["development", "testing", "production"]

    debug: bool
    log_level: str

    whatsapp_access_token: SecretStr = SecretStr("")
    whatsapp_phone_number_id: str = ""
    whatsapp_business_account_id: str = ""

    whatsapp_verify_token: SecretStr = SecretStr("")
    meta_app_secret: SecretStr = SecretStr("")

    graph_api_version: str = ""

    http_timeout: int = Field(default=15, gt=0, le=120)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def graph_api_url(self) -> str:
        return (
            f"https://graph.facebook.com/"
            f"{self.graph_api_version}"
        )

    @model_validator(mode="after")
    def validate_production(self):
        if not self.is_production:
            return self

        required = {
            "WHATSAPP_ACCESS_TOKEN":
                self.whatsapp_access_token.get_secret_value(),

            "WHATSAPP_PHONE_NUMBER_ID":
                self.whatsapp_phone_number_id,

            "WHATSAPP_VERIFY_TOKEN":
                self.whatsapp_verify_token.get_secret_value(),

            "META_APP_SECRET":
                self.meta_app_secret.get_secret_value(),

            "GRAPH_API_VERSION":
                self.graph_api_version,
        }

        missing = [
            key
            for key, value in required.items()
            if not value.strip()
        ]

        if missing:
            raise ValueError(
                "Missing production environment variables: "
                + ", ".join(missing)
            )

        if self.debug:
            raise ValueError(
                "DEBUG must be false in production"
            )

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache environment configuration."""

    return Settings(
        app_name=os.getenv(
            "APP_NAME",
            "Zion Seminary WhatsApp Bot",
        ),
        app_env=os.getenv("APP_ENV", "development"),
        debug=os.getenv("DEBUG", "true"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),

        whatsapp_access_token=os.getenv(
            "WHATSAPP_ACCESS_TOKEN", ""
        ),
        whatsapp_phone_number_id=os.getenv(
            "WHATSAPP_PHONE_NUMBER_ID", ""
        ),
        whatsapp_business_account_id=os.getenv(
            "WHATSAPP_BUSINESS_ACCOUNT_ID", ""
        ),
        whatsapp_verify_token=os.getenv(
            "WHATSAPP_VERIFY_TOKEN", ""
        ),
        meta_app_secret=os.getenv(
            "META_APP_SECRET", ""
        ),
        graph_api_version=os.getenv(
            "GRAPH_API_VERSION", ""
        ),

        http_timeout=os.getenv("HTTP_TIMEOUT", "15"),
    )


# --------------------------------------------------
# JSON loading
# --------------------------------------------------

class ConfigurationError(Exception):
    """Raised when chatbot configuration is invalid."""


def reject_duplicate_keys(pairs):
    """Reject duplicate keys inside JSON objects."""

    result = {}

    for key, value in pairs:
        if key in result:
            raise ConfigurationError(
                f"Duplicate JSON key: {key}"
            )

        result[key] = value

    return result


def load_json(filename: str) -> dict:
    """Load a JSON configuration file."""

    path = DATA_DIR / filename

    try:
        with path.open(
            "r",
            encoding="utf-8-sig",
        ) as file:
            data = json.load(
                file,
                object_pairs_hook=reject_duplicate_keys,
            )

    except FileNotFoundError as error:
        raise ConfigurationError(
            f"Configuration file missing: {filename}"
        ) from error

    except json.JSONDecodeError as error:
        raise ConfigurationError(
            f"Invalid JSON in {filename}, "
            f"line {error.lineno}: {error.msg}"
        ) from error

    if not isinstance(data, dict):
        raise ConfigurationError(
            f"{filename} must contain a JSON object"
        )

    return data


# --------------------------------------------------
# Cross-reference validation
# --------------------------------------------------

def validate_references(config: BotConfig) -> None:
    """Validate relationships between configuration files."""

    menus = config.menus.menus
    courses = config.courses.courses
    eligibility = config.courses.eligibility

    start_menu = config.menus.start_menu

    errors = []

    if start_menu not in menus:
        errors.append(
            f"Start menu '{start_menu}' does not exist"
        )

    valid_messages = set(
        config.menus.messages.model_dump()
    )

    valid_prayer_targets = {
        "timings",
        "helpline",
        "request",
    }

    valid_contact_targets = {
        "office",
        "admission",
    }

    # Validate menu destinations

    for menu_id, menu in menus.items():

        if menu.parent and menu.parent not in menus:
            errors.append(
                f"Invalid parent '{menu.parent}' "
                f"in menu '{menu_id}'"
            )

        if menu.message_key:
            if menu.message_key not in valid_messages:
                errors.append(
                    f"Invalid message key "
                    f"'{menu.message_key}' in '{menu_id}'"
                )

        for option in menu.options:

            target = option.target

            match option.action:

                case "menu":
                    if target not in menus:
                        errors.append(
                            f"Unknown menu '{target}' "
                            f"in '{menu_id}'"
                        )

                case "eligible_courses":
                    if target not in eligibility:
                        errors.append(
                            f"Unknown qualification '{target}'"
                        )

                case "prayer":
                    if target not in valid_prayer_targets:
                        errors.append(
                            f"Unknown prayer target '{target}'"
                        )

                case "contact":
                    if target not in valid_contact_targets:
                        errors.append(
                            f"Unknown contact target '{target}'"
                        )

                case "location":
                    if target != "location":
                        errors.append(
                            f"Invalid location target '{target}'"
                        )

    # Validate eligibility references

    for qualification, course_ids in eligibility.items():

        if len(course_ids) != len(set(course_ids)):
            errors.append(
                f"Duplicate course IDs in '{qualification}'"
            )

        for course_id in course_ids:
            if course_id not in courses:
                errors.append(
                    f"Unknown course '{course_id}' "
                    f"in qualification '{qualification}'"
                )

    # Validate course actions

    action_ids = [
        action.id
        for action in config.courses.course_actions
    ]

    if len(action_ids) != len(set(action_ids)):
        errors.append("Duplicate course action IDs")

    for action in config.courses.course_actions:
        if action.action == "contact":
            if action.target not in valid_contact_targets:
                errors.append(
                    f"Invalid course contact target "
                    f"'{action.target}'"
                )

    # Detect unreachable menus

    visited = set()
    pending = [start_menu]

    while pending:
        current = pending.pop()

        if current in visited or current not in menus:
            continue

        visited.add(current)

        for option in menus[current].options:
            if option.action == "menu":
                pending.append(option.target)

    unreachable = set(menus) - visited

    if unreachable:
        errors.append(
            "Unreachable menus: "
            + ", ".join(sorted(unreachable))
        )

    # Detect unreachable active courses

    reachable_qualifications = {
        option.target
        for menu_id in visited
        for option in menus[menu_id].options
        if option.action == "eligible_courses"
    }

    reachable_courses = {
        course_id
        for qualification in reachable_qualifications
        for course_id in eligibility.get(qualification, [])
    }

    for course_id, course in courses.items():
        if course.active and course_id not in reachable_courses:
            errors.append(
                f"Active course '{course_id}' is unreachable"
            )

    if errors:
        raise ConfigurationError(
            "Configuration validation failed:\n- "
            + "\n- ".join(errors)
        )


# --------------------------------------------------
# Combined configuration
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_bot_config() -> BotConfig:
    """Load, validate and cache all chatbot content."""

    config = BotConfig(
        menus=MenusConfig.model_validate(
            load_json("menus.json")
        ),

        courses=CoursesConfig.model_validate(
            load_json("courses.json")
        ),

        prayer=PrayerConfig.model_validate(
            load_json("prayer.json")
        ),

        contact=ContactConfig.model_validate(
            load_json("contact.json")
        ),
    )

    validate_references(config)

    settings = get_settings()

    if settings.is_production:
        if any([
            config.courses.demo_data,
            config.prayer.demo_data,
            config.contact.demo_data,
        ]):
            raise ConfigurationError(
                "Demo content is prohibited in production"
            )

    return config


def reload_config() -> BotConfig:
    """Clear cached configuration and reload it."""

    get_settings.cache_clear()
    get_bot_config.cache_clear()

    return get_bot_config()


# --------------------------------------------------
# Standalone configuration verification
# --------------------------------------------------

if __name__ == "__main__":

    settings = get_settings()
    config = get_bot_config()

    print("=" * 50)
    print("ZION SEMINARY - CONFIGURATION REPORT")
    print("=" * 50)

    print(f"Application  : {settings.app_name}")
    print(f"Environment  : {settings.app_env}")
    print(f"Debug        : {settings.debug}")
    print(f"Language     : {config.menus.language}")

    print("-" * 50)

    print(f"Menus          : {len(config.menus.menus)}")
    print(f"Triggers       : {len(config.menus.triggers)}")
    print(f"Courses        : {len(config.courses.courses)}")
    print(f"Qualifications : {len(config.courses.eligibility)}")
    print(f"Course Actions : {len(config.courses.course_actions)}")
    print(f"Prayer Events  : {len(config.prayer.timings.schedule)}")

    print("-" * 50)

    print("[PASS] Environment configuration")
    print("[PASS] JSON loading")
    print("[PASS] Pydantic validation")
    print("[PASS] Menu references")
    print("[PASS] Course references")
    print("[PASS] Navigation reachability")

    print("=" * 50)
    print("Configuration loaded successfully.")
    print("=" * 50)