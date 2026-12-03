"""TaskTracker — простое приложение «Менеджер задач».

Версия 1.2: исправлен поиск (регистронезависимый). Версия 1.1: исправлена проверка e-mail, добавлен приоритет critical
и поиск по тегам. Содержит 20 основных функций (F01–F20), которые
проверяются регрессионным набором тестов.
"""
import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import date

VERSION = "1.2"
PRIORITIES = ("low", "medium", "high", "critical")
STATUSES = ("todo", "done")


@dataclass
class Task:
    id: int
    owner: str
    title: str
    description: str = ""
    priority: str = "medium"
    status: str = "todo"
    deadline: date | None = None
    tags: list[str] = field(default_factory=list)


class AuthError(Exception):
    pass


class ValidationError(Exception):
    pass


# F18 — проверка e-mail
def validate_email(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$", email or ""))


# F19 — проверка надёжности пароля (не короче 8 символов, есть цифра и буква)
def validate_password(password: str) -> bool:
    password = password or ""
    return (len(password) >= 8 and any(c.isdigit() for c in password)
            and any(c.isalpha() for c in password))


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


class TaskManager:
    def __init__(self):
        self.users: dict[str, str] = {}
        self.tasks: dict[int, Task] = {}
        self.current_user: str | None = None
        self._next_id = 1

    # F01 — регистрация пользователя
    def register(self, email: str, password: str) -> None:
        if not validate_email(email):
            raise ValidationError("Некорректный e-mail")
        if not validate_password(password):
            raise ValidationError("Слабый пароль")
        if email in self.users:
            raise ValidationError("Пользователь уже существует")
        self.users[email] = _hash(password)

    # F02 — вход в систему
    def login(self, email: str, password: str) -> None:
        if self.users.get(email) != _hash(password):
            raise AuthError("Неверный логин или пароль")
        self.current_user = email

    # F03 — выход из системы
    def logout(self) -> None:
        self.current_user = None

    def _require_user(self) -> str:
        if not self.current_user:
            raise AuthError("Требуется вход в систему")
        return self.current_user

    def _get(self, task_id: int) -> Task:
        user = self._require_user()
        task = self.tasks.get(task_id)
        if not task or task.owner != user:
            raise KeyError(f"Задача {task_id} не найдена")
        return task

    # F04 — создание задачи
    def create_task(self, title: str, description: str = "", priority: str = "medium",
                    deadline: date | None = None) -> Task:
        user = self._require_user()
        if not title or not title.strip():
            raise ValidationError("Название задачи обязательно")
        if priority not in PRIORITIES:
            raise ValidationError("Неизвестный приоритет")
        task = Task(self._next_id, user, title.strip(), description, priority, "todo", deadline)
        self.tasks[task.id] = task
        self._next_id += 1
        return task

    # F05 — редактирование задачи
    def edit_task(self, task_id: int, title: str | None = None, description: str | None = None) -> Task:
        task = self._get(task_id)
        if title is not None:
            if not title.strip():
                raise ValidationError("Название задачи обязательно")
            task.title = title.strip()
        if description is not None:
            task.description = description
        return task

    # F06 — удаление задачи
    def delete_task(self, task_id: int) -> None:
        self._get(task_id)
        del self.tasks[task_id]

    # F07 — отметка о выполнении
    def complete_task(self, task_id: int) -> Task:
        task = self._get(task_id)
        task.status = "done"
        return task

    # F08 — список задач пользователя
    def list_tasks(self) -> list[Task]:
        user = self._require_user()
        return [t for t in self.tasks.values() if t.owner == user]

    # F09 — поиск задач по названию и тегам
    def search_tasks(self, query: str) -> list[Task]:
        q = (query or "").strip().lower()
        return [t for t in self.list_tasks() if q in t.title.lower() or q in t.tags]

    # F10 — фильтр по статусу
    def filter_by_status(self, status: str) -> list[Task]:
        return [t for t in self.list_tasks() if t.status == status]

    # F11 — фильтр по приоритету
    def filter_by_priority(self, priority: str) -> list[Task]:
        return [t for t in self.list_tasks() if t.priority == priority]

    # F12 — сортировка по сроку (задачи без срока — в конце)
    def sort_by_deadline(self) -> list[Task]:
        return sorted(self.list_tasks(), key=lambda t: (t.deadline is None, t.deadline or date.max))

    # F13 — изменение приоритета
    def set_priority(self, task_id: int, priority: str) -> Task:
        if priority not in PRIORITIES:
            raise ValidationError("Неизвестный приоритет")
        task = self._get(task_id)
        task.priority = priority
        return task

    # F14 — установка срока выполнения
    def set_deadline(self, task_id: int, deadline: date) -> Task:
        task = self._get(task_id)
        task.deadline = deadline
        return task

    # F15 — добавление тега
    def add_tag(self, task_id: int, tag: str) -> Task:
        task = self._get(task_id)
        tag = tag.strip().lower()
        if tag and tag not in task.tags:
            task.tags.append(tag)
        return task

    # F16 — статистика (процент выполненных задач)
    def statistics(self) -> dict:
        tasks = self.list_tasks()
        done = sum(1 for t in tasks if t.status == "done")
        total = len(tasks)
        return {"total": total, "done": done, "todo": total - done,
                "percent_done": round(done * 100 / total, 1) if total else 0.0}

    # F17 — экспорт задач в CSV
    def export_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["id", "title", "priority", "status", "deadline", "tags"])
        for t in self.list_tasks():
            writer.writerow([t.id, t.title, t.priority, t.status,
                             t.deadline.isoformat() if t.deadline else "", ";".join(t.tags)])
        return buf.getvalue()

    # F20 — просроченные задачи
    def overdue_tasks(self, today: date | None = None) -> list[Task]:
        today = today or date.today()
        return [t for t in self.list_tasks()
                if t.status != "done" and t.deadline and t.deadline < today]
