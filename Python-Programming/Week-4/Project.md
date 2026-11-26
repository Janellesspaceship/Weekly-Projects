# Task Manager using SQLite and OOP

## Build a To-Do List App with SQLite and Classes

### Goal

Create a command-line-based task manager using OOP principles and store tasks in an SQLite database.

### Instructions

Define a **Task** class with attributes like:

- **id**
- **title**
- **description**
- **due_date**
- **completed**

Use Python's **sqlite3** module to store tasks persistently in a database.

Implement a CLI menu system with the following options:

- Add task
- View tasks
- Mark task as complete
- Delete task
- Exit

### Features to Implement

- Use **CREATE TABLE IF NOT EXISTS** to avoid duplication.

- Use class methods to handle database operations such as insert, update, and delete.

- Format the task list in a readable tabular format.

### Optional Extensions

- Add priorities (**High**, **Medium**, **Low**) and sort tasks by priority.

- Add category filtering.

- Export the task list to a CSV file.