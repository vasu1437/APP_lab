
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import init_db
from .services import (
    TaskManager,
    PriorityEngine,
    WorkloadPlanner,
    dashboard_summary,
)

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="TaskWise")

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

templates = Jinja2Templates(directory=BASE_DIR / "templates")

manager = TaskManager()
planner = WorkloadPlanner()

CATEGORIES = ["Assignment", "Exam", "Project", "Lab", "Other"]


@app.on_event("startup")
def startup():
    init_db()


def render_task(task):
    score = PriorityEngine.score(task)

    return {
        "task": task,
        "priority_score": score,
        "priority_label": PriorityEngine.label(score),
    }


def validate_task(title, due_date, importance, estimated_hours, category):
    title = title.strip()

    if not title:
        raise ValueError("Task title is required.")

    parsed_date = date.fromisoformat(due_date)

    if importance not in range(1, 6):
        raise ValueError("Importance must be between 1 and 5.")

    if estimated_hours <= 0 or estimated_hours > 100:
        raise ValueError(
            "Estimated hours must be greater than 0 and no more than 100."
        )

    if category not in CATEGORIES:
        raise ValueError("Please select a valid category.")

    return {
        "title": title,
        "description": "",
        "category": category,
        "due_date": parsed_date,
        "importance": importance,
        "estimated_hours": estimated_hours,
    }


@app.get("/")
def dashboard(request: Request):
    tasks = manager.get_all()
    summary = dashboard_summary(tasks)

    rendered = [render_task(task) for task in tasks]

    notices = []

    for task in tasks:
        if task.id in summary["overdue_ids"]:
            notices.append(f"{task.title} is overdue.")

        elif task.id in summary["upcoming_ids"]:
            notices.append(f"{task.title} is due within 3 days.")

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "tasks": rendered,
            "summary": summary,
            "notices": notices[:5],
            "today": date.today().isoformat(),
        },
    )


@app.get("/tasks/new")
def new_task(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="task_form.html",
        context={
            "request": request,
            "task": None,
            "categories": CATEGORIES,
            "error": None,
        },
    )


@app.post("/tasks/new")
def create_task(
    request: Request,
    title: str = Form(...),
    category: str = Form(...),
    due_date: str = Form(...),
    importance: int = Form(3),
    estimated_hours: float = Form(1),
):
    try:
        data = validate_task(
            title,
            due_date,
            importance,
            estimated_hours,
            category,
        )

        manager.create(data)

        return RedirectResponse("/", status_code=303)

    except (ValueError, TypeError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="task_form.html",
            context={
                "request": request,
                "task": None,
                "categories": CATEGORIES,
                "error": str(exc),
            },
            status_code=400,
        )


@app.get("/tasks/{task_id}/edit")
def edit_task(request: Request, task_id: int):
    task = manager.get_by_id(task_id)

    if not task:
        return RedirectResponse("/", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="task_form.html",
        context={
            "request": request,
            "task": task,
            "categories": CATEGORIES,
            "error": None,
        },
    )


@app.post("/tasks/{task_id}/edit")
def update_task(
    request: Request,
    task_id: int,
    title: str = Form(...),
    category: str = Form(...),
    due_date: str = Form(...),
    importance: int = Form(3),
    estimated_hours: float = Form(1),
):
    try:
        data = validate_task(
            title,
            due_date,
            importance,
            estimated_hours,
            category,
        )

        manager.update(task_id, data)

        return RedirectResponse("/", status_code=303)

    except (ValueError, TypeError) as exc:
        task = manager.get_by_id(task_id)

        return templates.TemplateResponse(
            request=request,
            name="task_form.html",
            context={
                "request": request,
                "task": task,
                "categories": CATEGORIES,
                "error": str(exc),
            },
            status_code=400,
        )


@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: int):
    manager.toggle_complete(task_id)

    return RedirectResponse("/", status_code=303)


@app.post("/tasks/{task_id}/delete")
def delete_task(task_id: int):
    manager.delete(task_id)

    return RedirectResponse("/", status_code=303)


@app.get("/workload")
def workload(request: Request, daily_limit: float = 3):
    tasks = manager.get_all()

    try:
        result = planner.build_plan(
            tasks,
            daily_limit=daily_limit,
        )

        error = None

    except ValueError as exc:
        result = {
            "days": [],
            "warnings": [],
            "total_hours": 0,
            "task_count": 0,
        }

        error = str(exc)

    return templates.TemplateResponse(
        request=request,
        name="workload.html",
        context={
            "request": request,
            "result": result,
            "daily_limit": daily_limit,
            "error": error,
            "today": date.today().isoformat(),
        },
    )


@app.get("/health")
def health():
    return {"status": "ok"}
