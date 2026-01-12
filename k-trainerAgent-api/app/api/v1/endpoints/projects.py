"""
Project management endpoints
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional
from pathlib import Path
import uuid
import aiofiles

from app.agents.orchestrator import OrchestratorAgent
from app.agents.base import AgentState
from app.core.config import settings
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectList

router = APIRouter()


@router.post("/create", response_model=ProjectResponse)
async def create_project(
    file: UploadFile = File(...),
    project_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None)
):
    """
    Create a new training project by uploading a reference image
    """
    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image")
    
    # Save uploaded file
    temp_path = settings.TEMP_DIR / f"{uuid.uuid4()}_{file.filename}"
    
    async with aiofiles.open(temp_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Initialize orchestrator
    orchestrator = OrchestratorAgent()
    
    # Create initial state
    initial_state = AgentState(
        project_id="",  # Will be generated
        data={
            "image_path": str(temp_path),
            "project_name": project_name or "Untitled Project",
            "description": description or ""
        }
    )
    
    # Start workflow
    result = await orchestrator.execute(initial_state)
    
    return ProjectResponse(
        project_id=result.project_id,
        name=project_name or "Untitled Project",
        status=result.status,
        created_at=result.metadata.get("created_at"),
        metadata=result.metadata
    )


@router.get("/list", response_model=ProjectList)
async def list_projects(
    skip: int = 0,
    limit: int = 10
):
    """
    List all projects
    """
    # TODO: Implement database query
    # For now, return mock data
    return ProjectList(
        projects=[],
        total=0,
        skip=skip,
        limit=limit
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str):
    """
    Get project details
    """
    orchestrator = OrchestratorAgent()
    status = await orchestrator.get_workflow_status(project_id)
    
    if status["current_stage"] == "not_found":
        raise HTTPException(404, f"Project {project_id} not found")
    
    return ProjectResponse(
        project_id=project_id,
        name="Project",
        status=status["current_stage"],
        metadata=status
    )


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """
    Delete a project
    """
    # TODO: Implement project deletion
    return {"message": f"Project {project_id} deleted"}
