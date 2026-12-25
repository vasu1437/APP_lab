import logging
import time
from datetime import date, timedelta
from functools import wraps

from .database import get_connection
from .models import Task

logging.basicConfig(
    filename="taskwise.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def log_action(function):
    """Decorator: records important service operations."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        logging.info("Action started: %s", function.__name__)
        try:
            return function(*args, **kwargs)
        except Exception:
            logging.exception("Action failed: %s", function.__name__)
            raise
    return wrapper


def measure_execution(function):
    """Decorator: measures the time taken by a function."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = function(*args, **kwargs)
        elapsed = time.perf_counter() - start
        logging.info("%s completed in %.6f seconds", function.__name__, elapsed)
        return result
    return wrapper


class PriorityEngine:
    """Transparent rule-based task priority calculator."""

    @staticmethod
    def score(task, today=None):
        today = today or date.today()
        days_left = (task.due_date - today).days
        urgency = 5 if days_left <= 1 else 4 if days_left <= 3 else 3 if days_left <= 7 else 2 if days_left <= 14 else 1
        return task.importance * 2 + urgency

    @staticmethod
    def label(score):
        if score >= 13:
            return "Critical"
        if score >= 10:
            return "High"
        if score >= 7:
            return "Medium"
        return "Low"


class TaskManager:
    """Owns task CRUD and returns Task objects."""

    def _to_task(self, row):
        return Task(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            category=row["category"],
            due_date=date.fromisoformat(row["due_date"]),
            importance=row["importance"],
            estimated_hours=row["estimated_hours"],
            completed=bool(row["completed"]),
            created_at=row["created_at"],
        )

    def iter_tasks(self, include_completed=True):
        """Generator: yields tasks one at a time from the database result."""
        with get_connection() as conn:
            query = "SELECT * FROM tasks"
            if not include_completed:
                query += " WHERE completed = 0"
            query += " ORDER BY due_date ASC"
            rows = conn.execute(query).fetchall()
        for row in rows:
            yield self._to_task(row)

    def get_all(self):
        return list(self.iter_tasks())

    def get_by_id(self, task_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._to_task(row) if row else None

    @log_action
    def create(self, data):
        with get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO tasks
                (title, description, category, due_date, importance, estimated_hours, completed, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
                (
                    data["title"], data["description"], data["category"], data["due_date"].isoformat(),
                    data["importance"], data["estimated_hours"], date.today().isoformat(),
                ),
            )
            conn.commit()
            return cursor.lastrowid

    @log_action
    def update(self, task_id, data):
        with get_connection() as conn:
            conn.execute(
                """UPDATE tasks SET title=?, description=?, category=?, due_date=?,
                importance=?, estimated_hours=? WHERE id=?""",
                (
                    data["title"], data["description"], data["category"], data["due_date"].isoformat(),
                    data["importance"], data["estimated_hours"], task_id,
                ),
            )
            conn.commit()

    @log_action
    def toggle_complete(self, task_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE tasks SET completed = CASE completed WHEN 0 THEN 1 ELSE 0 END WHERE id = ?",
                (task_id,),
            )
            conn.commit()

    @log_action
    def delete(self, task_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()


class WorkloadPlanner:
    """Spreads estimated task hours over available days before each deadline."""

    @measure_execution
    def build_plan(self, tasks, daily_limit=3, today=None):
        today = today or date.today()
        if daily_limit <= 0:
            raise ValueError("Daily study-hour limit must be greater than zero.")

        pending = [
            task for task in tasks
            if not task.completed and task.due_date >= today
        ]
        pending.sort(key=lambda task: (task.due_date, -PriorityEngine.score(task, today)))

        plan = {}
        remaining_capacity = {}
        warnings = []

        for task in pending:
            days_available = (task.due_date - today).days + 1
            hours_left = float(task.estimated_hours)
            allocated = 0.0

            for offset in range(days_available):
                day = today + timedelta(days=offset)
                key = day.isoformat()
                if key not in remaining_capacity:
                    remaining_capacity[key] = float(daily_limit)
                free = remaining_capacity[key]
                if free <= 0:
                    continue
                amount = min(free, hours_left)
                if amount > 0:
                    plan.setdefault(key, []).append({
                        "task_id": task.id,
                        "title": task.title,
                        "hours": round(amount, 2),
                    })
                    remaining_capacity[key] -= amount
                    hours_left -= amount
                    allocated += amount
                if hours_left <= 0:
                    break

            if hours_left > 0:
                warnings.append({
                    "task": task.title,
                    "unplanned_hours": round(hours_left, 2),
                    "message": "Not enough free study time before this deadline.",
                })

        return {
            "days": [
                {"date": day, "items": items, "total": round(sum(item["hours"] for item in items), 2),
                 "capacity": daily_limit}
                for day, items in sorted(plan.items())
            ],
            "warnings": warnings,
            "total_hours": round(sum(task.estimated_hours for task in pending), 2),
            "task_count": len(pending),
        }


def dashboard_summary(tasks):
    today = date.today()
    pending = [task for task in tasks if not task.completed]
    completed = [task for task in tasks if task.completed]
    overdue = [task for task in pending if task.due_date < today]
    upcoming = [task for task in pending if 0 <= (task.due_date - today).days <= 3]
    return {
        "pending_count": len(pending),
        "completed_count": len(completed),
        "overdue_count": len(overdue),
        "upcoming_count": len(upcoming),
        "overdue_ids": {task.id for task in overdue},
        "upcoming_ids": {task.id for task in upcoming},
    }
