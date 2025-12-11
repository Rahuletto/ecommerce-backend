FROM python:3.12-slim

RUN useradd -m -u 1000 app
WORKDIR /app

RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

COPY --chown=app:app . .
RUN uv run manage.py collectstatic --noinput

USER app
EXPOSE 8000
CMD ["uv", "run", "gunicorn", "django_project.wsgi:application", "-b", "0.0.0.0:8000"]
