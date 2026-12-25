# TaskWise – Intelligent Student Task & Deadline Manager

A manageable Advanced Python Programming project built with FastAPI, SQLite, Jinja2, HTML, CSS and JavaScript.

## Features
- Add, edit, complete and delete academic tasks.
- Categories: Assignment, Exam, Project, Lab and Other.
- Rule-based priority score using importance and deadline urgency.
- Dashboard for pending, completed and overdue tasks.
- **Smart Workload Distribution:** estimates how many hours of work are available each day and spreads unfinished tasks across the days before their deadlines.
- In-app reminders for tasks due soon or overdue.
- Weekly completion chart.
- SQLite persistence.

## Advanced Python concepts demonstrated
- **OOP:** `Task`, `TaskManager`, `PriorityEngine` and `WorkloadPlanner` classes.
- **Decorators:** operation logging and execution-time measurement.
- **Generators:** `TaskManager.iter_tasks()` yields task records one at a time.
- **Exception handling:** form validation, database errors and invalid dates.
- **List comprehensions:** dashboard filtering and summary calculations.
- **datetime:** deadline and workload calculations.
- **SQLite:** persistent storage.

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract the ZIP.
3. Open Command Prompt in the `TaskWise` folder.
4. Create a virtual environment:
   ```bat
   py -m venv venv
   venv\Scripts\activate
   ```
5. Install packages:
   ```bat
   pip install -r requirements.txt
   ```
6. Start the application:
   ```bat
   uvicorn app.main:app --reload
   ```
7. Open `http://127.0.0.1:8000` in your browser.

The SQLite database `taskwise.db` is created automatically on first run.

## Workload distribution logic
The planner:
1. Selects unfinished tasks with future deadlines.
2. Sorts them by deadline and calculated priority.
3. Uses each task's estimated hours as its workload.
4. Allocates work across available days, respecting the daily study-hour limit.
5. Flags a task when the remaining capacity before its deadline is insufficient.

This is a transparent rule-based planner, not an AI prediction system.

## Project structure
```text
TaskWise/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── services.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── task_form.html
│   │   └── workload.html
│   └── static/
│       ├── style.css
│       └── app.js
├── requirements.txt
└── README.md
```

## Notes
- This is a college-project prototype. It has no user accounts; tasks are stored locally in one database.
- Workload plans are recalculated from the current tasks whenever the workload page is opened.
- The daily study-hour limit can be changed on the Workload page.
