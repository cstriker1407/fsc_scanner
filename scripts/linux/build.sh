#!/bin/bash
set -e

echo "============================================"
echo " FSC Scanner v1.0.7 - Build (Linux/macOS)"
echo "============================================"

IMAGE_NAME="fsc-scanner"
IMAGE_TAG="1.0.7"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

echo "[1/3] Checking Node.js..."
if command -v node &>/dev/null; then
    echo "[2/3] Building Vue3 frontend..."
    cd "${PROJECT_ROOT}/frontend"
    npm install --registry https://registry.npmmirror.com
    npm run build
    cd "${PROJECT_ROOT}"
    echo "      Frontend built to backend/static/"
else
    echo "[WARNING] Node.js not found. Skipping frontend build."
    echo "          Ensure backend/static/ contains pre-built frontend."
fi

echo "[3/3] Building Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"
cd "${PROJECT_ROOT}"
docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" -t "${IMAGE_NAME}:latest" .

echo ""
echo "============================================"
echo " Build complete!"
echo " Image: ${IMAGE_NAME}:${IMAGE_TAG}"
echo " Run:   ./scripts/linux/run.sh"
echo "============================================"
