from fastapi import APIRouter

from app.api.routes.storyboard import router as storyboard_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(storyboard_router)
