"""
Main API router
"""
from fastapi import APIRouter

from .endpoints import projects, workflow, status, chat, workflow_execution, intent, training

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(
    projects.router,
    prefix="/projects",
    tags=["projects"]
)

api_router.include_router(
    workflow.router,
    prefix="/workflow",
    tags=["workflow"]
)

api_router.include_router(
    status.router,
    prefix="/status",
    tags=["status"]
)

api_router.include_router(
    chat.router,
    prefix="",
    tags=["chat"]
)

api_router.include_router(
    workflow_execution.router,
    prefix="",
    tags=["workflow-execution"]
)

api_router.include_router(
    intent.router,
    prefix="/intent",
    tags=["intent-analysis"]
)

api_router.include_router(
    training.router,
    prefix="/training",
    tags=["training"]
)
