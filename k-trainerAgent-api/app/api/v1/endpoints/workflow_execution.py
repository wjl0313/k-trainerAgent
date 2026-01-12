"""
Workflow Execution Endpoint
工作流执行接口 - 支持细粒度的 Agent 编排和步骤控制
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from loguru import logger
import asyncio

from app.agents.orchestrator import OrchestratorAgent
from app.agents.base import AgentState

router = APIRouter()


class WorkflowStartRequest(BaseModel):
    """启动工作流请求"""
    workflow_type: str  # 'train', 'clean', 'learn', 'general'
    message: str
    session_id: Optional[str] = None
    initial_data: Optional[Dict[str, Any]] = None


class AgentExecuteRequest(BaseModel):
    """执行单个 Agent 请求"""
    agent_name: str
    session_id: str
    step_index: int
    input_data: Optional[Dict[str, Any]] = None


class WorkflowControlRequest(BaseModel):
    """工作流控制请求"""
    session_id: str
    action: str  # 'pause', 'resume', 'retry', 'skip', 'abort'
    step_index: Optional[int] = None


# 工作流会话存储（实际应使用 Redis 或数据库）
workflow_sessions: Dict[str, Dict[str, Any]] = {}


@router.post("/workflow/start")
async def start_workflow(request: WorkflowStartRequest):
    """
    启动工作流
    
    这个端点初始化一个新的工作流会话，但不立即执行所有步骤。
    而是返回工作流配置，由前端驱动执行每个步骤。
    """
    try:
        session_id = request.session_id or f"workflow_{len(workflow_sessions) + 1}"
        
        # 根据工作流类型定义步骤
        workflow_steps = get_workflow_steps(request.workflow_type)
        
        # 创建会话
        workflow_sessions[session_id] = {
            "session_id": session_id,
            "workflow_type": request.workflow_type,
            "message": request.message,
            "steps": workflow_steps,
            "current_step": 0,
            "status": "initialized",
            "data": request.initial_data or {},
            "errors": []
        }
        
        logger.info(f"Workflow started: {session_id}, type: {request.workflow_type}")
        
        return {
            "session_id": session_id,
            "workflow_type": request.workflow_type,
            "steps": workflow_steps,
            "status": "initialized",
            "message": f"工作流已初始化，包含 {len(workflow_steps)} 个步骤"
        }
        
    except Exception as e:
        logger.error(f"Error starting workflow: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflow/execute")
async def execute_agent(request: AgentExecuteRequest):
    """
    执行单个 Agent 步骤
    
    这是核心接口：每次只执行一个 Agent，支持：
    - 单步执行
    - 失败时单步重试
    - 步骤间数据传递
    """
    try:
        # 检查会话
        if request.session_id not in workflow_sessions:
            raise HTTPException(status_code=404, detail="Workflow session not found")
        
        session = workflow_sessions[request.session_id]
        
        # 验证步骤索引
        if request.step_index >= len(session["steps"]):
            raise HTTPException(status_code=400, detail="Invalid step index")
        
        step = session["steps"][request.step_index]
        
        # 更新步骤状态
        step["status"] = "running"
        session["current_step"] = request.step_index
        
        logger.info(f"Executing agent: {request.agent_name} in session {request.session_id}")
        
        try:
            # 执行 Agent
            result = await execute_single_agent(
                agent_name=request.agent_name,
                session_data=session["data"],
                input_data=request.input_data or {}
            )
            
            # 更新步骤状态
            step["status"] = "completed"
            step["result"] = result
            
            # 更新会话数据
            session["data"].update(result.get("data", {}))
            
            return {
                "session_id": request.session_id,
                "step_index": request.step_index,
                "agent_name": request.agent_name,
                "status": "completed",
                "result": result,
                "message": f"步骤 {step['label']} 执行成功"
            }
            
        except Exception as agent_error:
            # Agent 执行失败
            step["status"] = "error"
            step["error"] = str(agent_error)
            session["errors"].append({
                "step_index": request.step_index,
                "agent": request.agent_name,
                "error": str(agent_error)
            })
            
            logger.error(f"Agent execution failed: {request.agent_name}, error: {str(agent_error)}")
            
            return {
                "session_id": request.session_id,
                "step_index": request.step_index,
                "agent_name": request.agent_name,
                "status": "error",
                "error": str(agent_error),
                "message": f"步骤 {step['label']} 执行失败",
                "can_retry": True
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in execute_agent: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflow/control")
async def control_workflow(request: WorkflowControlRequest):
    """
    工作流控制接口
    
    支持的操作：
    - pause: 暂停工作流
    - resume: 恢复工作流
    - retry: 重试指定步骤
    - skip: 跳过指定步骤
    - abort: 终止工作流
    """
    try:
        if request.session_id not in workflow_sessions:
            raise HTTPException(status_code=404, detail="Workflow session not found")
        
        session = workflow_sessions[request.session_id]
        
        if request.action == "pause":
            session["status"] = "paused"
            return {"message": "工作流已暂停", "status": "paused"}
        
        elif request.action == "resume":
            session["status"] = "running"
            return {"message": "工作流已恢复", "status": "running"}
        
        elif request.action == "retry":
            if request.step_index is None:
                raise HTTPException(status_code=400, detail="Step index required for retry")
            step = session["steps"][request.step_index]
            step["status"] = "pending"
            step["error"] = None
            return {"message": f"步骤 {step['label']} 已重置，可以重试", "status": "retry_ready"}
        
        elif request.action == "skip":
            if request.step_index is None:
                raise HTTPException(status_code=400, detail="Step index required for skip")
            step = session["steps"][request.step_index]
            step["status"] = "skipped"
            session["current_step"] = request.step_index + 1
            return {"message": f"已跳过步骤 {step['label']}", "status": "skipped"}
        
        elif request.action == "abort":
            session["status"] = "aborted"
            return {"message": "工作流已终止", "status": "aborted"}
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown action: {request.action}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in control_workflow: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/workflow/status/{session_id}")
async def get_workflow_status(session_id: str):
    """获取工作流状态"""
    try:
        if session_id not in workflow_sessions:
            raise HTTPException(status_code=404, detail="Workflow session not found")
        
        session = workflow_sessions[session_id]
        
        return {
            "session_id": session_id,
            "workflow_type": session["workflow_type"],
            "status": session["status"],
            "current_step": session["current_step"],
            "total_steps": len(session["steps"]),
            "steps": session["steps"],
            "errors": session["errors"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting workflow status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/workflow/{session_id}")
async def delete_workflow(session_id: str):
    """删除工作流会话"""
    try:
        if session_id in workflow_sessions:
            del workflow_sessions[session_id]
            return {"message": "Workflow session deleted", "session_id": session_id}
        else:
            raise HTTPException(status_code=404, detail="Workflow session not found")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting workflow: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def get_workflow_steps(workflow_type: str) -> List[Dict[str, Any]]:
    """
    根据工作流类型返回步骤配置
    
    每个步骤包含：
    - label: 步骤名称
    - agent: Agent 名称
    - status: 状态 (pending, running, completed, error, skipped)
    - description: 步骤描述
    """
    workflows = {
        "train": [
            {"label": "数据接入", "agent": "ingest", "status": "pending", "description": "接入训练数据"},
            {"label": "数据预处理", "agent": "preprocess", "status": "pending", "description": "图片预处理和格式化"},
            {"label": "数据增强", "agent": "augment", "status": "pending", "description": "数据增强扩充"},
            {"label": "自动标注", "agent": "label", "status": "pending", "description": "AI 自动标注"},
            {"label": "数据筛选", "agent": "curate", "status": "pending", "description": "质量筛选"},
            {"label": "配置生成", "agent": "config", "status": "pending", "description": "生成训练配置"},
            {"label": "启动训练", "agent": "train", "status": "pending", "description": "启动训练任务"},
            {"label": "模型注册", "agent": "registry", "status": "pending", "description": "注册训练模型"}
        ],
        "clean": [
            {"label": "数据分析", "agent": "analyze", "status": "pending", "description": "分析数据集质量"},
            {"label": "去重处理", "agent": "dedup", "status": "pending", "description": "移除重复数据"},
            {"label": "格式统一", "agent": "normalize", "status": "pending", "description": "统一数据格式"},
            {"label": "质量检查", "agent": "quality_check", "status": "pending", "description": "检查数据质量"},
            {"label": "生成报告", "agent": "report", "status": "pending", "description": "生成清洗报告"}
        ],
        "learn": [
            {"label": "需求分析", "agent": "analyze_need", "status": "pending", "description": "分析学习需求"},
            {"label": "内容检索", "agent": "search_content", "status": "pending", "description": "检索相关内容"},
            {"label": "内容整理", "agent": "organize", "status": "pending", "description": "整理学习材料"},
            {"label": "生成教程", "agent": "generate_tutorial", "status": "pending", "description": "生成学习教程"}
        ],
        "general": [
            {"label": "任务分析", "agent": "analyze", "status": "pending", "description": "分析任务需求"},
            {"label": "执行任务", "agent": "execute", "status": "pending", "description": "执行主要任务"},
            {"label": "结果验证", "agent": "verify", "status": "pending", "description": "验证执行结果"}
        ]
    }
    
    return workflows.get(workflow_type, workflows["general"])


async def execute_single_agent(
    agent_name: str,
    session_data: Dict[str, Any],
    input_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    执行单个 Agent
    
    这里应该调用实际的 Agent 实现。
    目前返回模拟结果，实际应该：
    1. 根据 agent_name 导入对应的 Agent 类
    2. 创建 AgentState
    3. 调用 Agent.execute()
    4. 返回结果
    """
    # TODO: 实际实现应该这样：
    # from app.agents.dataset_ingest import DatasetIngestAgent
    # agent = DatasetIngestAgent()
    # state = AgentState(project_id="...", data={...})
    # result = await agent.execute(state)
    
    # 模拟执行
    await asyncio.sleep(1)  # 模拟处理时间
    
    # 根据 agent 名称返回不同的模拟结果
    results = {
        "ingest": {"data_path": "/path/to/data", "file_count": 100},
        "preprocess": {"processed_count": 100, "format": "png"},
        "augment": {"augmented_count": 300, "methods": ["flip", "rotate"]},
        "label": {"labeled_count": 100, "confidence": 0.95},
        "curate": {"selected_count": 80, "quality_score": 0.9},
        "config": {"config_file": "train_config.yaml"},
        "train": {"training_job_id": "job_12345", "status": "started"},
        "registry": {"model_id": "model_67890", "version": "v1.0"}
    }
    
    result_data = results.get(agent_name, {"message": f"Agent {agent_name} executed"})
    
    return {
        "success": True,
        "agent": agent_name,
        "data": result_data,
        "message": f"{agent_name} 执行成功"
    }
