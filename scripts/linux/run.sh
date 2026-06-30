#!/bin/bash
set -e

echo "============================================"
echo " FSC Scanner - Start Container (Linux)"
echo "============================================"

IMAGE_NAME="fsc-scanner"
IMAGE_TAG="${IMAGE_TAG:-1.0.6}"
CONTAINER_NAME="fsc-scanner"
PORT="${PORT:-8080}"
DATA_DIR="${DATA_DIR:-$(pwd)/data}"

mkdir -p "$DATA_DIR"

docker stop "$CONTAINER_NAME" 2>/dev/null || true
docker rm   "$CONTAINER_NAME" 2>/dev/null || true

echo "Starting FSC Scanner..."
docker run -d \
  --name "$CONTAINER_NAME" \
  -p "${PORT}:8080" \
  -v "${DATA_DIR}:/data" \
  --restart unless-stopped \
  "${IMAGE_NAME}:${IMAGE_TAG}"

echo ""
echo "============================================"
echo " FSC Scanner is running!"
echo " Open: http://localhost:${PORT}"
echo "============================================"
echo ""
echo "Useful commands:"
echo "  View logs:   docker logs -f ${CONTAINER_NAME}"
echo "  Stop:        docker stop ${CONTAINER_NAME}"
echo "  Restart:     docker restart ${CONTAINER_NAME}"
echo ""
echo "Environment overrides:"
echo "  PORT=9090 ./scripts/linux/run.sh"
echo "  DATA_DIR=/opt/fsc-data ./scripts/linux/run.sh"
echo "  IMAGE_TAG=latest ./scripts/linux/run.sh"
