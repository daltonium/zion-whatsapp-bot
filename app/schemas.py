from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)


class BaseSchema(BaseModel):
    """Base configuration schema."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        str_min_length=1,
    )


# --------------------------------------------------
# Menu schemas
# --------------------------------------------------

class MenuOption(BaseSchema):
    id: str
    title: str = Field(max_length=24)
    action: Literal[
        "menu",
        "eligible_courses",
        "prayer",
        "contact",
        "location",
    ]
    target: str


class Menu(BaseSchema):
    title: str
    message: str | None = None
    message_key: str | None = None
    parent: str | None = None

    options: list[MenuOption] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_menu(self):
        if bool(self.message) == bool(self.message_key):
            raise ValueError(
                "Menu requires exactly one of message or message_key"
            )

        ids = [option.id for option in self.options]

        if len(ids) != len(set(ids)):
            raise ValueError(
                f"Duplicate option IDs in menu: {self.title}"
            )

        return self


class BotMessages(BaseSchema):
    welcome: str
    fallback: str
    invalid_selection: str
    no_courses: str
    document_unavailable: str
    error: str


class NavigationConfig(BaseSchema):
    back: str
    home: str
    next: str
    previous: str
    list_button: str = Field(max_length=20)


class MenusConfig(BaseSchema):
    version: str
    language: str
    start_menu: str

    triggers: list[str] = Field(min_length=1)

    messages: BotMessages
    navigation: NavigationConfig

    menus: dict[str, Menu] = Field(min_length=1)


# --------------------------------------------------
# Course schemas
# --------------------------------------------------

class Course(BaseSchema):
    name: str
    short_name: str
    menu_title: str = Field(max_length=24)

    duration: str
    eligibility: str

    medium: list[str] = Field(min_length=1)

    mode: str
    fees: str
    description: str

    subjects: list[str] = Field(min_length=1)

    admission_requirements: list[str] = Field(min_length=1)

    prospectus_url: HttpUrl | None = None
    application_url: HttpUrl | None = None

    active: bool = True


class CourseAction(BaseSchema):
    id: str
    title: str = Field(max_length=24)

    action: Literal[
        "admission",
        "subjects",
        "document",
        "application",
        "contact",
    ]

    target: str | None = None


class CoursesConfig(BaseSchema):
    version: str
    demo_data: bool

    eligibility: dict[str, list[str]]

    courses: dict[str, Course] = Field(min_length=1)

    course_actions: list[CourseAction]


# --------------------------------------------------
# Prayer schemas
# --------------------------------------------------

class PrayerSchedule(BaseSchema):
    name: str
    days: str

    start_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$"
    )

    end_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$"
    )


class PrayerTimings(BaseSchema):
    title: str
    message: str

    schedule: list[PrayerSchedule] = Field(min_length=1)

    timezone: str


class PrayerHelpline(BaseSchema):
    title: str
    message: str

    phone: str | None = None
    email: str | None = None

    availability: str


class PrayerRequest(BaseSchema):
    title: str
    message: str

    instructions: list[str]

    phone: str | None = None
    request_url: HttpUrl | None = None


class PrayerConfig(BaseSchema):
    version: str
    demo_data: bool

    timings: PrayerTimings
    helpline: PrayerHelpline
    request: PrayerRequest


# --------------------------------------------------
# Contact schemas
# --------------------------------------------------

class Organization(BaseSchema):
    name: str

    website: HttpUrl | None = None
    email: str | None = None
    phone: str | None = None


class OfficeContact(BaseSchema):
    title: str

    phone: str | None = None
    email: str | None = None

    working_days: str

    opening_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$"
    )

    closing_time: str = Field(
        pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$"
    )


class AdmissionContact(OfficeContact):
    application_url: HttpUrl | None = None


class Location(BaseSchema):
    name: str

    address: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    pincode: str | None = None

    latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90,
    )

    longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180,
    )

    google_maps_url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "Latitude and longitude must be provided together"
            )

        return self


class ContactConfig(BaseSchema):
    version: str
    demo_data: bool

    organization: Organization
    office: OfficeContact
    admission: AdmissionContact
    location: Location


# --------------------------------------------------
# Combined chatbot configuration
# --------------------------------------------------

class BotConfig(BaseSchema):
    menus: MenusConfig
    courses: CoursesConfig
    prayer: PrayerConfig
    contact: ContactConfig