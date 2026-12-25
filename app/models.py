from dataclasses import dataclass
from datetime import date


@dataclass
class Task:
    id: int
    title: str
    description: str
    category: str
    due_date: date
    importance: int
    estimated_hours: float
    completed: bool
    created_at: str
