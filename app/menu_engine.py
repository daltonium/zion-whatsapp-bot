from dataclasses import dataclass, field
from typing import Literal

from app.config import get_bot_config
from app.schemas import BotConfig


# --------------------------------------------------
# Response models
# --------------------------------------------------

@dataclass(frozen=True)
class MenuButton:
    id: str
    title: str
    description: str | None = None


@dataclass
class MenuResponse:
    message: str

    options: list[MenuButton] = field(
        default_factory=list
    )

    response_type: Literal[
        "text",
        "menu",
        "document",
        "location",
    ] = "menu"

    document_url: str | None = None
    document_name: str | None = None

    latitude: float | None = None
    longitude: float | None = None

    location_name: str | None = None
    location_address: str | None = None


@dataclass(frozen=True)
class Action:
    title: str
    action: str
    target: str

    description: str | None = None


@dataclass
class Screen:
    message: str

    actions: list[Action] = field(
        default_factory=list
    )

    response_type: Literal[
        "text",
        "menu",
        "document",
        "location",
    ] = "menu"

    document_url: str | None = None
    document_name: str | None = None

    latitude: float | None = None
    longitude: float | None = None

    location_name: str | None = None
    location_address: str | None = None


class InvalidSelectionError(Exception):
    """Raised when a navigation path is invalid."""


# --------------------------------------------------
# Navigation engine
# --------------------------------------------------

