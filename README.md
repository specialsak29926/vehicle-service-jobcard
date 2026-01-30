# Vehicle Service JobCard

A multi-tenant system that converts service station conversations (Hinglish audio) into standardized job cards using open-source AI.

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Git

### Setup

1. **Clone and navigate to the project:**
   ```bash
   cd vehicle-service-jobcard
   ```

2. **Start all services:**
   ```bash
   # Windows
   scripts\setup.bat

   # Linux/Mac
   chmod +x scripts/setup.sh
   ./scripts/setup.sh
   ```

   Or manually:
   ```bash
   docker-compose up -d
   docker-compose exec backend alembic upgrade head
   ```

3. **Access the services:**
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - MinIO Console: http://localhost:9001 (minioadmin/minioadmin123)

### Development

**View logs:**
```bash
docker-compose logs -f backend
```

**Stop services:**
```bash
docker-compose down
```

**Rebuild after code changes:**
```bash
docker-compose up -d --build backend
```

## Project Structure

```
vehicle-service-jobcard/
├── backend/           # FastAPI backend
│   ├── app/           # Application code
│   │   ├── api/       # API endpoints
│   │   ├── core/      # Core utilities
│   │   ├── models/    # SQLAlchemy models
│   │   ├── schemas/   # Pydantic schemas
│   │   └── services/  # Business logic
│   └── alembic/       # Database migrations
├── ai_pipeline/       # AI processing (RunPod)
├── android/           # Android app
├── docker-compose.yml
└── scripts/           # Setup scripts
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/send-otp` - Send OTP to phone
- `POST /api/v1/auth/verify-otp` - Verify OTP and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token

### Vehicles
- `GET /api/v1/vehicles/search?q=` - Search vehicles
- `POST /api/v1/vehicles` - Create vehicle
- `GET /api/v1/vehicles/{id}` - Get vehicle

### Job Cards
- `POST /api/v1/job-cards` - Create job card (with audio upload)
- `GET /api/v1/job-cards` - List job cards
- `GET /api/v1/job-cards/{id}` - Get job card
- `POST /api/v1/job-cards/{id}/approve` - Approve job card
- `POST /api/v1/job-cards/{id}/reopen` - Reopen job card

### Categories
- `GET /api/v1/categories` - List issue categories

See full API documentation at http://localhost:8000/docs
