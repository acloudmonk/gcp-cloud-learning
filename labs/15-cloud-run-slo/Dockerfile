FROM python:3.12-slim

WORKDIR /app
COPY projects/cloud-run-service/app.py .
COPY labs/15-cloud-run-slo/slo_app.py .

USER 10001:10001
CMD ["python", "slo_app.py"]
