# scripts/mock_position/Dockerfile
FROM python:3.11-alpine
WORKDIR /app
RUN apk add --no-cache libpq && pip install --no-cache-dir psycopg2-binary
COPY publisher.py /app/publisher.py
CMD ["python", "-u", "publisher.py"]
