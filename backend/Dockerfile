FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt && useradd --create-home rival && mkdir /storage && chown rival /storage
COPY backend/app /app/backend/app
COPY data/demo /app/data/demo
USER rival
ENV DATABASE_URL=sqlite:////storage/rivalmind.db
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]
