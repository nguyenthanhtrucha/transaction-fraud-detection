FROM python:3.12-slim

# Build context is the repo root (docker-compose.yml). The image mirrors the repo
# layout: the API in /app/apps/api and the database component in /app/database.
WORKDIR /app/apps/api
ENV PYTHONPATH=/app:/app/apps/api

COPY apps/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/api/ .
COPY database/ /app/database/

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
