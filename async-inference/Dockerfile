FROM python:3.11-slim

WORKDIR /app

# Install curl for healthcheck
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY main.py .

# Models will be mounted via docker-compose volume
# Create log directories
RUN mkdir -p /logs/async-detections /logs/zeek-logs

EXPOSE 9008

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9008"]
