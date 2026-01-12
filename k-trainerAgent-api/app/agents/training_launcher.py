"""
Training Launcher Agent - Launches and monitors training jobs
"""
from typing import Dict, Any
import uuid

from .base import BaseAgent, AgentState
from app.services.training import TrainingService


class TrainingLauncherAgent(BaseAgent):
    """
    Agent responsible for:
    - Launching training jobs
    - Monitoring training progress
    - Handling training errors
    """
    
    def __init__(self):
        super().__init__("TrainingLauncherAgent")
        self.training_service = TrainingService()
    
    async def execute(self, state: AgentState) -> AgentState:
        """Launch training job"""
        
        config_path = state.data.get("training_config_path")
        
        # Launch training
        job_id = str(uuid.uuid4())
        
        # In production, this would call actual training API
        # For now, mock the response
        training_result = {
            "job_id": job_id,
            "status": "running",
            "logs_path": f"/logs/{job_id}.log",
            "checkpoint_dir": f"/checkpoints/{job_id}"
        }
        
        # Update state
        state.data.update({
            "training_job_id": job_id,
            "training_status": "launched",
            "training_result": training_result
        })
        
        self.logger.info(f"Training launched with job ID: {job_id}")
        
        return state
    
    def get_tools(self) -> list:
        return ["training_api", "job_monitor"]
    
    async def validate_input(self, state: AgentState) -> bool:
        return bool(state.data.get("training_config_path"))