class MenuEngine:

    MAX_DEPTH = 20
    MAX_OPTIONS = 10
    PAGE_SIZE = 6

    def __init__(
        self,
        config: BotConfig | None = None,
    ):
        self.config = config or get_bot_config()

    # --------------------------------------------------
    # Public methods
    # --------------------------------------------------

    def get_main_menu(self) -> MenuResponse:
        return self._render_path([])

    def handle_selection(
        self,
        selection_id: str,
    ) -> MenuResponse:

        try:
            if selection_id == "home":
                return self.get_main_menu()

            if not isinstance(selection_id, str):
                raise InvalidSelectionError()

            if len(selection_id) > 200:
                raise InvalidSelectionError()

            if selection_id.startswith("go:"):

                path = self._decode_path(
                    selection_id[3:]
                )

                return self._render_path(path)

            if selection_id.startswith("page:"):

                parts = selection_id.split(":")

                if len(parts) != 3:
                    raise InvalidSelectionError()

                _, raw_path, raw_page = parts

                path = (
                    []
                    if raw_path == "root"
                    else self._decode_path(raw_path)
                )

                if not raw_page.isdecimal():
                    raise InvalidSelectionError()

                page = int(raw_page)

                return self._render_path(
                    path,
                    page=page,
                )

            raise InvalidSelectionError()

        except InvalidSelectionError:
            return self.invalid_selection()

    def invalid_selection(self) -> MenuResponse:

        return MenuResponse(
            message=(
                self.config.menus.messages
                .invalid_selection
            ),
            options=[
                MenuButton(
                    id="home",
                    title=self.config.menus.navigation.home,
                )
            ],
        )

    def fallback(self) -> MenuResponse:

        return MenuResponse(
            message=self.config.menus.messages.fallback,
            options=[
                MenuButton(
                    id="home",
                    title=self.config.menus.navigation.home,
                )
            ],
        )

    # --------------------------------------------------
    # Navigation utilities
    # --------------------------------------------------

    @staticmethod
    def _encode_path(path: list[int]) -> str:

        if not path:
            return "home"

        encoded = ".".join(
            str(index) for index in path
        )

        return f"go:{encoded}"

    def _decode_path(
        self,
        raw_path: str,
    ) -> list[int]:

        parts = raw_path.split(".")

        if len(parts) > self.MAX_DEPTH:
            raise InvalidSelectionError()

        if not all(
            part.isascii() and part.isdecimal()
            for part in parts
        ):
            raise InvalidSelectionError()

        return [int(part) for part in parts]

    @staticmethod
    def _page_id(
        path: list[int],
        page: int,
    ) -> str:

        encoded = (
            ".".join(str(index) for index in path)
            if path else "root"
        )

        return f"page:{encoded}:{page}"

    # --------------------------------------------------
    # Path resolution
    # --------------------------------------------------

    def _resolve_path(
        self,
        path: list[int],
    ) -> Screen:

        screen = self._build_menu(
            self.config.menus.start_menu
        )

        for index in path:

            if index < 0 or index >= len(screen.actions):
                raise InvalidSelectionError()

            selected_action = screen.actions[index]

            screen = self._execute_action(
                selected_action
            )

        return screen

    def _render_path(
        self,
        path: list[int],
        page: int = 0,
    ) -> MenuResponse:

        screen = self._resolve_path(path)

        navigation = self.config.menus.navigation

        actions = screen.actions

        options = []

        navigation_count = 2 if path else 0

        requires_pagination = (
            len(actions) + navigation_count
            > self.MAX_OPTIONS
        )

        if page < 0:
            raise InvalidSelectionError()

        if requires_pagination:

            start = page * self.PAGE_SIZE
            end = start + self.PAGE_SIZE

            if start >= len(actions):
                raise InvalidSelectionError()

            visible_actions = actions[start:end]

        else:

            if page != 0:
                raise InvalidSelectionError()

            start = 0
            end = len(actions)
            visible_actions = actions

        for position, action in enumerate(
            visible_actions,
            start=start,
        ):

            next_path = path + [position]

            options.append(
                MenuButton(
                    id=self._encode_path(next_path),
                    title=action.title,
                    description=action.description,
                )
            )

        if requires_pagination:

            if page > 0:
                options.append(
                    MenuButton(
                        id=self._page_id(
                            path,
                            page - 1,
                        ),
                        title=navigation.previous,
                    )
                )

            if end < len(actions):
                options.append(
                    MenuButton(
                        id=self._page_id(
                            path,
                            page + 1,
                        ),
                        title=navigation.next,
                    )
                )

        if path:

            parent_path = path[:-1]

            if parent_path:

                parent_screen = self._resolve_path(
                    parent_path
                )

                parent_page = 0

                if (
                    len(parent_screen.actions) + 2
                    > self.MAX_OPTIONS
                ):
                    parent_page = (
                        path[-1] // self.PAGE_SIZE
                    )

                back_id = (
                    self._page_id(
                        parent_path,
                        parent_page,
                    )
                    if parent_page > 0
                    else self._encode_path(parent_path)
                )

                options.append(
                    MenuButton(
                        id=back_id,
                        title=navigation.back,
                    )
                )

            options.append(
                MenuButton(
                    id="home",
                    title=navigation.home,
                )
            )

        response_type = screen.response_type

        if not options and response_type == "menu":
            response_type = "text"

        return MenuResponse(
            message=screen.message,
            options=options,
            response_type=response_type,
            document_url=screen.document_url,
            document_name=screen.document_name,
            latitude=screen.latitude,
            longitude=screen.longitude,
            location_name=screen.location_name,
            location_address=screen.location_address,
        )

    # --------------------------------------------------
    # Action dispatcher
    # --------------------------------------------------

    def _execute_action(
        self,
        action: Action,
    ) -> Screen:

        match action.action:

            case "menu":
                return self._build_menu(
                    action.target
                )

            case "eligible_courses":
                return self._build_eligible_courses(
                    action.target
                )

            case "course":
                return self._build_course(
                    action.target
                )

            case "admission":
                return self._build_admission(
                    action.target
                )

            case "subjects":
                return self._build_subjects(
                    action.target
                )

            case "document":
                return self._build_document(
                    action.target
                )

            case "application":
                return self._build_application(
                    action.target
                )

            case "prayer":
                return self._build_prayer(
                    action.target
                )

            case "contact":
                return self._build_contact(
                    action.target
                )

            case "location":
                return self._build_location()

            case _:
                raise InvalidSelectionError()

    # --------------------------------------------------
    # Static menus
    # --------------------------------------------------

    def _build_menu(
        self,
        menu_id: str,
    ) -> Screen:

        menu = self.config.menus.menus.get(menu_id)

        if menu is None:
            raise InvalidSelectionError()

        if menu.message_key:

            message = getattr(
                self.config.menus.messages,
                menu.message_key,
            )

        else:
            message = menu.message or menu.title

        actions = [
            Action(
                title=option.title,
                action=option.action,
                target=option.target,
            )
            for option in menu.options
        ]

        return Screen(
            message=message,
            actions=actions,
        )

    # --------------------------------------------------
    # Eligibility filtering
    # --------------------------------------------------

    def _build_eligible_courses(
        self,
        qualification: str,
    ) -> Screen:

        courses_config = self.config.courses

        course_ids = courses_config.eligibility.get(
            qualification
        )

        if course_ids is None:
            raise InvalidSelectionError()

        actions = []

        for course_id in course_ids:

            course = courses_config.courses.get(
                course_id
            )

            if course is None or not course.active:
                continue

            actions.append(
                Action(
                    title=course.menu_title,
                    action="course",
                    target=course_id,
                    description=course.duration,
                )
            )

        if not actions:

            return Screen(
                message=(
                    self.config.menus.messages.no_courses
                )
            )

        message = (
            "📚 *Available Courses*\n\n"
            "Based on your educational qualification, "
            "please select a course to explore."
        )

        if courses_config.demo_data:
            message += "\n\n_Demo information only._"

        return Screen(
            message=message,
            actions=actions,
        )

    # --------------------------------------------------
    # Individual course details
    # --------------------------------------------------

    def _get_course(self, course_id: str):

        course = self.config.courses.courses.get(
            course_id
        )

        if course is None or not course.active:
            raise InvalidSelectionError()

        return course

    def _build_course(
        self,
        course_id: str,
    ) -> Screen:

        course = self._get_course(course_id)

        medium = ", ".join(course.medium)

        message = (
            f"🎓 *{course.name} ({course.short_name})*\n\n"
            f"{course.description}\n\n"
            f"📅 Duration: {course.duration}\n"
            f"📚 Eligibility: {course.eligibility}\n"
            f"🌐 Medium: {medium}\n"
            f"🏫 Mode: {course.mode}\n"
            f"💰 Fees: {course.fees}"
        )

        if self.config.courses.demo_data:
            message += "\n\n_Demo information only._"

        actions = []

        for item in self.config.courses.course_actions:

            target = (
                item.target
                if item.action == "contact"
                else course_id
            )

            actions.append(
                Action(
                    title=item.title,
                    action=item.action,
                    target=target or course_id,
                )
            )

        return Screen(
            message=message,
            actions=actions,
        )

    # --------------------------------------------------
    # Admission requirements
    # --------------------------------------------------

    def _build_admission(
        self,
        course_id: str,
    ) -> Screen:

        course = self._get_course(course_id)

        requirements = "\n".join(
            f"{index}. {requirement}"
            for index, requirement in enumerate(
                course.admission_requirements,
                start=1,
            )
        )

        message = (
            f"📝 *Admission Requirements*\n\n"
            f"*{course.name}*\n\n"
            f"{requirements}\n\n"
            "Please contact the admission office "
            "for further assistance."
        )

        if self.config.courses.demo_data:
            message += "\n\n_Demo information only._"

        return Screen(message=message)

    # --------------------------------------------------
    # Course subjects
    # --------------------------------------------------

    def _build_subjects(
        self,
        course_id: str,
    ) -> Screen:

        course = self._get_course(course_id)

        subjects = "\n".join(
            f"• {subject}"
            for subject in course.subjects
        )

        message = (
            f"📖 *Course Subjects*\n\n"
            f"*{course.name}*\n\n"
            f"{subjects}"
        )

        if self.config.courses.demo_data:
            message += "\n\n_Demo information only._"

        return Screen(message=message)

    # --------------------------------------------------
    # Prospectus delivery
    # --------------------------------------------------

    def _build_document(
        self,
        course_id: str,
    ) -> Screen:

        course = self._get_course(course_id)

        if not course.prospectus_url:

            return Screen(
                message=(
                    self.config.menus.messages
                    .document_unavailable
                )
            )

        return Screen(
            message=f"📄 {course.name} Prospectus",
            response_type="document",
            document_url=str(course.prospectus_url),
            document_name=(
                f"{course.short_name}_Prospectus.pdf"
            ),
        )

    # --------------------------------------------------
    # Application link
    # --------------------------------------------------

    def _build_application(
        self,
        course_id: str,
    ) -> Screen:

        course = self._get_course(course_id)

        application_url = (
            course.application_url
            or self.config.contact.admission.application_url
        )

        if not application_url:

            return Screen(
                message=(
                    "📝 Online applications are currently "
                    "unavailable.\n\n"
                    "Please contact the admission office."
                )
            )

        return Screen(
            message=(
                f"📝 *Apply for {course.name}*\n\n"
                "Complete your application using "
                "the following link.\n\n"
                f"{application_url}"
            )
        )

    # --------------------------------------------------
    # Prayer information
    # --------------------------------------------------

    def _build_prayer(
        self,
        target: str,
    ) -> Screen:

        prayer = self.config.prayer

        match target:

            case "timings":

                timings = prayer.timings

                schedule = "\n\n".join(
                    (
                        f"*{event.name}*\n"
                        f"{event.days}\n"
                        f"{event.start_time} - "
                        f"{event.end_time}"
                    )
                    for event in timings.schedule
                )

                message = (
                    f"🙏 *{timings.title}*\n\n"
                    f"{timings.message}\n\n"
                    f"{schedule}\n\n"
                    f"Timezone: {timings.timezone}"
                )

            case "helpline":

                helpline = prayer.helpline

                message = (
                    f"🙏 *{helpline.title}*\n\n"
                    f"{helpline.message}\n\n"
                    f"📞 Phone: "
                    f"{helpline.phone or 'Unavailable'}\n"
                    f"📧 Email: "
                    f"{helpline.email or 'Unavailable'}\n"
                    f"🕒 Availability: "
                    f"{helpline.availability}"
                )

            case "request":

                request = prayer.request

                instructions = "\n".join(
                    f"• {item}"
                    for item in request.instructions
                )

                message = (
                    f"🙏 *{request.title}*\n\n"
                    f"{request.message}\n\n"
                    f"{instructions}"
                )

                if request.phone:
                    message += f"\n\n📞 {request.phone}"

                if request.request_url:
                    message += (
                        f"\n\n{request.request_url}"
                    )

            case _:
                raise InvalidSelectionError()

        if prayer.demo_data:
            message += "\n\n_Demo information only._"

        return Screen(message=message)

    # --------------------------------------------------
    # Contact information
    # --------------------------------------------------

    def _build_contact(
        self,
        target: str,
    ) -> Screen:

        if target not in {"office", "admission"}:
            raise InvalidSelectionError()

        contact = getattr(
            self.config.contact,
            target,
        )

        message = (
            f"📞 *{contact.title}*\n\n"
            f"Phone: {contact.phone or 'Unavailable'}\n"
            f"Email: {contact.email or 'Unavailable'}\n\n"
            f"📅 {contact.working_days}\n"
            f"🕒 {contact.opening_time} - "
            f"{contact.closing_time}"
        )

        if self.config.contact.demo_data:
            message += "\n\n_Demo information only._"

        return Screen(message=message)

    # --------------------------------------------------
    # Location information
    # --------------------------------------------------

    def _build_location(self) -> Screen:

        location = self.config.contact.location

        if (
            location.latitude is not None
            and location.longitude is not None
        ):

            return Screen(
                message=f"📍 {location.name}",
                response_type="location",
                latitude=location.latitude,
                longitude=location.longitude,
                location_name=location.name,
                location_address=location.address,
            )

        if location.google_maps_url:

            return Screen(
                message=(
                    f"📍 *{location.name}*\n\n"
                    f"{location.google_maps_url}"
                )
            )

        address = ", ".join(
            value
            for value in [
                location.address,
                location.city,
                location.state,
                location.pincode,
            ]
            if value
        )

        if address:
            return Screen(
                message=(
                    f"📍 *{location.name}*\n\n"
                    f"{address}"
                )
            )

        return Screen(
            message=(
                "📍 Location information is currently "
                "unavailable.\n\n"
                "Please contact our office."
            )
        )