FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY twiggy_genie_v1 ./twiggy_genie_v1
RUN useradd --create-home --uid 10001 twiggy
USER twiggy
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/backend
ENV PORT=8000
CMD alembic -c backend/alembic.ini upgrade head && python backend/scripts/seed.py && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
