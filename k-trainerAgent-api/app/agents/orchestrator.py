"""
Orchestrator Agent - Main workflow controller using LangGraph
"""
from typing import Dict, Any, List, TypedDict
from enum import Enum
from langgraph.graph import StateGraph, END
from langgraph.checkpoint import MemorySaver
from loguru import logger

from .base import BaseAgent, AgentState


class WorkflowState(TypedDict):
    """Workflow state definition"""
    project_id: str
    current_stage: str
    stages_completed: List[str]
    data: Dict[str, Any]
    errors: List[Dict[str, str]]
    metadata: Dict[str, Any]


class WorkflowStage(Enum):
    """Workflow stages"""
    UPLOADED = "uploaded"
    PREPROCESSED = "preprocessed"
    AUGMENTED = "augmented"
    LABELED = "labeled"
    CONFIG_READY = "config_ready"
    TRAINING = "training"
    DONE = "done"
    FAILED = "failed"


class OrchestratorAgent(BaseAgent):
    """
    Main orchestrator using LangGraph for workflow management
    """
    
    def __init__(self):
        super().__init__("OrchestratorAgent")
        self.workflow = self._build_workflow()
        self.checkpointer = MemorySaver()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(WorkflowState)
        
        # Define nodes (each node is an agent)
        workflow.add_node("ingest", self.ingest_node)
        workflow.add_node("preprocess", self.preprocess_node)
        workflow.add_node("augment", self.augment_node)
        workflow.add_node("label", self.label_node)
        workflow.add_node("curate", self.curate_node)
        workflow.add_node("config", self.config_node)
        workflow.add_node("train", self.train_node)
        workflow.add_node("registry", self.registry_node)
        workflow.add_node("error_handler", self.error_handler_node)
        
        # Define edges (workflow transitions)
        workflow.set_entry_point("ingest")
        
        # Success path
        workflow.add_edge("ingest", "preprocess")
        workflow.add_edge("preprocess", "augment")
        workflow.add_edge("augment", "label")
        workflow.add_edge("label", "curate")
        workflow.add_edge("curate", "config")
        workflow.add_edge("config", "train")
        workflow.add_edge("train", "registry")
        workflow.add_edge("registry", END)
        
        # Error handling (conditional edges)
        for node in ["ingest", "preprocess", "augment", "label", "curate", "config", "train", "registry"]:
            workflow.add_conditional_edges(
                node,
                self.check_for_errors,
                {
                    "continue": node,  # Continue with normal flow
                    "error": "error_handler"
                }
            )
        
        workflow.add_edge("error_handler", END)
        
        return workflow.compile(checkpointer=self.checkpointer)
    
    def check_for_errors(self, state: WorkflowState) -> str:
        """Check if there are errors in the state"""
        if state.get("errors") and len(state["errors"]) > 0:
            return "error"
        return "continue"
    
    async def ingest_node(self, state: WorkflowState) -> WorkflowState:
        """Dataset ingest stage"""
        from .dataset_ingest import DatasetIngestAgent
        
        agent = DatasetIngestAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.UPLOADED.value
        state["stages_completed"].append("ingest")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "ingest",
                "error": result.error
            })
        
        return state
    
    async def preprocess_node(self, state: WorkflowState) -> WorkflowState:
        """Image preprocessing stage"""
        from .image_preprocess import ImagePreprocessAgent
        
        agent = ImagePreprocessAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.PREPROCESSED.value
        state["stages_completed"].append("preprocess")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "preprocess",
                "error": result.error
            })
        
        return state
    
    async def augment_node(self, state: WorkflowState) -> WorkflowState:
        """Dataset augmentation stage"""
        from .dataset_augmentation import DatasetAugmentationAgent
        
        agent = DatasetAugmentationAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.AUGMENTED.value
        state["stages_completed"].append("augment")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "augment",
                "error": result.error
            })
        
        return state
    
    async def label_node(self, state: WorkflowState) -> WorkflowState:
        """Auto-labeling stage"""
        from .auto_labeling import AutoLabelingAgent
        
        agent = AutoLabelingAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.LABELED.value
        state["stages_completed"].append("label")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "label",
                "error": result.error
            })
        
        return state
    
    async def curate_node(self, state: WorkflowState) -> WorkflowState:
        """Dataset curation stage"""
        from .dataset_curation import DatasetCurationAgent
        
        agent = DatasetCurationAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = "curated"
        state["stages_completed"].append("curate")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "curate",
                "error": result.error
            })
        
        return state
    
    async def config_node(self, state: WorkflowState) -> WorkflowState:
        """Training config generation stage"""
        from .training_config import TrainingConfigAgent
        
        agent = TrainingConfigAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.CONFIG_READY.value
        state["stages_completed"].append("config")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "config",
                "error": result.error
            })
        
        return state
    
    async def train_node(self, state: WorkflowState) -> WorkflowState:
        """Training launch stage"""
        from .training_launcher import TrainingLauncherAgent
        
        agent = TrainingLauncherAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.TRAINING.value
        state["stages_completed"].append("train")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "train",
                "error": result.error
            })
        
        return state
    
    async def registry_node(self, state: WorkflowState) -> WorkflowState:
        """Model registry stage"""
        from .model_registry import ModelRegistryAgent
        
        agent = ModelRegistryAgent()
        agent_state = AgentState(
            project_id=state["project_id"],
            data=state.get("data", {})
        )
        
        result = await agent.run(agent_state)
        
        state["current_stage"] = WorkflowStage.DONE.value
        state["stages_completed"].append("registry")
        state["data"].update(result.data)
        
        if result.error:
            state["errors"].append({
                "stage": "registry",
                "error": result.error
            })
        
        return state
    
    async def error_handler_node(self, state: WorkflowState) -> WorkflowState:
        """Handle errors in the workflow"""
        state["current_stage"] = WorkflowStage.FAILED.value
        logger.error(f"Workflow failed for project {state['project_id']}: {state['errors']}")
        return state
    
    async def execute(self, state: AgentState) -> AgentState:
        """Execute the complete workflow"""
        workflow_state: WorkflowState = {
            "project_id": state.project_id,
            "current_stage": "init",
            "stages_completed": [],
            "data": state.data,
            "errors": [],
            "metadata": state.metadata
        }
        
        # Run the workflow
        config = {"configurable": {"thread_id": state.project_id}}
        result = await self.workflow.ainvoke(workflow_state, config)
        
        # Update agent state with result
        state.data = result["data"]
        state.metadata = result["metadata"]
        state.status = "completed" if result["current_stage"] == WorkflowStage.DONE.value else "failed"
        
        if result["errors"]:
            state.error = str(result["errors"])
        
        return state
    
    def get_tools(self) -> list:
        """Get tools for the orchestrator"""
        return []
    
    async def get_workflow_status(self, project_id: str) -> Dict[str, Any]:
        """Get the current status of a workflow"""
        config = {"configurable": {"thread_id": project_id}}
        state = await self.workflow.aget_state(config)
        
        if state and state.values:
            return {
                "project_id": project_id,
                "current_stage": state.values.get("current_stage"),
                "stages_completed": state.values.get("stages_completed", []),
                "errors": state.values.get("errors", [])
            }
        
        return {
            "project_id": project_id,
            "current_stage": "not_found",
            "stages_completed": [],
            "errors": []
        }
