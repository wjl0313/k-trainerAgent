"""
Model Registry Agent - Registers and validates trained models
"""
from typing import Dict, Any
from datetime import datetime

from .base import BaseAgent, AgentState


class ModelRegistryAgent(BaseAgent):
    """
    Agent responsible for:
    - Registering trained models
    - Running validation tests
    - Generating usage examples
    """
    
    def __init__(self):
        super().__init__("ModelRegistryAgent")
    
    async def execute(self, state: AgentState) -> AgentState:
        """Register trained model"""
        
        job_id = state.data.get("training_job_id")
        project_id = state.project_id
        
        # Mock model registration
        model_info = {
            "model_id": f"lora_{project_id}_{job_id[:8]}",
            "model_name": f"K-Trainer LoRA Model",
            "version": "v1",
            "created_at": datetime.utcnow().isoformat(),
            "trigger_words": self._extract_trigger_words(state),
            "example_prompts": self._generate_example_prompts(state),
            "validation_status": "passed"
        }
        
        # Update state
        state.data.update({
            "model_info": model_info,
            "model_registered": True,
            "workflow_complete": True
        })
        
        self.logger.info(f"Model registered: {model_info['model_id']}")
        
        return state
    
    def _extract_trigger_words(self, state: AgentState) -> list:
        """Extract trigger words from character manifest"""
        manifest = state.data.get("character_manifest", {})
        triggers = []
        
        for char in manifest.get("characters", []):
            if "trigger_word" in char:
                triggers.append(char["trigger_word"])
        
        return triggers
    
    def _generate_example_prompts(self, state: AgentState) -> list:
        """Generate example prompts for the model"""
        triggers = self._extract_trigger_words(state)
        style = state.data.get("style_metadata", {}).get("style_description", "")
        
        examples = []
        for trigger in triggers[:3]:  # Top 3 triggers
            examples.append(f"{trigger}, standing, smiling, {style}")
            examples.append(f"{trigger}, portrait, serious expression, {style}")
        
        return examples
    
    def get_tools(self) -> list:
        return ["model_validator", "prompt_generator"]
    
    async def validate_input(self, state: AgentState) -> bool:
        return bool(state.data.get("training_job_id"))
