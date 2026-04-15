from fastapi import APIRouter

from app.api.v1 import businesses, health, leads, team, templates

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(leads.router, tags=["leads"])
api_router.include_router(templates.router, tags=["templates"])
api_router.include_router(team.router, tags=["team"])
api_router.include_router(businesses.router, tags=["businesses"])
