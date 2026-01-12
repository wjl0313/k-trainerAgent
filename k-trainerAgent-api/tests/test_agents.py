"""
Tests for Agent modules
"""
import pytest
import asyncio
from pathlib import Path
from app.agents.base import AgentState, BaseAgent
from app.agents.dataset_ingest import DatasetIngestAgent
from app.agents.orchestrator import OrchestratorAgent


@pytest.fixture
def sample_image_path(tmp_path):
    """Create a sample image for testing"""
    from PIL import Image
    
    # Create a simple test image
    img = Image.new('RGB', (512, 512), color='red')
    img_path = tmp_path / "test_image.jpg"
    img.save(img_path)
    
    return str(img_path)


@pytest.fixture
def test_project_dirs(tmp_path):
    """Create test project directory structure"""
    project_dir = tmp_path / "test_project"
    dirs = {
        "base": project_dir,
        "raw": project_dir / "raw",
        "preprocessed": project_dir / "preprocessed",
        "augmented": project_dir / "augmented",
        "train": project_dir / "train",
        "val": project_dir / "val"
    }
    
    for dir_path in dirs.values():
        dir_path.mkdir(parents=True, exist_ok=True)
    
    return {k: str(v) for k, v in dirs.items()}


class TestBaseAgent:
    """Test BaseAgent functionality"""
    
    def test_agent_state_creation(self):
        """Test AgentState model creation"""
        state = AgentState(
            project_id="test_project",
            status="pending",
            data={"key": "value"}
        )
        
        assert state.project_id == "test_project"
        assert state.status == "pending"
        assert state.data == {"key": "value"}
        assert state.error is None
    
    @pytest.mark.asyncio
    async def test_agent_run_with_error(self):
        """Test agent error handling"""
        
        class TestAgent(BaseAgent):
            async def execute(self, state: AgentState) -> AgentState:
                raise ValueError("Test error")
            
            def get_tools(self) -> list:
                return []
        
        agent = TestAgent("TestAgent")
        state = AgentState(project_id="test")
        
        result = await agent.run(state)
        
        assert result.status == "failed"
        assert "Test error" in result.error


class TestDatasetIngestAgent:
    """Test DatasetIngestAgent"""
    
    @pytest.mark.asyncio
    async def test_ingest_without_image(self):
        """Test ingestion fails without image path"""
        agent = DatasetIngestAgent()
        state = AgentState(project_id="test")
        
        result = await agent.execute(state)
        
        assert result.error == "No image path provided"
    
    @pytest.mark.asyncio
    async def test_validate_input(self, sample_image_path):
        """Test input validation"""
        agent = DatasetIngestAgent()
        
        # Valid input
        state = AgentState(
            project_id="test",
            data={"image_path": sample_image_path}
        )
        assert await agent.validate_input(state) is True
        
        # Invalid input (no image path)
        state_invalid = AgentState(project_id="test")
        assert await agent.validate_input(state_invalid) is False


class TestOrchestratorAgent:
    """Test OrchestratorAgent"""
    
    @pytest.mark.asyncio
    async def test_workflow_status_not_found(self):
        """Test workflow status for non-existent project"""
        orchestrator = OrchestratorAgent()
        status = await orchestrator.get_workflow_status("non_existent")
        
        assert status["project_id"] == "non_existent"
        assert status["current_stage"] == "not_found"
        assert status["stages_completed"] == []
    
    def test_workflow_build(self):
        """Test workflow graph building"""
        orchestrator = OrchestratorAgent()
        
        # Check that workflow is built
        assert orchestrator.workflow is not None
        assert orchestrator.checkpointer is not None
