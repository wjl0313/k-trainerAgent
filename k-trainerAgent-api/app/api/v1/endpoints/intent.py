"""
Intent Analysis Endpoint
智能意图识别接口
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional, List
from pydantic import BaseModel
from loguru import logger

from app.agents.intent_analysis import IntentAnalysisAgent
from app.agents.base import AgentState
from app.core.config import settings

router = APIRouter()


class IntentRequest(BaseModel):
    """意图分析请求"""
    message: str
    context: Optional[dict] = None


class IntentResponse(BaseModel):
    """意图分析响应"""
    intent_type: str
    confidence: float
    reasoning: str
    needs_config: bool
    action_keywords: Optional[list] = None
    possible_intents: Optional[list] = None
    suggested_response: Optional[str] = None
    extracted_params: Optional[dict] = None


@router.post("/analyze-intent", response_model=IntentResponse)
async def analyze_intent(
    message: str = Form(...),
    images: Optional[List[UploadFile]] = File(None)
):
    """
    分析用户意图
    
    返回：
    - intent_type: 'question', 'chat', 'train', 'clean', 'learn'
    - needs_config: 是否需要跳转到配置页面
    - suggested_response: 如果是问题/聊天，返回建议的回复
    """
    try:
        logger.info(f"Analyzing intent for: {message[:100]}...")
        
        # 处理图片
        image_info = []
        if images:
            for img in images:
                content = await img.read()
                image_info.append({
                    "filename": img.filename,
                    "size": len(content),
                    "content_type": img.content_type
                })
        
        # 创建 Intent Analysis Agent
        # 尝试使用 DeepSeek（如果配置了）
        llm = None
        if settings.DEEPSEEK_API_KEY:
            try:
                from langchain_openai import ChatOpenAI
                llm = ChatOpenAI(
                    model=settings.DEEPSEEK_MODEL or "deepseek-chat",
                    openai_api_key=settings.DEEPSEEK_API_KEY,
                    openai_api_base=settings.DEEPSEEK_API_URL or "https://api.deepseek.com/v1",
                    temperature=0.3
                )
            except Exception as e:
                logger.warning(f"Failed to initialize DeepSeek LLM: {str(e)}")
        
        agent = IntentAnalysisAgent(llm=llm)
        
        # 创建状态
        state = AgentState(
            project_id="intent_analysis",
            data={
                "user_message": message,
                "user_images": image_info
            }
        )
        
        # 执行分析
        result_state = await agent.execute(state)
        
        if result_state.status == "failed":
            raise HTTPException(status_code=500, detail=result_state.error)
        
        intent_data = result_state.data.get("intent", {})
        
        return IntentResponse(**intent_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in analyze_intent: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/smart-route")
async def smart_route(
    message: str = Form(...),
    images: Optional[List[UploadFile]] = File(None)
):
    """
    智能路由接口
    
    分析用户意图并决定：
    1. 直接对话回复
    2. 跳转到功能配置页面
    3. 启动工作流
    """
    try:
        # 先分析意图
        intent_result = await analyze_intent(message=message, images=images)
        
        response_data = {
            "action": None,  # 'reply', 'config', 'workflow'
            "intent": intent_result.dict()
        }
        
        # 记录意图分析结果
        logger.info(f"Intent analysis: type={intent_result.intent_type}, needs_config={intent_result.needs_config}, confidence={intent_result.confidence}")
        logger.info(f"Reasoning: {intent_result.reasoning}")
        logger.info(f"Action keywords: {intent_result.action_keywords}")
        
        # 工具类型（train/clean/learn）应该总是进入配置页面
        if intent_result.intent_type in ['train', 'clean', 'learn']:
            # 工具功能总是需要配置
            logger.info(f"Routing to config page for tool: {intent_result.intent_type}")
            response_data["action"] = "config"
            response_data["function_type"] = intent_result.intent_type
        elif intent_result.needs_config:
            # 其他需要配置的类型
            logger.info(f"Routing to config page: {intent_result.intent_type}")
            response_data["action"] = "config"
            response_data["function_type"] = intent_result.intent_type
        elif intent_result.intent_type in ['question', 'chat']:
            # 直接对话
            logger.info("Routing to chat/reply mode")
            response_data["action"] = "reply"
            
            # 如果有建议回复，使用它；否则调用对话 Agent
            if intent_result.suggested_response:
                response_data["reply"] = intent_result.suggested_response
            else:
                # 调用 DeepSeek Chat Agent 生成回复
                from app.agents.deepseek_chat import DeepSeekChatAgent
                
                chat_agent = DeepSeekChatAgent(
                    api_key=settings.DEEPSEEK_API_KEY,
                    api_url=settings.DEEPSEEK_API_URL
                )
                
                # 处理图片（如果有）
                image_list = []
                if images:
                    for img in images:
                        await img.seek(0)  # 重置文件指针
                        content = await img.read()
                        import base64
                        image_base64 = base64.b64encode(content).decode('utf-8')
                        image_list.append({
                            "type": "image",
                            "data": image_base64
                        })
                
                chat_state = AgentState(
                    project_id="chat",
                    data={
                        "message": message,
                        "images": image_list
                    }
                )
                
                chat_result = await chat_agent.execute(chat_state)
                
                if chat_result.status == "completed":
                    response_data["reply"] = chat_result.data.get("response", "无法生成回复")
                else:
                    response_data["reply"] = "抱歉，处理您的问题时出现错误。"
        else:
            # 默认进入对话模式（安全回退）
            logger.warning(f"Unclear intent, defaulting to reply mode: {intent_result.intent_type}")
            response_data["action"] = "reply"
            response_data["reply"] = "我理解了。让我们继续对话..."
        
        logger.info(f"Final action: {response_data['action']}")
        return response_data
        
    except Exception as e:
        logger.error(f"Error in smart_route: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
