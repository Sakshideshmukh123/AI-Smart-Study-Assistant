# The website and the API in one service. See DEPLOY.md.
FROM node:22-slim AS website
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/matplotlib WEBSITE_DIR=/app/website UPLOAD_DIR=/app/uploads PORT=8000
WORKDIR /app
COPY backend/requirements.txt backend/requirements-deploy.txt backend/
RUN pip install --no-cache-dir -r backend/requirements-deploy.txt
COPY alembic.ini ./
COPY backend/ backend/
COPY services/ services/
COPY --from=website /site/dist website/
RUN useradd --create-home app && mkdir -p uploads && chown app uploads
USER app
EXPOSE 8000
# The tables are updated first. If that fails, the old version keeps running.
CMD ["sh", "-c", "python -m alembic upgrade head && exec python -m uvicorn backend.app.main:create_app --factory --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
