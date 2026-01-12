"""
Workflow schemas
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class WorkflowStart(BaseModel):
    """Schema for starting workflow"""
    resume_from_stage: Optional[str] = None
    config_overrides: Dict[str, Any] = {}


class WorkflowStatus(BaseModel):
    """Schema for workflow status"""
    project_id: str
    current_stage: str
    stages_completed: List[str]
    is_running: bool
    progress_percent: Optional[float] = None
    errors: List[Dict[str, str]] = []
    estimated_time_remaining: Optional[int] = None  # seconds
