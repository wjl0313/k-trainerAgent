"""
Dataset Curation Agent - Handles train/val split and data organization
"""
from pathlib import Path
from typing import Dict, Any, List
import json
import random
import shutil

from .base import BaseAgent, AgentState


class DatasetCurationAgent(BaseAgent):
    """
    Agent responsible for:
    - Filtering low-quality samples
    - Creating train/val split
    - Organizing final dataset structure
    - Generating dataset statistics
    """
    
    def __init__(self):
        super().__init__("DatasetCurationAgent")
        self.train_ratio = 0.9  # 90% train, 10% val
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute dataset curation"""
        
        labeled_images = state.data.get("labeled_images", [])
        project_dirs = state.data.get("project_dirs")
        
        # Split into train/val
        random.shuffle(labeled_images)
        split_idx = int(len(labeled_images) * self.train_ratio)
        
        train_images = labeled_images[:split_idx]
        val_images = labeled_images[split_idx:]
        
        # Copy images to train/val directories
        train_dir = Path(project_dirs["train"]) / "images"
        val_dir = Path(project_dirs["val"]) / "images"
        train_dir.mkdir(exist_ok=True)
        val_dir.mkdir(exist_ok=True)
        
        # Process train set
        train_data = []
        for idx, img in enumerate(train_images):
            new_name = f"img_{idx:04d}"
            shutil.copy2(img["path"], train_dir / f"{new_name}.jpg")
            shutil.copy2(img["caption_path"], train_dir / f"{new_name}.txt")
            train_data.append({
                "image": f"{new_name}.jpg",
                "caption": img["caption"],
                "role_id": img["role_id"]
            })
        
        # Process validation set
        val_data = []
        for idx, img in enumerate(val_images):
            new_name = f"img_{idx:04d}"
            shutil.copy2(img["path"], val_dir / f"{new_name}.jpg")
            shutil.copy2(img["caption_path"], val_dir / f"{new_name}.txt")
            val_data.append({
                "image": f"{new_name}.jpg",
                "caption": img["caption"],
                "role_id": img["role_id"]
            })
        
        # Generate dataset metadata
        dataset_meta = {
            "total_images": len(labeled_images),
            "train_count": len(train_data),
            "val_count": len(val_data),
            "train_ratio": self.train_ratio,
            "roles": list(set(img["role_id"] for img in labeled_images))
        }
        
        # Save metadata
        meta_path = Path(project_dirs["base"]) / "dataset_meta.json"
        with open(meta_path, 'w') as f:
            json.dump(dataset_meta, f, indent=2)
        
        # Update state
        state.data.update({
            "train_data": train_data,
            "val_data": val_data,
            "dataset_metadata": dataset_meta,
            "dataset_ready": True
        })
        
        self.logger.info(f"Dataset curation complete. Train: {len(train_data)}, Val: {len(val_data)}")
        
        return state
    
    def get_tools(self) -> list:
        return ["file_organizer", "data_splitter"]
    
    async def validate_input(self, state: AgentState) -> bool:
        return bool(state.data.get("labeled_images"))
