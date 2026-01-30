from fastapi import APIRouter

from app.api.v1 import auth, health, categories, vehicles, job_cards, conversation, options, jobcard_levels

api_router = APIRouter()

# Include all route modules
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories"])
api_router.include_router(vehicles.router)
api_router.include_router(job_cards.router)
api_router.include_router(conversation.router)
api_router.include_router(options.router, prefix="/options", tags=["Service Options"])
api_router.include_router(jobcard_levels.router)  # 3-tier job card level APIs

# TODO: Add these routers as they are implemented
# api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenants"])
# api_router.include_router(export.router, prefix="/export", tags=["Export"])
