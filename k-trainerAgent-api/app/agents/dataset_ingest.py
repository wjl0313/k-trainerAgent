"""
Dataset Ingest Agent - Handles single image upload and initial processing
"""
from pathlib import Path
from typing import Dict, Any
import hashlib
import uuid
from datetime import datetime

from .base import BaseAgent, AgentState
from app.core.config import settings
from app.services.storage import StorageService
from app.services.image import ImageValidator


class DatasetIngestAgent(BaseAgent):
    """
    Agent responsible for:
    - Validating uploaded image
    - Creating project structure
    - Storing raw image
    - Initializing metadata
    """
    
    def __init__(self):
        super().__init__("DatasetIngestAgent")
        self.storage = StorageService()
        self.validator = ImageValidator()
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute dataset ingestion"""
        
        # Get image from state
        image_path = state.data.get("image_path")
        if not image_path:
            state.error = "No image path provided"
            return state
        
        # Validate image
        validation_result = await self.validator.validate(image_path)
        if not validation_result["valid"]:
            state.error = f"Image validation failed: {validation_result['error']}"
            return state
        
        # Generate project ID if not exists
        if not state.project_id:
            state.project_id = self._generate_project_id()
        
        # Create project directory structure
        project_dirs = await self._create_project_structure(state.project_id)
        
        # Generate role ID
        role_id = f"role_{uuid.uuid4().hex[:8]}"
        
        # Store raw image
        raw_image_path = project_dirs["raw"] / f"{role_id}_original.jpg"
        await self.storage.copy_file(image_path, raw_image_path)
        
        # Initialize metadata
        metadata = {
            "project_id": state.project_id,
            "role_id": role_id,
            "raw_image_path": str(raw_image_path),
            "upload_time": datetime.utcnow().isoformat(),
            "image_info": validation_result["info"],
            "project_dirs": {k: str(v) for k, v in project_dirs.items()}
        }
        
        # Update state
        state.data.update({
            "role_id": role_id,
            "raw_image_path": str(raw_image_path),
            "project_dirs": project_dirs,
            "image_info": validation_result["info"]
        })
        state.metadata.update(metadata)
        
        self.logger.info(f"Successfully ingested image for project {state.project_id}, role {role_id}")
        
        return state
    
    def _generate_project_id(self) -> str:
        """Generate unique project ID"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        random_suffix = uuid.uuid4().hex[:6]
        return f"proj_{timestamp}_{random_suffix}"
    
    async def _create_project_structure(self, project_id: str) -> Dict[str, Path]:
        """Create project directory structure"""
        base_path = settings.STORAGE_ROOT / project_id
        
        dirs = {
            "base": base_path,
            "raw": base_path / "raw",
            "preprocessed": base_path / "preprocessed",
            "augmented": base_path / "augmented",
            "labeled": base_path / "labeled",
            "train": base_path / "train",
            "val": base_path / "val",
            "config": base_path / "config",
            "output": base_path / "output"
        }
        
        # Create all directories
        for dir_path in dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Create role-specific subdirectories
        for i in range(1, 11):  # Pre-create for 10 roles
            role_dir = base_path / f"10_Role_{i:03d}"
            role_dir.mkdir(exist_ok=True)
            (role_dir / "augmented").mkdir(exist_ok=True)
        
        self.logger.info(f"Created project structure at {base_path}")
        
        return dirs
    
    def get_tools(self) -> list:
        """Get tools for this agent"""
        return [
            "file_validator",
            "metadata_storage",
            "directory_creator"
        ]
    
    async def validate_input(self, state: AgentState) -> bool:
        """Validate input for this agent"""
        if not state.data.get("image_path"):
            self.logger.error("No image path provided in state")
            return False
        
        image_path = Path(state.data["image_path"])
        if not image_path.exists():
            self.logger.error(f"Image file does not exist: {image_path}")
            return False
        
        return True
