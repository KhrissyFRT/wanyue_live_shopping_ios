from dataclasses import dataclass, field
from typing import List

@dataclass
class Topic:
    """A high level subject category for organizing courses."""
    name: str
    subtopics: List[str] = field(default_factory=list)

@dataclass
class Course:
    """Represents a single course within the platform."""
    id: int
    title: str
    topic: Topic
    price: float
    accredited: bool = False
    instructor: str = ""

@dataclass
class Wallet:
    """Simple token wallet used for purchasing courses."""
    balance: float = 0.0

    def deposit(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Deposit amount must be positive")
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        self.balance -= amount

@dataclass
class User:
    """A learner or instructor within the platform."""
    id: int
    name: str
    wallet: Wallet = field(default_factory=Wallet)
    enrolled_courses: List[int] = field(default_factory=list)

