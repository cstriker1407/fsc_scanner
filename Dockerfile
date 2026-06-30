# ─── FSC Scanner - Single Stage Dockerfile ───────────────────────────────────
# Frontend is pre-built by the build script (npm run build → backend/static/)
# This image contains only the Python runtime + scan tools

FROM python:3.12-slim

# Tsinghua apt mirror (Debian bookworm main - avoids security repo conflicts)
RUN echo "deb http://mirrors.tuna.tsinghua.edu.cn/debian/ bookworm main contrib non-free non-free-firmware" > /etc/apt/sources.list && \
    echo "deb http://mirrors.tuna.tsinghua.edu.cn/debian/ bookworm-updates main contrib non-free non-free-firmware" >> /etc/apt/sources.list && \
    rm -f /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources

RUN apt-get update && apt-get install -y --no-install-recommends \
    cppcheck \
    binwalk \
    binutils \
    file \
    bash \
    curl \
    p7zip-full \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Tsinghua pip mirror
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple && \
    pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn

# Python dependencies
COPY backend/requirements.cfg /tmp/requirements.cfg
RUN pip install --no-cache-dir -r /tmp/requirements.cfg

# Phase 2 tools — install separately so a single failure doesn't block the others
RUN pip install --no-cache-dir flawfinder detect-secrets
RUN pip install --no-cache-dir checksec || true

# Bundled firmwalker script
COPY backend/data/firmwalker.sh /opt/firmwalker/firmwalker.sh
RUN chmod +x /opt/firmwalker/firmwalker.sh

# Copy pre-built frontend static files
COPY backend/static /app/static

# Copy backend application
COPY backend/ /app/

WORKDIR /app

VOLUME ["/data"]
EXPOSE 8080

ENV DATA_DIR=/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
