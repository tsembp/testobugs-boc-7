# Free cloud hosting (Render, Hugging Face Spaces, Fly, Cloud Run, ...): one container, SQLite in /tmp.
# Data is lost when the container restarts; demo data is re-seeded on start.
# The Bank of Cyprus approval does not work here unless the host's address is a redirect URI registered with BoC.
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gateway gateway
COPY mcp_server mcp_server
COPY scripts scripts
ENV ENTOLI_DB_PATH=/tmp/entoli/payments.sqlite3 \
    ENTOLI_ALLOW_REMOTE_UI=1
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn gateway.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
