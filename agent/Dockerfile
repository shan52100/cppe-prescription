FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The agent connects to LiveKit Cloud — no ports to expose
CMD ["python", "agent.py", "start"]
