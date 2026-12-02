FROM python:3.12-slim

WORKDIR /app
COPY labs/19-firestore-idempotency/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY labs/17-eventarc-pubsub/event_handler.py .
COPY labs/19-firestore-idempotency/idempotent_handler.py .

USER 10001:10001
CMD ["python", "idempotent_handler.py"]
