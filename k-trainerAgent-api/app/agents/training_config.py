"""
Training Config Generator Agent - Generates LoRA training configuration
"""
from pathlib import Path
from typing import Dict, Any
import json

from .base import BaseAgent, AgentState


class TrainingConfigAgent(BaseAgent):
    """
    Agent responsible for:
    - Analyzing dataset statistics
    - Generating optimal training parameters
    - Creating training configuration file
    """
    
    def __init__(self):
        super().__init__("TrainingConfigAgent")
    
    async def execute(self, state: AgentState) -> AgentState:
        """Generate training configuration"""
        
        dataset_metadata = state.data.get("dataset_metadata", {})
        project_dirs = state.data.get("project_dirs")
        
        # Generate config based on dataset size
        config = self._generate_config(dataset_metadata, project_dirs)
        
        # Save config
        config_path = Path(project_dirs["config"]) / "training_config.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Update state
        state.data.update({
            "training_config": config,
            "training_config_path": str(config_path)
        })
        
        self.logger.info(f"Training config generated: {config_path}")
        
        return state
    
    def _generate_config(self, dataset_meta: Dict, project_dirs: Dict) -> Dict:
        """Generate training configuration based on dataset"""
        
        num_images = dataset_meta.get("train_count", 100)
        
        # Adaptive hyperparameters based on dataset size
        if num_images < 20:
            epochs = 30
            rank = 4
            learning_rate = 1e-4
        elif num_images < 100:
            epochs = 20
            rank = 8
            learning_rate = 5e-5
        else:
            epochs = 10
            rank = 16
            learning_rate = 2e-5
        
        config = {
            "model": {
                "base_model": "stabilityai/stable-diffusion-xl-base-1.0",
                "lora_rank": rank,
                "lora_alpha": rank * 2,
                "target_modules": ["to_q", "to_v", "to_k", "to_out.0"]
            },
            "training": {
                "num_epochs": epochs,
                "batch_size": 1,
                "gradient_accumulation_steps": 4,
                "learning_rate": learning_rate,
                "warmup_steps": 100,
                "save_steps": 500,
                "logging_steps": 10
            },
            "dataset": {
                "train_dir": str(Path(project_dirs["train"]) / "images"),
                "val_dir": str(Path(project_dirs["val"]) / "images"),
                "resolution": 1024,
                "center_crop": True,
                "random_flip": True
            },
            "output": {
                "output_dir": str(project_dirs["output"]),
                "save_model": True,
                "save_optimizer": False
            }
        }
        
        return config
    
    def get_tools(self) -> list:
        return ["config_generator", "hyperparameter_optimizer"]
    
    async def validate_input(self, state: AgentState) -> bool:
        return bool(state.data.get("dataset_metadata"))
