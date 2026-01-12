"""
Image processing services
"""
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from PIL import Image
import cv2
import numpy as np


class ImageValidator:
    """Validate image files"""
    
    ALLOWED_FORMATS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}
    MIN_SIZE = 256
    MAX_SIZE = 4096
    
    async def validate(self, image_path: str) -> Dict[str, Any]:
        """Validate an image file"""
        path = Path(image_path)
        
        # Check file exists
        if not path.exists():
            return {"valid": False, "error": "File does not exist"}
        
        # Check extension
        if path.suffix.lower() not in self.ALLOWED_FORMATS:
            return {"valid": False, "error": f"Invalid format: {path.suffix}"}
        
        try:
            # Open and check image
            with Image.open(path) as img:
                width, height = img.size
                
                # Check dimensions
                if width < self.MIN_SIZE or height < self.MIN_SIZE:
                    return {"valid": False, "error": f"Image too small: {width}x{height}"}
                
                if width > self.MAX_SIZE or height > self.MAX_SIZE:
                    return {"valid": False, "error": f"Image too large: {width}x{height}"}
                
                return {
                    "valid": True,
                    "info": {
                        "width": width,
                        "height": height,
                        "format": img.format,
                        "mode": img.mode
                    }
                }
        
        except Exception as e:
            return {"valid": False, "error": str(e)}


class ImageProcessor:
    """Process images (resize, crop, etc.)"""
    
    async def analyze_image(self, image_path: Path) -> Dict[str, Any]:
        """Analyze image properties"""
        img = Image.open(image_path)
        
        return {
            "resolution": {"width": img.width, "height": img.height},
            "aspect_ratio": img.width / img.height,
            "format": img.format,
            "mode": img.mode
        }
    
    async def detect_person(self, image_path: Path) -> Dict[str, Any]:
        """Detect face and body regions"""
        # TODO: Implement actual detection using OpenCV or similar
        # For now, return mock data
        return {
            "face": {"x": 100, "y": 100, "width": 200, "height": 200},
            "upper_body": {"x": 50, "y": 100, "width": 300, "height": 400},
            "full_body": {"x": 0, "y": 0, "width": 400, "height": 800}
        }
    
    async def crop_and_resize(
        self,
        input_path: Path,
        output_path: Path,
        crop_region: Dict[str, int],
        target_size: Tuple[int, int],
        padding_ratio: float = 0.2
    ):
        """Crop region and resize to target size"""
        img = Image.open(input_path)
        
        # Add padding
        x = max(0, int(crop_region["x"] - crop_region["width"] * padding_ratio))
        y = max(0, int(crop_region["y"] - crop_region["height"] * padding_ratio))
        width = int(crop_region["width"] * (1 + 2 * padding_ratio))
        height = int(crop_region["height"] * (1 + 2 * padding_ratio))
        
        # Crop
        cropped = img.crop((x, y, min(x + width, img.width), min(y + height, img.height)))
        
        # Resize
        resized = cropped.resize(target_size, Image.Resampling.LANCZOS)
        
        # Save
        resized.save(output_path, quality=95)
    
    async def resize_with_padding(
        self,
        input_path: Path,
        output_path: Path,
        target_size: Tuple[int, int]
    ):
        """Resize image with padding to maintain aspect ratio"""
        img = Image.open(input_path)
        
        # Calculate scaling factor
        scale = min(target_size[0] / img.width, target_size[1] / img.height)
        new_size = (int(img.width * scale), int(img.height * scale))
        
        # Resize
        resized = img.resize(new_size, Image.Resampling.LANCZOS)
        
        # Create new image with padding
        result = Image.new('RGB', target_size, (255, 255, 255))
        
        # Paste resized image centered
        x = (target_size[0] - new_size[0]) // 2
        y = (target_size[1] - new_size[1]) // 2
        result.paste(resized, (x, y))
        
        # Save
        result.save(output_path, quality=95)


class SuperResolutionService:
    """Super resolution service for image enhancement"""
    
    async def enhance(self, input_path: Path, output_path: Path, scale: int = 2) -> Path:
        """Enhance image using super resolution"""
        # TODO: Implement actual super resolution using Real-ESRGAN or similar
        # For now, just copy the file
        img = Image.open(input_path)
        new_size = (img.width * scale, img.height * scale)
        enhanced = img.resize(new_size, Image.Resampling.LANCZOS)
        enhanced.save(output_path, quality=95)
        
        return output_path
