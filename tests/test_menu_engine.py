import pytest

from app.config import get_bot_config
from app.handlers import MessageHandler
from app.menu_engine import MenuEngine


@pytest.fixture
def engine():
    return MenuEngine()


@pytest.fixture
def handler():
    return MessageHandler()


# --------------------------------------------------
# Greeting tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "greeting",
    [
        "Hi",
        "HI",
        "hello",
        "Hello!",
        "START",
        "menu",
        "  hi  ",
        "Praise the Lord",
    ],
)
def test_greetings(handler, greeting):

    response = handler.handle_text(greeting)

    assert "Welcome" in response.message
    assert len(response.options) == 3


def test_unknown_text(handler):

    response = handler.handle_text(
        "something unexpected"
    )

    assert response.options[0].id == "home"


def test_empty_text(handler):

    response = handler.handle_text("")

    assert response.options[0].id == "home"


# --------------------------------------------------
# Main menu tests
# --------------------------------------------------

def test_main_menu(engine):

    response = engine.get_main_menu()

    titles = [
        option.title for option in response.options
    ]

    assert "Course Details" in titles
    assert "Prayer Details" in titles
    assert "Contact Us" in titles


def test_main_menu_reset(engine):

    response = engine.handle_selection("home")

    assert response == engine.get_main_menu()


def test_qualification_menu(engine):

    response = engine.handle_selection("go:0")

    assert "Educational Qualification" in response.message

    assert len(response.options) == 7


# --------------------------------------------------
# Eligibility tests
# --------------------------------------------------

def test_tenth_eligibility(engine):

    response = engine.handle_selection("go:0.1")

    titles = [
        option.title for option in response.options
    ]

    assert "Certificate in Theology" in titles
    assert "Diploma in Theology" in titles

    assert "Bachelor of Theology" not in titles


def test_twelfth_eligibility(engine):

    response = engine.handle_selection("go:0.2")

    titles = [
        option.title for option in response.options
    ]

    assert "Bachelor of Theology" in titles


def test_inactive_course_hidden():

    config = get_bot_config().model_copy(deep=True)

    config.courses.courses["dth"].active = False

    engine = MenuEngine(config)

    response = engine.handle_selection("go:0.1")

    titles = [
        option.title for option in response.options
    ]

    assert "Diploma in Theology" not in titles


def test_no_eligible_courses():

    config = get_bot_config().model_copy(deep=True)

    config.courses.eligibility["10th"] = []

    engine = MenuEngine(config)

    response = engine.handle_selection("go:0.1")

    assert (
        response.message
        == config.menus.messages.no_courses
    )


# --------------------------------------------------
# Course information tests
# --------------------------------------------------

def test_course_details(engine):

    response = engine.handle_selection("go:0.1.2")

    assert "Diploma in Theology" in response.message
    assert "2 Years" in response.message


def test_admission_details(engine):

    response = engine.handle_selection(
        "go:0.1.2.0"
    )

    assert "Admission Requirements" in response.message

    assert "10th mark sheet" in response.message


def test_subjects(engine):

    response = engine.handle_selection(
        "go:0.1.2.1"
    )

    assert "Course Subjects" in response.message

    assert "Church History" in response.message


def test_missing_prospectus(engine):

    response = engine.handle_selection(
        "go:0.1.2.2"
    )

    assert "unavailable" in response.message.lower()


def test_missing_application(engine):

    response = engine.handle_selection(
        "go:0.1.2.3"
    )

    assert "unavailable" in response.message.lower()


def test_course_contact(engine):

    response = engine.handle_selection(
        "go:0.1.2.4"
    )

    assert "Admission Office" in response.message


# --------------------------------------------------
# Prayer tests
# --------------------------------------------------

def test_prayer_menu(engine):

    response = engine.handle_selection("go:1")

    assert "Prayer Ministry" in response.message


def test_prayer_timings(engine):

    response = engine.handle_selection("go:1.0")

    assert "Morning Prayer" in response.message


def test_prayer_helpline(engine):

    response = engine.handle_selection("go:1.1")

    assert "Prayer Helpline" in response.message


def test_prayer_request(engine):

    response = engine.handle_selection("go:1.2")

    assert "Prayer Request" in response.message


# --------------------------------------------------
# Contact tests
# --------------------------------------------------

def test_contact_menu(engine):

    response = engine.handle_selection("go:2")

    assert "Contact Zion Seminary" in response.message


def test_office_contact(engine):

    response = engine.handle_selection("go:2.0")

    assert "Seminary Office" in response.message


def test_admission_contact(engine):

    response = engine.handle_selection("go:2.1")

    assert "Admission Office" in response.message


def test_missing_location(engine):

    response = engine.handle_selection("go:2.2")

    assert "unavailable" in response.message.lower()


# --------------------------------------------------
# Navigation tests
# --------------------------------------------------

def test_back_navigation(engine):

    response = engine.handle_selection("go:0.1.2")

    back = next(
        option
        for option in response.options
        if option.title == "Back"
    )

    previous = engine.handle_selection(back.id)

    assert "Available Courses" in previous.message


def test_stateless_navigation():

    first_engine = MenuEngine()

    response = first_engine.handle_selection("go:0")

    selection = response.options[1]

    second_engine = MenuEngine()

    result = second_engine.handle_selection(
        selection.id
    )

    assert "Available Courses" in result.message


@pytest.mark.parametrize(
    "invalid_id",
    [
        "unknown",
        "go:",
        "go:-1",
        "go:999",
        "go:test",
        "go:0..1",
        "page:root:99",
        "page:root:-1",
        "go:" + ".".join(["0"] * 21),
    ],
)
def test_invalid_selection(engine, invalid_id):

    response = engine.handle_selection(invalid_id)

    assert (
        response.message
        == engine.config.menus.messages.invalid_selection
    )


# --------------------------------------------------
# Pagination tests
# --------------------------------------------------

def test_pagination():

    config = get_bot_config().model_copy(deep=True)

    menu = config.menus.menus["qualification_menu"]

    original = menu.options[0]

    for index in range(15):

        option = original.model_copy(
            update={
                "id": f"sample_{index}",
                "title": f"Option {index}",
            }
        )

        menu.options.append(option)

    engine = MenuEngine(config)

    first_page = engine.handle_selection("go:0")

    assert len(first_page.options) <= 10

    next_button = next(
        option
        for option in first_page.options
        if option.title == "Next Page"
    )

    second_page = engine.handle_selection(
        next_button.id
    )

    assert len(second_page.options) <= 10

    assert any(
        option.title == "Previous Page"
        for option in second_page.options
    )


# --------------------------------------------------
# WhatsApp incoming message tests
# --------------------------------------------------

def test_incoming_text_message(handler):

    message = {
        "type": "text",
        "text": {
            "body": "Hi"
        }
    }

    response = handler.handle_message(message)

    assert "Welcome" in response.message


def test_incoming_button_reply(handler):

    message = {
        "type": "interactive",
        "interactive": {
            "type": "button_reply",
            "button_reply": {
                "id": "go:0",
                "title": "Course Details",
            },
        },
    }

    response = handler.handle_message(message)

    assert "Educational Qualification" in response.message


def test_incoming_list_reply(handler):

    message = {
        "type": "interactive",
        "interactive": {
            "type": "list_reply",
            "list_reply": {
                "id": "go:0.1",
                "title": "10th Completed",
            },
        },
    }

    response = handler.handle_message(message)

    assert "Available Courses" in response.message


def test_unsupported_event(handler):

    response = handler.handle_message(
        {"type": "unknown"}
    )

    assert response is None