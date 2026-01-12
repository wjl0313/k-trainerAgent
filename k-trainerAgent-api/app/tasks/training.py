"""
Training-related Celery tasks
"""
from typing import Dict, Any
from app.core.celery import celery_app
from app.services.training import TrainingService
from loguru import logger
import time


@celery_app.task(bind=True, name='app.tasks.training.launch_training')
def launch_training(self, config_path: str, project_id: str) -> Dict[str, Any]:
    """
    Launch a training job
    
    Args:
        config_path: Path to training configuration
        project_id: Project identifier
        
    Returns:
        Training job information
    """
    try:
        service = TrainingService()
        
        # Update task state
        self.update_state(
            state='LAUNCHING',
            meta={'project_id': project_id}
        )
        
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Load config
            import json
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            # Launch training
            result = loop.run_until_complete(
                service.launch_training(config)
            )
            
            # Start monitoring task
            monitor_training.delay(
                result['job_id'],
                project_id
            )
            
            return result
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Failed to launch training: {e}")
        raise


@celery_app.task(bind=True, name='app.tasks.training.monitor_training')
def monitor_training(self, job_id: str, project_id: str) -> Dict[str, Any]:
    """
    Monitor a training job
    
    Args:
        job_id: Training job ID
        project_id: Project identifier
        
    Returns:
        Training status
    """
    try:
        service = TrainingService()
        
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        max_checks = 360  # Max 6 hours (check every minute)
        check_interval = 60  # seconds
        
        try:
            for i in range(max_checks):
                # Get job status
                status = loop.run_until_complete(
                    service.get_job_status(job_id)
                )
                
                # Update task state
                self.update_state(
                    state='MONITORING',
                    meta={
                        'project_id': project_id,
                        'job_id': job_id,
                        'status': status['status'],
                        'progress': status.get('progress', 0),
                        'current_epoch': status.get('current_epoch'),
                        'total_epochs': status.get('total_epochs')
                    }
                )
                
                # Check if completed
                if status['status'] in ['completed', 'failed', 'cancelled']:
                    logger.info(f"Training job {job_id} finished: {status['status']}")
                    return status
                
                # Wait before next check
                time.sleep(check_interval)
            
            # Timeout
            logger.warning(f"Training job {job_id} monitoring timeout")
            return {
                'job_id': job_id,
                'status': 'timeout',
                'message': 'Monitoring timeout after 6 hours'
            }
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Failed to monitor training: {e}")
        raise


@celery_app.task(name='app.tasks.training.cleanup_training_artifacts')
def cleanup_training_artifacts(project_id: str, keep_best_only: bool = True) -> Dict[str, Any]:
    """
    Cleanup training artifacts
    
    Args:
        project_id: Project identifier
        keep_best_only: Whether to keep only the best checkpoint
        
    Returns:
        Cleanup results
    """
    try:
        from pathlib import Path
        import shutil
        
        project_dir = Path(f"/data/k-trainer/{project_id}")
        
        if not project_dir.exists():
            return {
                'success': False,
                'error': f"Project directory not found: {project_dir}"
            }
        
        # Clean temporary files
        temp_files_removed = 0
        for temp_file in project_dir.glob("**/*.tmp"):
            temp_file.unlink()
            temp_files_removed += 1
        
        # Clean cache files
        cache_files_removed = 0
        for cache_file in project_dir.glob("**/__pycache__"):
            shutil.rmtree(cache_file)
            cache_files_removed += 1
        
        # Handle checkpoints
        checkpoints_removed = 0
        if keep_best_only:
            checkpoint_dir = project_dir / "output" / "checkpoints"
            if checkpoint_dir.exists():
                # Keep only the best checkpoint (usually the last one)
                checkpoints = sorted(checkpoint_dir.glob("*.ckpt"))
                if len(checkpoints) > 1:
                    for ckpt in checkpoints[:-1]:
                        ckpt.unlink()
                        checkpoints_removed += 1
        
        logger.info(f"Cleanup completed for project {project_id}")
        
        return {
            'success': True,
            'temp_files_removed': temp_files_removed,
            'cache_files_removed': cache_files_removed,
            'checkpoints_removed': checkpoints_removed
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup artifacts: {e}")
        return {
            'success': False,
            'error': str(e)
        }
