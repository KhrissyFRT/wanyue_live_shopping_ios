"""Core platform logic for the Redeploy online course community."""
from typing import Dict, List
from .models import Course, Topic, User

class RedeployPlatform:
    """In-memory implementation of the course platform.

    This is a minimal prototype demonstrating how courses, users and wallets
    might interact in a production system. It does not persist data and is
    intended solely for educational purposes.
    """

    def __init__(self) -> None:
        self._courses: Dict[int, Course] = {}
        self._users: Dict[int, User] = {}
        self._topics: Dict[str, Topic] = {}
        self._next_course_id = 1
        self._next_user_id = 1

    # Topic management
    def create_topic(self, name: str, subtopics: List[str] | None = None) -> Topic:
        topic = Topic(name=name, subtopics=subtopics or [])
        self._topics[name] = topic
        return topic

    def get_topic(self, name: str) -> Topic:
        return self._topics[name]

    # Course management
    def create_course(self, title: str, topic: Topic, price: float,
                      accredited: bool = False, instructor: str = "") -> Course:
        course = Course(
            id=self._next_course_id,
            title=title,
            topic=topic,
            price=price,
            accredited=accredited,
            instructor=instructor,
        )
        self._courses[course.id] = course
        self._next_course_id += 1
        return course

    def list_courses(self) -> List[Course]:
        return list(self._courses.values())

    # User management
    def register_user(self, name: str) -> User:
        user = User(id=self._next_user_id, name=name)
        self._users[user.id] = user
        self._next_user_id += 1
        return user

    def get_user(self, user_id: int) -> User:
        return self._users[user_id]

    # Enrollment
    def enroll(self, user_id: int, course_id: int) -> None:
        user = self.get_user(user_id)
        course = self._courses[course_id]
        user.wallet.withdraw(course.price)
        user.enrolled_courses.append(course_id)

    def deposit(self, user_id: int, amount: float) -> None:
        self.get_user(user_id).wallet.deposit(amount)

    def user_courses(self, user_id: int) -> List[Course]:
        user = self.get_user(user_id)
        return [self._courses[cid] for cid in user.enrolled_courses]
