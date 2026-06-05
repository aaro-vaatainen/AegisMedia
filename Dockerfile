FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY aegismedia ./aegismedia
COPY config ./config

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["uvicorn", "aegismedia.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
