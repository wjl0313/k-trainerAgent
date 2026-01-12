"""
Image Preprocessing Agent - Handles image quality enhancement and style extraction
"""
from pathlib import Path
from typing import Dict, Any, List
import json

from .base import BaseAgent, AgentState
from app.services.image import ImageProcessor, SuperResolutionService
from app.services.vlm import VLMService


class ImagePreprocessAgent(BaseAgent):
    """
    Agent responsible for:
    - Image quality analysis
    - Super-resolution if needed
    - Auto-cropping multiple versions
    - Style extraction using VLM
    - Preparing reference images for augmentation
    """
    
    def __init__(self):
        super().__init__("ImagePreprocessAgent")
        self.processor = ImageProcessor()
        self.super_res = SuperResolutionService()
        self.vlm = VLMService()
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute image preprocessing"""
        
        # Get paths from state
        raw_image_path = Path(state.data.get("raw_image_path"))
        project_dirs = state.data.get("project_dirs")
        preprocessed_dir = Path(project_dirs["preprocessed"])
        
        # Analyze image quality
        analysis = await self.processor.analyze_image(raw_image_path)
        
        # Apply super-resolution if needed
        processed_image = raw_image_path
        if analysis["resolution"]["width"] < 1024 or analysis["resolution"]["height"] < 1024:
            self.logger.info("Applying super-resolution to enhance image quality")
            sr_path = preprocessed_dir / "sr_enhanced.png"
            processed_image = await self.super_res.enhance(raw_image_path, sr_path, scale=2)
        
        # Generate multiple crop versions
        crop_versions = await self._generate_crop_versions(
            processed_image, 
            preprocessed_dir,
            analysis
        )
        
        # Extract style information using VLM
        style_metadata = await self._extract_style(processed_image)
        
        # Save style metadata
        style_file = Path(project_dirs["base"]) / "style_metadata.json"
        with open(style_file, 'w', encoding='utf-8') as f:
            json.dump(style_metadata, f, indent=2, ensure_ascii=False)
        
        # Update state
        state.data.update({
            "preprocessed_images": crop_versions,
            "style_metadata": style_metadata,
            "style_metadata_path": str(style_file),
            "image_analysis": analysis
        })
        
        self.logger.info(f"Preprocessing complete. Generated {len(crop_versions)} versions")
        
        return state
    
    async def _generate_crop_versions(
        self, 
        image_path: Path, 
        output_dir: Path,
        analysis: Dict
    ) -> List[Dict[str, str]]:
        """Generate multiple crop versions of the image"""
        
        versions = []
        
        # Detect face/body regions
        detections = await self.processor.detect_person(image_path)
        
        # Portrait version (face focus)
        if detections.get("face"):
            portrait_path = output_dir / "portrait.jpg"
            await self.processor.crop_and_resize(
                image_path,
                portrait_path,
                detections["face"],
                target_size=(768, 1152),
                padding_ratio=0.3
            )
            versions.append({
                "type": "portrait",
                "path": str(portrait_path),
                "purpose": "face_detail"
            })
        
        # Half-body version
        if detections.get("upper_body"):
            half_body_path = output_dir / "half_body.jpg"
            await self.processor.crop_and_resize(
                image_path,
                half_body_path,
                detections["upper_body"],
                target_size=(1024, 1024),
                padding_ratio=0.2
            )
            versions.append({
                "type": "half_body",
                "path": str(half_body_path),
                "purpose": "upper_body_detail"
            })
        
        # Full body version
        full_body_path = output_dir / "full_body.jpg"
        await self.processor.resize_with_padding(
            image_path,
            full_body_path,
            target_size=(768, 1152)
        )
        versions.append({
            "type": "full_body",
            "path": str(full_body_path),
            "purpose": "full_character"
        })
        
        return versions
    
    async def _extract_style(self, image_path: Path) -> Dict[str, Any]:
        """Extract style information using VLM"""
        
        prompt = """
        Analyze this image's artistic style and provide a detailed JSON response with:
        1. style_type: The main art style (anime/realistic/cartoon/illustration/etc)
        2. shading_style: How shading is done (soft/hard/cell/gradient/etc)
        3. color_palette: Color characteristics (vibrant/muted/warm/cool/etc)
        4. line_style: Line art characteristics (clean/sketchy/thick/thin/etc)
        5. details: Notable style details (e.g., "detailed eyes", "watercolor texture")
        6. style_description: A complete style description suitable for image generation prompts
        
        Return ONLY valid JSON.
        """
        
        response = await self.vlm.analyze_image(image_path, prompt)
        
        # Parse VLM response
        try:
            style_data = json.loads(response)
        except json.JSONDecodeError:
            # Fallback to default if parsing fails
            self.logger.warning("Failed to parse VLM response, using defaults")
            style_data = {
                "style_type": "anime",
                "shading_style": "soft",
                "color_palette": "vibrant",
                "line_style": "clean",
                "details": ["detailed eyes", "clean lines"],
                "style_description": "anime style, soft shading, vibrant colors"
            }
        
        # Ensure all required fields exist
        required_fields = ["style_type", "shading_style", "color_palette", 
                         "line_style", "details", "style_description"]
        for field in required_fields:
            if field not in style_data:
                style_data[field] = "unknown"
        
        return style_data
    
    def get_tools(self) -> list:
        """Get tools for this agent"""
        return [
            "image_analyzer",
            "super_resolution",
            "image_cropper",
            "vlm_service",
            "person_detector"
        ]
    
    async def validate_input(self, state: AgentState) -> bool:
        """Validate input for this agent"""
        if not state.data.get("raw_image_path"):
            self.logger.error("No raw image path in state")
            return False
        
        if not state.data.get("project_dirs"):
            self.logger.error("No project directories in state")
            return False
        
        return True
