FROM python:3.12-slim

WORKDIR /app
COPY ddns.py /app/ddns.py

CMD ["python", "/app/ddns.py"]
