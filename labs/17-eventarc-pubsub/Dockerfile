FROM python:3.12-slim

WORKDIR /app
COPY event_handler.py .

USER 10001:10001
CMD ["python", "event_handler.py"]
