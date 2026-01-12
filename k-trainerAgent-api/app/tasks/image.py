"""
Image processing Celery tasks
"""
from pathlib import Path
from typing import Dict, Any, List
from app.core.celery import celery_app
from app.services.image import ImageProcessor, SuperResolutionService
from app.services.image_generation import ImageEditService
from loguru import logger


@celery_app.task(name='app.tasks.image.process_image')
def process_image(image_path: str, output_dir: str) -> Dict[str, Any]:
    """
    Process a single image (analyze, enhance, crop)
    
    Args:
        image_path: Path to input image
        output_dir: Directory for output files
        
    Returns:
        Processing results
    """
    try:
        processor = ImageProcessor()
        sr_service = SuperResolutionService()
        
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Analyze image
            analysis = loop.run_until_complete(
                processor.analyze_image(Path(image_path))
            )
            
            # Apply super-resolution if needed
            if analysis['resolution']['width'] < 1024:
                sr_path = Path(output_dir) / 'enhanced.jpg'
                loop.run_until_complete(
                    sr_service.enhance(Path(image_path), sr_path)
                )
                processed_path = str(sr_path)
            else:
                processed_path = image_path
            
            return {
                'success': True,
                'analysis': analysis,
                'processed_path': processed_path
            }
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Image processing failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


@celery_app.task(name='app.tasks.image.generate_augmented_images')
def generate_augmented_images(
    reference_image: str,
    prompts: List[Dict[str, str]],
    output_dir: str
) -> List[Dict[str, Any]]:
    """
    Generate multiple augmented images
    
    Args:
        reference_image: Path to reference image
        prompts: List of prompt configurations
        output_dir: Directory for output files
        
    Returns:
        List of generation results
    """
    try:
        service = ImageEditService()
        
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Prepare requests
            requests = []
            for idx, prompt_config in enumerate(prompts):
                output_path = f"{output_dir}/generated_{idx:04d}.jpg"
                requests.append({
                    'reference_image': reference_image,
                    'prompt': prompt_config.get('prompt', ''),
                    'style_description': prompt_config.get('style', ''),
                    'output_path': output_path
                })
            
            # Batch generate
            results = loop.run_until_complete(
                service.batch_generate(requests, max_concurrent=3)
            )
            
            return results
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        return [{'success': False, 'error': str(e)}]


@celery_app.task(name='app.tasks.image.create_dataset_structure')
def create_dataset_structure(project_id: str, base_path: str) -> Dict[str, str]:
    """
    Create dataset directory structure
    
    Args:
        project_id: Project identifier
        base_path: Base directory path
        
    Returns:
        Dictionary of created directories
    """
    try:
        base = Path(base_path) / project_id
        
        dirs = {
            'base': base,
            'raw': base / 'raw',
            'preprocessed': base / 'preprocessed',
            'augmented': base / 'augmented',
            'labeled': base / 'labeled',
            'train': base / 'train',
            'val': base / 'val',
            'config': base / 'config',
            'output': base / 'output'
        }
        
        # Create all directories
        for name, path in dirs.items():
            path.mkdir(parents=True, exist_ok=True)
        
        # Create role directories
        for i in range(1, 11):
            role_dir = base / f'10_Role_{i:03d}' / 'augmented'
            role_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created dataset structure for project {project_id}")
        
        return {name: str(path) for name, path in dirs.items()}
        
    except Exception as e:
        logger.error(f"Failed to create dataset structure: {e}")
        raise
