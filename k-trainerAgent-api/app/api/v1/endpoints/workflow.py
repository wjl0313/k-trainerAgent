"""
Workflow control endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from app.agents.orchestrator import OrchestratorAgent
from app.schemas.workflow import WorkflowStart, WorkflowStatus

router = APIRouter()


@router.post("/start/{project_id}", response_model=WorkflowStatus)
async def start_workflow(
    project_id: str,
    config: WorkflowStart = None
):
    """
    Start or resume workflow for a project
    """
    orchestrator = OrchestratorAgent()
    
    # Check if project exists
    status = await orchestrator.get_workflow_status(project_id)
    if status["current_stage"] == "not_found":
        raise HTTPException(404, f"Project {project_id} not found")
    
    # TODO: Resume workflow from current stage
    
    return WorkflowStatus(
        project_id=project_id,
        current_stage=status["current_stage"],
        stages_completed=status["stages_completed"],
        is_running=True,
        errors=status["errors"]
    )


@router.post("/pause/{project_id}")
async def pause_workflow(project_id: str):
    """
    Pause workflow execution
    """
    # TODO: Implement workflow pausing
    return {"message": f"Workflow paused for project {project_id}"}


@router.post("/retry/{project_id}")
async def retry_failed_stage(project_id: str):
    """
    Retry failed workflow stage
    """
    orchestrator = OrchestratorAgent()
    status = await orchestrator.get_workflow_status(project_id)
    
    if not status["errors"]:
        raise HTTPException(400, "No errors to retry")
    
    # TODO: Implement retry logic
    
    return {"message": f"Retrying failed stage for project {project_id}"}


@router.get("/status/{project_id}", response_model=WorkflowStatus)
async def get_workflow_status(project_id: str):
    """
    Get current workflow status
    """
    orchestrator = OrchestratorAgent()
    status = await orchestrator.get_workflow_status(project_id)
    
    if status["current_stage"] == "not_found":
        raise HTTPException(404, f"Project {project_id} not found")
    
    return WorkflowStatus(
        project_id=project_id,
        current_stage=status["current_stage"],
        stages_completed=status["stages_completed"],
        is_running=False,  # TODO: Check actual running status
        errors=status["errors"]
    )
