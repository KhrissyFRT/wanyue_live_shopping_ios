"""Domain models for the Redeploy learning platform."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class UserRole(str, Enum):
    """Possible roles a user can have within the platform."""

    LEARNER = "learner"
    INSTRUCTOR = "instructor"
    ORGANIZATION_ADMIN = "organization_admin"


@dataclass
class Topic:
    """Represents a node in the topic tree."""

    name: str
    description: str
    subtopics: Dict[str, "Topic"] = field(default_factory=dict)

    def add_subtopic(self, subtopic: "Topic") -> None:
        """Attach a subtopic to the current topic."""

        self.subtopics[subtopic.name] = subtopic

    def list_subtopics(self) -> List["Topic"]:
        return list(self.subtopics.values())


class PricingCycle(str, Enum):
    """Defines billing cadence for paid content."""

    ONE_TIME = "one_time"
    MONTHLY = "monthly"
    ANNUAL = "annual"
    MASTERTRACK = "mastertrack"
    BUSINESS = "business"


@dataclass
class PricingOption:
    """Represents a purchasable option for a course."""

    label: str
    amount: float
    cycle: PricingCycle
    min_users: int = 1
    max_users: Optional[int] = None

    def describe(self) -> str:
        details = f"${self.amount:,.2f} {self.cycle.replace('_', ' ').title()}"
        if self.min_users > 1 or self.max_users:
            limits = f"for {self.min_users}+ users"
            if self.max_users:
                limits = f"for {self.min_users}-{self.max_users} users"
            details = f"{details} ({limits})"
        return details


@dataclass
class Wallet:
    """Simple wallet backed by the Redeploy RED token."""

    balance: float = 0.0
    currency: str = "RED"

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        self.balance -= amount


@dataclass
class User:
    """A platform participant who may create or consume content."""

    id: int
    name: str
    role: UserRole
    wallet: Wallet = field(default_factory=Wallet)
    enrolled_courses: List[int] = field(default_factory=list)
    created_courses: List[int] = field(default_factory=list)
    certificates: List[int] = field(default_factory=list)


@dataclass
class Course:
    """A single course within the Redeploy community."""

    id: int
    title: str
    description: str
    topic_path: List[str]
    instructor_id: int
    pricing_options: List[PricingOption]
    accredited: bool
    materials: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    live_chat_enabled: bool = True
    max_participants: Optional[int] = None
    enrolled_user_ids: List[int] = field(default_factory=list)

    def add_material(self, material: str) -> None:
        if material not in self.materials:
            self.materials.append(material)

    def add_tag(self, tag: str) -> None:
        if tag not in self.tags:
            self.tags.append(tag)


@dataclass
class Enrollment:
    """Record of a user's enrollment in a course."""

    course_id: int
    user_id: int
    timestamp: datetime
    completed: bool = False


@dataclass
class ChatMessage:
    """A message in a course live chat room."""

    course_id: int
    user_id: int
    content: str
    timestamp: datetime


@dataclass
class JobPosting:
    """Represents a job opportunity listed on the Redeploy job board."""

    id: int
    title: str
    company: str
    url: str
    description: str


@dataclass
class DashboardMetrics:
    """Aggregate metrics for dashboards and analytics."""

    total_learners: int
    active_courses: int
    accredited_courses: int
    total_revenue: float
    job_postings: int
    certificates_awarded: int
