"""
Celery tasks for async processing
"""
from .image import process_image, generate_augmented_images
from .training import launch_training, monitor_training
from .agent import run_agent_workflow

__all__ = [
    'process_image',
    'generate_augmented_images', 
    'launch_training',
    'monitor_training',
    'run_agent_workflow'
]
