FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir ".[postgres]"

RUN useradd --create-home app
USER app

# Cloud Run chooses the port and sends it in PORT.
ENV PORT=8080
CMD ["sh", "-c", "exec uvicorn --factory legal_intake_chatbot.main:create_app --host 0.0.0.0 --port $PORT"]
