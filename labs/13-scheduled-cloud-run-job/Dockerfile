FROM python:3.12-slim

WORKDIR /app
COPY worker.py .

USER 10001:10001
CMD ["python", "worker.py"]
