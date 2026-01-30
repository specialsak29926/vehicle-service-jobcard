#!/bin/bash

# Vehicle Service JobCard - Setup Script
# Run this script to start all services and run migrations

set -e

echo "==================================="
echo "Vehicle Service JobCard Setup"
echo "==================================="

# Navigate to project root
cd "$(dirname "$0")/.."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker first."
    exit 1
fi

echo ""
echo "Step 1: Starting Docker containers..."
docker-compose up -d

echo ""
echo "Waiting for services to be ready..."
sleep 10

echo ""
echo "Step 2: Running database migrations..."
docker-compose exec -T backend alembic upgrade head

echo ""
echo "==================================="
echo "Setup Complete!"
echo "==================================="
echo ""
echo "Services running at:"
echo "  - Backend API:    http://localhost:8000"
echo "  - API Docs:       http://localhost:8000/docs"
echo "  - MinIO Console:  http://localhost:9001"
echo "    (Username: minioadmin, Password: minioadmin123)"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f"
echo ""
echo "To stop all services:"
echo "  docker-compose down"
echo ""
