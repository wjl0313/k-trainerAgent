"""
Base Agent class for all agents
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from loguru import logger
from pydantic import BaseModel


class AgentState(BaseModel):
    """Base state model for agents"""
    project_id: str
    status: str = "pending"
    data: Dict[str, Any] = {}
    error: Optional[str] = None
    metadata: Dict[str, Any] = {}


class BaseAgent(ABC):
    """Base class for all agents"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logger.bind(agent=name)
    
    @abstractmethod
    async def execute(self, state: AgentState) -> AgentState:
        """Execute the agent's main task"""
        pass
    
    @abstractmethod
    def get_tools(self) -> list:
        """Get the tools this agent can use"""
        pass
    
    async def validate_input(self, state: AgentState) -> bool:
        """Validate input state"""
        return True
    
    async def handle_error(self, error: Exception, state: AgentState) -> AgentState:
        """Handle errors during execution"""
        self.logger.error(f"Error in {self.name}: {str(error)}")
        state.status = "failed"
        state.error = str(error)
        return state
    
    async def run(self, state: AgentState) -> AgentState:
        """Run the agent with error handling"""
        try:
            # Validate input
            if not await self.validate_input(state):
                state.status = "failed"
                state.error = "Invalid input state"
                return state
            
            # Execute main logic
            self.logger.info(f"Executing {self.name} for project {state.project_id}")
            result = await self.execute(state)
            
            # Update status if successful
            if result.status != "failed":
                result.status = "completed"
            
            return result
            
        except Exception as e:
            return await self.handle_error(e, state)
