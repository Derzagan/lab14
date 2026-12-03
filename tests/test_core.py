"""Модульные тесты (Unit Tests) бизнес-логики TaskTracker."""
import json
from datetime import date
from pathlib import Path

import pytest

from app.core import (AuthError, TaskManager, ValidationError, validate_email,
                      validate_password)

DATA = json.loads((Path(__file__).parent / "test_data.json").read_text(encoding="utf-8"))


@pytest.fixture
def tm():
    m = TaskManager()
    u = DATA["valid_user"]
    m.register(u["email"], u["password"])
    m.login(u["email"], u["password"])
    return m


@pytest.fixture
def tm_tasks(tm):
    for t in DATA["tasks"]:
        tm.create_task(t["title"], priority=t["priority"],
                       deadline=date.fromisoformat(t["deadline"]) if t["deadline"] else None)
    return tm


# --- пользователи -----------------------------------------------------------
def test_register_and_login(tm):
    assert tm.current_user == DATA["valid_user"]["email"]


def test_login_wrong_password():
    m = TaskManager()
    m.register("a@b.kz", "Qwerty123")
    with pytest.raises(AuthError):
        m.login("a@b.kz", "Wrong1234")


def test_register_duplicate(tm):
    with pytest.raises(ValidationError):
        tm.register(DATA["valid_user"]["email"], "Qwerty123")


def test_register_weak_password():
    with pytest.raises(ValidationError):
        TaskManager().register("a@b.kz", "123")


def test_logout_requires_login(tm):
    tm.logout()
    with pytest.raises(AuthError):
        tm.list_tasks()


@pytest.mark.parametrize("email", DATA["invalid_emails"])
def test_invalid_email(email):
    assert validate_email(email) is False


def test_valid_email():
    assert validate_email("student@college.kz") is True


def test_password_rules():
    assert not any(validate_password(p) for p in DATA["weak_passwords"])
    assert all(validate_password(p) for p in DATA["strong_passwords"])


# --- задачи -----------------------------------------------------------------
def test_create_task_trims_title(tm):
    t = tm.create_task("  Сдать практику  ", priority="high")
    assert (t.title, t.status, t.priority) == ("Сдать практику", "todo", "high")


@pytest.mark.parametrize("title,priority", [("   ", "low"), ("Задача", "urgent")])
def test_create_task_invalid(tm, title, priority):
    with pytest.raises(ValidationError):
        tm.create_task(title, priority=priority)


def test_edit_task(tm_tasks):
    t = tm_tasks.edit_task(1, title="Новое название", description="описание")
    assert (t.title, t.description) == ("Новое название", "описание")
    with pytest.raises(ValidationError):
        tm_tasks.edit_task(1, title=" ")


def test_delete_task(tm_tasks):
    tm_tasks.delete_task(2)
    assert 2 not in [t.id for t in tm_tasks.list_tasks()]
    with pytest.raises(KeyError):
        tm_tasks.delete_task(2)


def test_complete_and_statistics(tm_tasks):
    tm_tasks.complete_task(1)
    assert tm_tasks.statistics() == {"total": 4, "done": 1, "todo": 3, "percent_done": 30.0}


def test_statistics_empty(tm):
    assert tm.statistics()["percent_done"] == 0.0


def test_search_case_insensitive(tm_tasks):
    assert [t.id for t in tm_tasks.search_tasks("ОТЧЁТ")] == [1, 3]


def test_search_by_tag(tm_tasks):
    tm_tasks.add_tag(2, "Дом")
    tm_tasks.add_tag(2, "дом")
    assert tm_tasks.list_tasks()[1].tags == ["дом"]
    assert [t.id for t in tm_tasks.search_tasks("ДОМ")] == [2]


def test_filters(tm_tasks):
    tm_tasks.complete_task(4)
    assert [t.id for t in tm_tasks.filter_by_status("done")] == [4]
    assert [t.id for t in tm_tasks.filter_by_priority("medium")] == [3, 4]


def test_set_priority_and_deadline(tm_tasks):
    assert tm_tasks.set_priority(2, "critical").priority == "critical"
    with pytest.raises(ValidationError):
        tm_tasks.set_priority(2, "urgent")
    assert tm_tasks.set_deadline(4, date(2026, 12, 31)).deadline == date(2026, 12, 31)


def test_sort_by_deadline(tm_tasks):
    assert [t.id for t in tm_tasks.sort_by_deadline()] == [1, 3, 2, 4]


def test_overdue(tm_tasks):
    today = date.fromisoformat(DATA["today"])
    assert [t.id for t in tm_tasks.overdue_tasks(today)] == [1]


def test_export_csv(tm_tasks):
    lines = tm_tasks.export_csv().splitlines()
    assert lines[0] == "id,title,priority,status,deadline,tags"
    assert len(lines) == 5


def test_foreign_task_not_accessible(tm_tasks):
    other = tm_tasks
    other.logout()
    other.register("other@mail.kz", "Qwerty123")
    other.login("other@mail.kz", "Qwerty123")
    with pytest.raises(KeyError):
        other.complete_task(1)
