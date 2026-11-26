#!/usr/bin/env python3
"""Command-line To-Do List app using OOP and SQLite."""

import csv
import sqlite3
import sys
from contextlib import closing
from datetime import datetime

DB_FILE = "tasks.db"
PRIORITIES = ("High", "Medium", "Low")


class Task:
    """A single task, plus class methods that persist tasks in SQLite."""

    def __init__(self, title, description="", due_date="", priority="Medium",
                 category="General", completed=False, id=None):
        self.id = id
        self.title = title
        self.description = description
        self.due_date = due_date
        self.priority = priority
        self.category = category
        self.completed = bool(completed)

    def __repr__(self):
        return f"Task(id={self.id}, title={self.title!r}, completed={self.completed})"

    # ---------- database helpers ----------

    @staticmethod
    def _connect():
        return sqlite3.connect(DB_FILE)

    @classmethod
    def create_table(cls):
        with closing(cls._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    due_date    TEXT DEFAULT '',
                    priority    TEXT DEFAULT 'Medium',
                    category    TEXT DEFAULT 'General',
                    completed   INTEGER DEFAULT 0
                )
                """
            )

    def save(self):
        """Insert this task and set its id."""
        with closing(self._connect()) as conn, conn:
            cur = conn.execute(
                "INSERT INTO tasks (title, description, due_date, priority, category, completed) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (self.title, self.description, self.due_date,
                 self.priority, self.category, int(self.completed)),
            )
            self.id = cur.lastrowid
        return self.id

    @classmethod
    def get_all(cls, category=None):
        """Return tasks sorted: pending first, then priority, then due date."""
        query = (
            "SELECT id, title, description, due_date, priority, category, completed "
            "FROM tasks"
        )
        params = []
        if category:
            query += " WHERE LOWER(category) = LOWER(?)"
            params.append(category)
        query += (
            " ORDER BY completed ASC,"
            " CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,"
            " CASE WHEN due_date = '' THEN 1 ELSE 0 END, due_date"
        )
        with closing(cls._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [cls(r[1], r[2], r[3], r[4], r[5], r[6], r[0]) for r in rows]

    @classmethod
    def mark_complete(cls, task_id):
        with closing(cls._connect()) as conn, conn:
            cur = conn.execute("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    @classmethod
    def delete(cls, task_id):
        with closing(cls._connect()) as conn, conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    @classmethod
    def categories(cls):
        with closing(cls._connect()) as conn:
            rows = conn.execute("SELECT DISTINCT category FROM tasks ORDER BY category").fetchall()
        return [r[0] for r in rows]

    @classmethod
    def export_csv(cls, filename, category=None):
        tasks = cls.get_all(category)
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Title", "Description", "Due Date",
                             "Priority", "Category", "Completed"])
            for t in tasks:
                writer.writerow([t.id, t.title, t.description, t.due_date,
                                 t.priority, t.category, "Yes" if t.completed else "No"])
        return len(tasks)


# ---------- CLI helpers ----------

def clip(text, width):
    text = str(text).replace("\n", " ")
    return text if len(text) <= width else text[: width - 3] + "..."


def print_tasks(tasks):
    if not tasks:
        print("\nNo tasks found.")
        return
    headers = ["ID", "Title", "Description", "Due", "Priority", "Category", "Done"]
    widths = [4, 22, 30, 10, 8, 12, 4]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def row(cells):
        return "| " + " | ".join(clip(c, w).ljust(w) for c, w in zip(cells, widths)) + " |"

    print()
    print(line)
    print(row(headers))
    print(line)
    for t in tasks:
        print(row([t.id, t.title, t.description, t.due_date or "-",
                   t.priority, t.category, "Yes" if t.completed else "No"]))
    print(line)
    done = sum(t.completed for t in tasks)
    print(f"{len(tasks)} task(s), {done} completed.")


def ask_int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("Please enter a valid number.")
        return None


def ask_date(prompt):
    while True:
        value = input(prompt).strip()
        if not value:
            return ""
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError:
            print("Use the format YYYY-MM-DD (or leave blank).")


def ask_priority():
    while True:
        value = input("Priority (High/Medium/Low) [Medium]: ").strip().capitalize() or "Medium"
        if value in PRIORITIES:
            return value
        print("Choose High, Medium or Low.")


def add_task():
    title = input("Title: ").strip()
    if not title:
        print("Title cannot be empty.")
        return
    description = input("Description: ").strip()
    due_date = ask_date("Due date (YYYY-MM-DD, optional): ")
    priority = ask_priority()
    category = input("Category [General]: ").strip() or "General"
    task = Task(title, description, due_date, priority, category)
    task.save()
    print(f"Task #{task.id} added.")


def view_tasks():
    cats = Task.categories()
    category = None
    if cats:
        print("Categories:", ", ".join(cats))
        category = input("Filter by category (blank for all): ").strip() or None
    print_tasks(Task.get_all(category))


def complete_task():
    task_id = ask_int("Task ID to mark complete: ")
    if task_id is None:
        return
    print("Task marked complete." if Task.mark_complete(task_id) else "No task with that ID.")


def delete_task():
    task_id = ask_int("Task ID to delete: ")
    if task_id is None:
        return
    print("Task deleted." if Task.delete(task_id) else "No task with that ID.")


def export_tasks():
    filename = input("CSV filename [tasks.csv]: ").strip() or "tasks.csv"
    if not filename.lower().endswith(".csv"):
        filename += ".csv"
    count = Task.export_csv(filename)
    print(f"Exported {count} task(s) to {filename}.")


MENU = """
===== Task Manager =====
1. Add task
2. View tasks
3. Mark task as complete
4. Delete task
5. Export to CSV
6. Exit
"""

ACTIONS = {"1": add_task, "2": view_tasks, "3": complete_task,
           "4": delete_task, "5": export_tasks}


def main():
    Task.create_table()
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "6":
            print("Goodbye!")
            break
        action = ACTIONS.get(choice)
        if action:
            action()
        else:
            print("Invalid option, try again.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
        sys.exit(0)