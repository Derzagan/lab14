"""Тесты веб-интерфейса через тестовый клиент Flask."""
import pytest

from app.web import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def login(client):
    return client.post("/auth", data={"email": "student@college.kz", "password": "Qwerty123",
                                      "action": "register"}, follow_redirects=True)


def test_index_page(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Вход / регистрация" in r.get_data(as_text=True)


def test_register_bad_email(client):
    r = client.post("/auth", data={"email": "user@", "password": "Qwerty123", "action": "register"})
    assert r.status_code == 400


def test_add_complete_delete_task(client):
    login(client)
    r = client.post("/add", data={"title": "Задача CI", "priority": "high",
                                  "deadline": "2026-12-10"}, follow_redirects=True)
    assert "Задача CI" in r.get_data(as_text=True)
    assert "выполнена" in client.get("/done/1", follow_redirects=True).get_data(as_text=True)
    assert "Задача CI" not in client.get("/delete/1", follow_redirects=True).get_data(as_text=True)


def test_add_empty_title(client):
    login(client)
    assert client.post("/add", data={"title": ""}).status_code == 400


def test_search_and_logout(client):
    login(client)
    client.post("/add", data={"title": "Отчёт по CI"})
    assert "Отчёт по CI" in client.get("/?q=отчёт").get_data(as_text=True)
    r = client.get("/logout", follow_redirects=True)
    assert "Вход / регистрация" in r.get_data(as_text=True)
