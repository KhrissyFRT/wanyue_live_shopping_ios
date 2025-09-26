"""Core platform services for the Redeploy online course community."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Sequence

from .models import (
    ChatMessage,
    Course,
    DashboardMetrics,
    Enrollment,
    JobPosting,
    PricingCycle,
    PricingOption,
    Topic,
    User,
    UserRole,
)


class RedeployPlatform:
    """In-memory orchestration of the Redeploy learning ecosystem."""

    def __init__(self) -> None:
        self._root_topics: Dict[str, Topic] = {}
        self._topic_index: Dict[tuple[str, ...], Topic] = {}
        self._courses: Dict[int, Course] = {}
        self._users: Dict[int, User] = {}
        self._enrollments: Dict[int, List[Enrollment]] = defaultdict(list)
        self._chat_messages: Dict[int, List[ChatMessage]] = defaultdict(list)
        self._job_postings: Dict[int, JobPosting] = {}
        self._course_revenue: Dict[int, float] = defaultdict(float)
        self._next_course_id = 1
        self._next_user_id = 1
        self._next_job_id = 1

    # ------------------------------------------------------------------
    # Topic management
    # ------------------------------------------------------------------
    def create_topic(
        self, name: str, description: str, parent_path: Optional[Sequence[str]] = None
    ) -> Topic:
        """Create a topic or subtopic.

        Args:
            name: The display name of the topic.
            description: Short description highlighting the focus area.
            parent_path: Optional path representing the hierarchy (e.g. ["Business", "Leadership"]).
        """

        topic = Topic(name=name, description=description)
        path = tuple(parent_path or []) + (name,)

        if parent_path:
            parent = self._get_topic_node(parent_path)
            parent.add_subtopic(topic)
        else:
            self._root_topics[name] = topic

        self._topic_index[path] = topic
        return topic

    def list_topics(self) -> List[Topic]:
        return list(self._root_topics.values())

    def _get_topic_node(self, path: Sequence[str]) -> Topic:
        key = tuple(path)
        if key not in self._topic_index:
            raise KeyError(f"Topic path {path} does not exist")
        return self._topic_index[key]

    # ------------------------------------------------------------------
    # User management
    # ------------------------------------------------------------------
    def register_user(self, name: str, role: UserRole = UserRole.LEARNER) -> User:
        user = User(id=self._next_user_id, name=name, role=role)
        self._users[user.id] = user
        self._next_user_id += 1
        return user

    def get_user(self, user_id: int) -> User:
        return self._users[user_id]

    def list_users(self, role: Optional[UserRole] = None) -> List[User]:
        if role is None:
            return list(self._users.values())
        return [user for user in self._users.values() if user.role == role]

    # ------------------------------------------------------------------
    # Course management
    # ------------------------------------------------------------------
    def create_course(
        self,
        title: str,
        description: str,
        topic_path: Sequence[str],
        instructor_id: int,
        pricing_options: Iterable[PricingOption],
        *,
        accredited: bool = True,
        materials: Optional[Iterable[str]] = None,
        tags: Optional[Iterable[str]] = None,
        live_chat_enabled: bool = True,
        max_participants: Optional[int] = None,
    ) -> Course:
        if instructor_id not in self._users:
            raise KeyError("Instructor does not exist")
        if self._users[instructor_id].role not in {UserRole.INSTRUCTOR, UserRole.ORGANIZATION_ADMIN}:
            raise ValueError("Only instructors or organization admins can create courses")
        self._ensure_topic_exists(topic_path)

        course = Course(
            id=self._next_course_id,
            title=title,
            description=description,
            topic_path=list(topic_path),
            instructor_id=instructor_id,
            pricing_options=list(pricing_options),
            accredited=accredited,
            materials=list(materials or []),
            tags=list(tags or []),
            live_chat_enabled=live_chat_enabled,
            max_participants=max_participants,
        )
        self._courses[course.id] = course
        self._users[instructor_id].created_courses.append(course.id)
        self._next_course_id += 1
        return course

    def list_courses(self) -> List[Course]:
        return list(self._courses.values())

    def get_course(self, course_id: int) -> Course:
        return self._courses[course_id]

    def _ensure_topic_exists(self, topic_path: Sequence[str]) -> None:
        try:
            self._get_topic_node(topic_path)
        except KeyError as exc:
            raise KeyError(f"Topic path {topic_path} does not exist") from exc

    # ------------------------------------------------------------------
    # Wallets and payments
    # ------------------------------------------------------------------
    def deposit(self, user_id: int, amount: float) -> None:
        self.get_user(user_id).wallet.deposit(amount)

    def withdraw(self, user_id: int, amount: float) -> None:
        self.get_user(user_id).wallet.withdraw(amount)

    # ------------------------------------------------------------------
    # Enrollment and certification
    # ------------------------------------------------------------------
    def enroll(self, user_id: int, course_id: int, pricing_label: Optional[str] = None) -> Enrollment:
        user = self.get_user(user_id)
        course = self.get_course(course_id)

        if course.max_participants and len(course.enrolled_user_ids) >= course.max_participants:
            raise ValueError("Course is at capacity")

        option = self._select_pricing_option(course, pricing_label)
        user.wallet.withdraw(option.amount)
        self._course_revenue[course_id] += option.amount

        enrollment = Enrollment(course_id=course_id, user_id=user_id, timestamp=datetime.utcnow())
        self._enrollments[user_id].append(enrollment)
        course.enrolled_user_ids.append(user_id)
        user.enrolled_courses.append(course_id)
        return enrollment

    def _select_pricing_option(self, course: Course, pricing_label: Optional[str]) -> PricingOption:
        if pricing_label:
            for option in course.pricing_options:
                if option.label == pricing_label:
                    return option
            raise ValueError(f"Pricing option '{pricing_label}' not found")
        if not course.pricing_options:
            raise ValueError("Course has no pricing options configured")
        return course.pricing_options[0]

    def mark_course_completed(self, user_id: int, course_id: int) -> None:
        user = self.get_user(user_id)
        course = self.get_course(course_id)

        for enrollment in self._enrollments[user_id]:
            if enrollment.course_id == course_id:
                enrollment.completed = True
                if course.accredited and course_id not in user.certificates:
                    user.certificates.append(course_id)
                return
        raise ValueError("Enrollment not found for user")

    def user_enrollments(self, user_id: int) -> List[Enrollment]:
        return list(self._enrollments[user_id])

    # ------------------------------------------------------------------
    # Live chat and community
    # ------------------------------------------------------------------
    def post_chat_message(self, course_id: int, user_id: int, content: str) -> ChatMessage:
        course = self.get_course(course_id)
        if not course.live_chat_enabled:
            raise ValueError("Live chat is disabled for this course")
        if user_id not in course.enrolled_user_ids and user_id != course.instructor_id:
            raise PermissionError("User must be enrolled to participate in chat")
        message = ChatMessage(
            course_id=course_id,
            user_id=user_id,
            content=content,
            timestamp=datetime.utcnow(),
        )
        self._chat_messages[course_id].append(message)
        return message

    def list_chat_messages(self, course_id: int) -> List[ChatMessage]:
        return list(self._chat_messages[course_id])

    # ------------------------------------------------------------------
    # Job board
    # ------------------------------------------------------------------
    def create_job_posting(self, title: str, company: str, url: str, description: str) -> JobPosting:
        posting = JobPosting(
            id=self._next_job_id,
            title=title,
            company=company,
            url=url,
            description=description,
        )
        self._job_postings[posting.id] = posting
        self._next_job_id += 1
        return posting

    def list_job_postings(self) -> List[JobPosting]:
        return list(self._job_postings.values())

    # ------------------------------------------------------------------
    # Analytics and dashboards
    # ------------------------------------------------------------------
    def dashboard_metrics(self) -> DashboardMetrics:
        total_learners = len(self.list_users(UserRole.LEARNER))
        active_courses = len(self._courses)
        accredited_courses = sum(1 for course in self._courses.values() if course.accredited)
        total_revenue = sum(self._course_revenue.values())
        job_postings = len(self._job_postings)
        certificates_awarded = sum(len(user.certificates) for user in self._users.values())
        return DashboardMetrics(
            total_learners=total_learners,
            active_courses=active_courses,
            accredited_courses=accredited_courses,
            total_revenue=total_revenue,
            job_postings=job_postings,
            certificates_awarded=certificates_awarded,
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def seed_topics(self) -> None:
        """Populate a representative topic catalog for demos and testing."""

        business = self.create_topic("Business", "Enterprise strategy and operations")
        self.create_topic("Leadership", "Executive and team leadership", ["Business"])
        self.create_topic("Management", "Project and product management", ["Business"])
        technology = self.create_topic("Technology", "Engineering and digital transformation")
        self.create_topic("Artificial Intelligence", "Machine learning and AI", ["Technology"])
        self.create_topic("Cloud Computing", "Infrastructure and DevOps", ["Technology"])
        creative = self.create_topic("Creative", "Design, marketing and storytelling")
        self.create_topic("Branding", "Brand identity and strategy", ["Creative"])
        self.create_topic("Content Marketing", "Demand generation", ["Creative"])
        # Keep references to avoid unused variable warnings
        _ = (business, technology, creative)

    def seed_job_board(self) -> None:
        self.create_job_posting(
            title="Senior Product Manager",
            company="Redeploy Partners",
            url="https://jobs.redeploy.example/product-manager",
            description="Drive enterprise learning initiatives with cross-functional teams.",
        )
        self.create_job_posting(
            title="AI Learning Strategist",
            company="Global University Alliance",
            url="https://jobs.redeploy.example/ai-learning-strategist",
            description="Design accredited MasterTrack programs for Fortune 500 clients.",
        )

    def seed_demo_data(self) -> None:
        """Convenience helper to bootstrap the platform with realistic data."""

        self.seed_topics()
        instructor = self.register_user("Dr. Maya Chen", UserRole.INSTRUCTOR)
        learner = self.register_user("Jordan Lee", UserRole.LEARNER)
        org_admin = self.register_user("Avery Patel", UserRole.ORGANIZATION_ADMIN)
        _ = org_admin  # avoid unused variable

        leadership_path = ["Business", "Leadership"]
        pricing = [
            PricingOption("One-time", 199.0, PricingCycle.ONE_TIME),
            PricingOption("Monthly", 39.0, PricingCycle.MONTHLY),
            PricingOption("MasterTrack", 2500.0, PricingCycle.MASTERTRACK),
            PricingOption("Business Team", 360.0, PricingCycle.BUSINESS, min_users=2, max_users=20),
        ]
        course = self.create_course(
            title="Enterprise Leadership Academy",
            description="Accredited leadership development with job board integration.",
            topic_path=leadership_path,
            instructor_id=instructor.id,
            pricing_options=pricing,
            accredited=True,
            materials=["leadership-handbook.pdf", "executive-playbook.zip"],
            tags=["executive", "team"],
        )
        self.deposit(learner.id, 500.0)
        self.enroll(learner.id, course.id, pricing_label="One-time")
        self.mark_course_completed(learner.id, course.id)
        self.post_chat_message(course.id, instructor.id, "Welcome to the academy! Introduce yourselves.")
        self.post_chat_message(course.id, learner.id, "Excited to learn and apply new leadership frameworks.")
        self.seed_job_board()
