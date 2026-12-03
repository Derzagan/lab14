# TaskTracker — CI/CD и непрерывное тестирование

![CI/CD](../../actions/workflows/ci.yml/badge.svg)

Учебный проект (практическая работа №14). Конвейер GitHub Actions:
**Git → Build → Test → Analysis → Quality Gate → Deploy**.

```bash
pip install -r requirements.txt
pytest --cov=app          # тесты и покрытие
flake8 app tests          # статический анализ
pylint app
python -m app.web         # запуск приложения на http://127.0.0.1:5000
```

Quality Gate: все тесты пройдены, покрытие ≥ 80 %, flake8 — 0 замечаний, pylint ≥ 8.0.
