FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 slotly \
    && mkdir -p /app/data /app/logs \
    && chown slotly /app/data /app/logs
COPY bot/ bot/
USER slotly
CMD ["python", "-m", "bot"]
