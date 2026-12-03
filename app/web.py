"""Веб-интерфейс TaskTracker (Flask)."""
from datetime import date

from flask import Flask, redirect, render_template_string, request, url_for

from app.core import VERSION, AuthError, TaskManager, ValidationError

PAGE = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>TaskTracker {{ version }}</title>
<style>
 body{font-family:Segoe UI,Arial,sans-serif;background:#f3f5f9;margin:0;color:#1f2937}
 header{background:#2f5bea;color:#fff;padding:14px 28px;display:flex;justify-content:space-between;align-items:center}
 header b{font-size:20px} main{max-width:820px;margin:24px auto;background:#fff;padding:24px 28px;border-radius:10px;box-shadow:0 2px 10px #0001}
 input,select{padding:8px;border:1px solid #cbd5e1;border-radius:6px;margin:4px 6px 4px 0}
 button{padding:8px 14px;border:0;border-radius:6px;background:#2f5bea;color:#fff;cursor:pointer}
 table{width:100%;border-collapse:collapse;margin-top:14px} td,th{padding:8px;border-bottom:1px solid #e5e7eb;text-align:left}
 .done{color:#16a34a;font-weight:600}.todo{color:#d97706;font-weight:600}
 .err{background:#fee2e2;color:#991b1b;padding:8px 12px;border-radius:6px}
 #toast{display:none;position:fixed;right:24px;bottom:24px;background:#16a34a;color:#fff;padding:12px 18px;border-radius:8px}
 .stats{display:flex;gap:14px;margin:10px 0}.stats div{background:#eef2ff;padding:10px 14px;border-radius:8px}
</style></head><body>
<header><b>TaskTracker v{{ version }}</b><span>{% if user %}{{ user }} · <a style="color:#fff" href="/logout">Выход</a>{% endif %}</span></header>
<main>
{% if error %}<p class="err" id="error">{{ error }}</p>{% endif %}
{% if not user %}
 <h2>Вход / регистрация</h2>
 <form method="post" action="/auth">
  <input name="email" id="email" placeholder="E-mail">
  <input name="password" id="password" type="password" placeholder="Пароль">
  <button name="action" value="login" id="login-btn">Войти</button>
  <button name="action" value="register" id="register-btn">Регистрация</button>
 </form>
{% else %}
 <h2>Мои задачи</h2>
 <div class="stats"><div>Всего: <b id="st-total">{{ stats.total }}</b></div><div>Выполнено: <b>{{ stats.done }}</b></div>
 <div>Прогресс: <b id="st-percent">{{ stats.percent_done }}%</b></div></div>
 <form method="post" action="/add">
  <input name="title" id="title" placeholder="Название задачи">
  <select name="priority" id="priority"><option>low</option><option selected>medium</option><option>high</option><option>critical</option></select>
  <input name="deadline" id="deadline" type="date">
  <button id="add-btn">Добавить</button>
 </form>
 <form method="get" action="/"><input name="q" id="q" value="{{ q }}" placeholder="Поиск"><button id="search-btn">Найти</button></form>
 <table id="tasks"><tr><th>#</th><th>Название</th><th>Приоритет</th><th>Срок</th><th>Статус</th><th></th></tr>
 {% for t in tasks %}<tr class="task-row"><td>{{ t.id }}</td><td class="task-title">{{ t.title }}</td><td>{{ t.priority }}</td>
 <td>{{ t.deadline or "—" }}</td><td class="{{ t.status }}">{{ "выполнена" if t.status=="done" else "в работе" }}</td>
 <td>{% if t.status!="done" %}<a href="/done/{{ t.id }}">✓</a>{% endif %} <a href="/delete/{{ t.id }}">✕</a></td></tr>{% endfor %}
 </table>
{% endif %}
</main>
<div id="toast">{{ toast }}</div>
{% if toast %}<script>
 // уведомление приходит асинхронно (имитация ответа сервера 100–700 мс)
 setTimeout(()=>{document.getElementById('toast').style.display='block'}, 100+Math.random()*600);
</script>{% endif %}
</body></html>"""


def create_app(manager: TaskManager | None = None) -> Flask:
    app = Flask(__name__)
    tm = manager or TaskManager()
    app.config["tm"] = tm

    def render(error=None, toast=None):
        q = request.args.get("q", "")
        tasks = (tm.search_tasks(q) if q else tm.list_tasks()) if tm.current_user else []
        stats = tm.statistics() if tm.current_user else {}
        return render_template_string(PAGE, version=VERSION, user=tm.current_user, tasks=tasks,
                                      stats=stats, q=q, error=error, toast=toast)

    @app.get("/")
    def index():
        return render(toast=request.args.get("toast"))

    @app.post("/auth")
    def auth():
        email, pwd = request.form.get("email", ""), request.form.get("password", "")
        try:
            if request.form.get("action") == "register":
                tm.register(email, pwd)
            tm.login(email, pwd)
        except (AuthError, ValidationError) as e:
            return render(error=str(e)), 400
        return redirect(url_for("index"))

    @app.post("/add")
    def add():
        dl = request.form.get("deadline")
        try:
            tm.create_task(request.form.get("title", ""), priority=request.form.get("priority", "medium"),
                           deadline=date.fromisoformat(dl) if dl else None)
        except (AuthError, ValidationError) as e:
            return render(error=str(e)), 400
        return redirect(url_for("index", toast="Задача добавлена"))

    @app.get("/done/<int:tid>")
    def done(tid):
        tm.complete_task(tid)
        return redirect(url_for("index"))

    @app.get("/delete/<int:tid>")
    def delete(tid):
        tm.delete_task(tid)
        return redirect(url_for("index"))

    @app.get("/logout")
    def logout():
        tm.logout()
        return redirect(url_for("index"))

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
