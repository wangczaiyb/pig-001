FROM node:22-alpine AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --include=dev
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app/backend
RUN groupadd --system --gid 10001 perdb \
    && useradd --system --uid 10001 --gid perdb --home-dir /app perdb
COPY backend/requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=perdb:perdb backend/ /app/backend/
COPY --from=frontend-build /build/frontend/dist/ /app/frontend/dist/
COPY deploy/render_start.py /app/render_start.py
RUN mkdir -p uploads/imports uploads/backups \
    && chown -R perdb:perdb uploads
EXPOSE 10000
CMD ["python", "-B", "/app/render_start.py"]
