import pytest

from pydantic import ValidationError

from app.config import (
    ConfigurationError,
    Settings,
    get_bot_config,
    get_settings,
    load_json,
    reject_duplicate_keys,
    validate_references,
)

from app.schemas import MenuOption


def test_settings_loaded():
    settings = get_settings()

    assert settings.app_name
    assert settings.http_timeout > 0


def test_configuration_loaded():
    config = get_bot_config()

    assert config.menus
    assert config.courses
    assert config.prayer
    assert config.contact


def test_start_menu_exists():
    config = get_bot_config()

    assert config.menus.start_menu in config.menus.menus


def test_courses_exist():
    config = get_bot_config()

    assert len(config.courses.courses) > 0


def test_eligibility_references():
    config = get_bot_config()

    for course_ids in config.courses.eligibility.values():
        for course_id in course_ids:
            assert course_id in config.courses.courses


def test_invalid_course_reference():
    config = get_bot_config().model_copy(deep=True)

    config.courses.eligibility["10th"].append(
        "invalid_course"
    )

    with pytest.raises(ConfigurationError):
        validate_references(config)


def test_invalid_menu_reference():
    config = get_bot_config().model_copy(deep=True)

    config.menus.menus["main_menu"].options[0].target = (
        "unknown_menu"
    )

    with pytest.raises(ConfigurationError):
        validate_references(config)


def test_invalid_action():
    with pytest.raises(ValidationError):
        MenuOption(
            id="test",
            title="Test",
            action="invalid_action",
            target="main_menu",
        )


def test_missing_json_file():
    with pytest.raises(ConfigurationError):
        load_json("missing_file.json")


def test_duplicate_json_keys():
    with pytest.raises(ConfigurationError):
        reject_duplicate_keys([
            ("name", "First"),
            ("name", "Second"),
        ])


def test_configuration_cache():
    first = get_bot_config()
    second = get_bot_config()

    assert first is second


def test_production_requires_credentials():
    with pytest.raises(ValidationError):
        Settings(
            app_name="Test",
            app_env="production",
            debug=False,
            log_level="INFO",
        )


def test_unreachable_menu():
    config = get_bot_config().model_copy(deep=True)

    config.menus.menus["unreachable"] = (
        config.menus.menus["contact_menu"].model_copy(
            deep=True
        )
    )

    with pytest.raises(ConfigurationError):
        validate_references(config)