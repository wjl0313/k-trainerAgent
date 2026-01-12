"""
Project schemas
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class ProjectCreate(BaseModel):
    """Schema for creating a new project"""
    name: str
    description: Optional[str] = None
    image_path: str


class ProjectResponse(BaseModel):
    """Schema for project response"""
    project_id: str
    name: str
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Dict[str, Any] = {}


class ProjectList(BaseModel):
    """Schema for project list response"""
    projects: List[ProjectResponse]
    total: int
    skip: int
    limit: int
