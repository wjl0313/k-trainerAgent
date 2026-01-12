"""
Chat endpoint for DeepSeek conversation
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import List, Optional
import httpx
from loguru import logger

from app.agents.deepseek_chat import DeepSeekChatAgent
from app.agents.base import AgentState
from app.core.config import settings

router = APIRouter()


@router.post("/chat")
async def chat(
    message: str = Form(...),
    images: Optional[List[UploadFile]] = File(None)
):
    """
    Chat endpoint for DeepSeek conversation with image support
    Uses DeepSeekChatAgent for intelligent responses
    
    Args:
        message: User message text
        images: Optional list of image files
    
    Returns:
        AI response
    """
    try:
        # Initialize DeepSeek Agent
        agent = DeepSeekChatAgent(
            api_key=settings.DEEPSEEK_API_KEY,
            api_url=settings.DEEPSEEK_API_URL
        )
        
        # Prepare image data
        image_bytes = []
        image_info = []
        if images:
            for img in images:
                content = await img.read()
                image_bytes.append(content)
                image_info.append({
                    "filename": img.filename,
                    "content_type": img.content_type,
                    "size": len(content)
                })
                logger.info(f"Received image: {img.filename} ({len(content)} bytes)")
        
        # Create agent state
        state = AgentState(
            project_id="chat_session",
            data={
                "message": message,
                "images": image_bytes
            }
        )
        
        # Execute agent
        result = await agent.execute(state)
        
        if result.status == "completed":
            response_text = result.data.get("response", "无法生成回复")
            
            # 如果有图片，添加图片接收确认
            if image_info:
                response_text = f"[已接收 {len(image_info)} 张图片]\n\n{response_text}"
            
            return {
                "response": response_text,
                "status": "success",
                "image_count": len(image_info)
            }
        else:
            # 如果 Agent 执行失败，返回友好的错误信息
            logger.warning(f"Agent execution failed: {result.error}")
            return {
                "response": f"抱歉，处理您的请求时遇到问题。{result.error if settings.DEBUG else '请稍后重试。'}",
                "status": "error"
            }
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/deepseek")
async def chat_with_deepseek(
    message: str = Form(...),
    images: Optional[List[UploadFile]] = File(None)
):
    """
    Direct DeepSeek API integration endpoint using DeepSeekChatAgent
    
    This endpoint will call DeepSeek API when properly configured
    """
    try:
        # Initialize DeepSeek Agent
        agent = DeepSeekChatAgent(
            api_key=settings.DEEPSEEK_API_KEY,
            api_url=settings.DEEPSEEK_API_URL
        )
        
        # Prepare image data
        image_bytes = []
        if images:
            for img in images:
                content = await img.read()
                image_bytes.append(content)
                logger.info(f"Loaded image: {img.filename} ({len(content)} bytes)")
        
        # Create agent state
        state = AgentState(
            project_id="chat_session",
            data={
                "message": message,
                "images": image_bytes
            }
        )
        
        # Execute agent
        result = await agent.execute(state)
        
        if result.status == "completed":
            return {
                "response": result.data.get("response", "无法生成回复"),
                "status": "success"
            }
        else:
            return {
                "response": f"错误：{result.error}",
                "status": "error"
            }
        
    except Exception as e:
        logger.error(f"Error calling DeepSeek API: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/status")
async def get_chat_status():
    """
    Get chat service status
    """
    deepseek_configured = settings.DEEPSEEK_API_KEY is not None and settings.DEEPSEEK_API_KEY != ""
    
    return {
        "status": "running",
        "service": "K-Trainer Agent Chat",
        "version": "1.0.0",
        "deepseek_configured": deepseek_configured,
        "api_url": settings.DEEPSEEK_API_URL,
        "model": settings.DEEPSEEK_MODEL
    }
