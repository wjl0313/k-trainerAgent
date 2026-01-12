"""
Auto Labeling Agent - Handles automatic caption generation for images
"""
from pathlib import Path
from typing import Dict, Any, List
import json

from .base import BaseAgent, AgentState
from app.services.vlm import VLMService


class AutoLabelingAgent(BaseAgent):
    """
    Agent responsible for:
    - Generating captions for augmented images
    - Ensuring consistent trigger words
    - Creating structured labels
    - Writing caption files
    """
    
    def __init__(self):
        super().__init__("AutoLabelingAgent")
        self.vlm = VLMService()
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute auto-labeling"""
        
        augmented_images = state.data.get("augmented_images", [])
        character_manifest = state.data.get("character_manifest", {})
        style_metadata = state.data.get("style_metadata", {})
        
        labeled_images = []
        
        for img_data in augmented_images:
            # Generate caption
            caption = await self._generate_caption(
                image_path=img_data["path"],
                character_info=img_data["metadata"],
                style_info=style_metadata
            )
            
            # Write caption to text file
            caption_path = Path(img_data["path"]).with_suffix('.txt')
            with open(caption_path, 'w', encoding='utf-8') as f:
                f.write(caption)
            
            labeled_images.append({
                **img_data,
                "caption": caption,
                "caption_path": str(caption_path)
            })
        
        # Update state
        state.data.update({
            "labeled_images": labeled_images,
            "total_labeled": len(labeled_images)
        })
        
        self.logger.info(f"Labeling complete. Processed {len(labeled_images)} images")
        
        return state
    
    async def _generate_caption(
        self, 
        image_path: str,
        character_info: Dict,
        style_info: Dict
    ) -> str:
        """Generate caption for an image"""
        
        # TODO: Implement actual VLM caption generation
        # For now, use template-based approach
        
        trigger_word = character_info.get("trigger_word", "character")
        appearance = character_info.get("appearance", "")
        pose = character_info.get("prompt", "")
        style = style_info.get("style_description", "")
        
        caption = f"{trigger_word}, {appearance}, {pose}, {style}"
        
        # Clean up and normalize
        caption = " ".join(caption.split())  # Remove extra spaces
        caption = caption.replace(" ,", ",").replace(",,", ",")
        
        return caption
    
    def get_tools(self) -> list:
        return ["vlm_service", "text_normalizer"]
    
    async def validate_input(self, state: AgentState) -> bool:
        return bool(state.data.get("augmented_images"))
