"""
Agent-related Celery tasks
"""
from celery import Task
from app.core.celery import celery_app
from app.agents.orchestrator import OrchestratorAgent
from app.agents.base import AgentState
from loguru import logger


class AgentWorkflowTask(Task):
    """Base task class for agent workflows"""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails"""
        logger.error(f"Task {task_id} failed: {exc}")
    
    def on_success(self, retval, task_id, args, kwargs):
        """Called when task succeeds"""
        logger.info(f"Task {task_id} completed successfully")


@celery_app.task(base=AgentWorkflowTask, bind=True, name='app.tasks.agent.run_agent_workflow')
def run_agent_workflow(self, project_id: str, initial_data: dict) -> dict:
    """
    Run complete agent workflow asynchronously
    
    Args:
        project_id: Project identifier
        initial_data: Initial data for the workflow
        
    Returns:
        Workflow result
    """
    try:
        # Update task state
        self.update_state(state='PROCESSING', meta={'stage': 'initializing'})
        
        # Create orchestrator
        orchestrator = OrchestratorAgent()
        
        # Create initial state
        state = AgentState(
            project_id=project_id,
            data=initial_data
        )
        
        # Execute workflow (this is async in production)
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(orchestrator.execute(state))
            
            return {
                'project_id': result.project_id,
                'status': result.status,
                'data': result.data,
                'metadata': result.metadata
            }
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Workflow failed for project {project_id}: {e}")
        raise


@celery_app.task(name='app.tasks.agent.run_single_agent')
def run_single_agent(agent_name: str, project_id: str, data: dict) -> dict:
    """
    Run a single agent asynchronously
    
    Args:
        agent_name: Name of the agent to run
        project_id: Project identifier
        data: Input data for the agent
        
    Returns:
        Agent execution result
    """
    from app.agents import (
        DatasetIngestAgent,
        ImagePreprocessAgent,
        DatasetAugmentationAgent,
        AutoLabelingAgent,
        DatasetCurationAgent,
        TrainingConfigAgent,
        TrainingLauncherAgent,
        ModelRegistryAgent
    )
    
    # Agent mapping
    agents = {
        'ingest': DatasetIngestAgent,
        'preprocess': ImagePreprocessAgent,
        'augmentation': DatasetAugmentationAgent,
        'labeling': AutoLabelingAgent,
        'curation': DatasetCurationAgent,
        'config': TrainingConfigAgent,
        'training': TrainingLauncherAgent,
        'registry': ModelRegistryAgent
    }
    
    if agent_name not in agents:
        raise ValueError(f"Unknown agent: {agent_name}")
    
    try:
        # Create agent instance
        agent_class = agents[agent_name]
        agent = agent_class()
        
        # Create state
        state = AgentState(
            project_id=project_id,
            data=data
        )
        
        # Run agent
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(agent.run(state))
            
            return {
                'agent': agent_name,
                'status': result.status,
                'data': result.data,
                'error': result.error
            }
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Agent {agent_name} failed for project {project_id}: {e}")
        raise
