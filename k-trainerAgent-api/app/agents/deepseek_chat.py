"""
DeepSeek Chat Agent - Handles conversational AI interactions
"""
from typing import Dict, Any, List, Optional
from loguru import logger
import httpx
import base64
from pathlib import Path

from .base import BaseAgent, AgentState


class DeepSeekChatAgent(BaseAgent):
    """
    Agent for handling DeepSeek chat conversations with vision support
    """
    
    def __init__(self, api_key: Optional[str] = None, api_url: Optional[str] = None):
        super().__init__("DeepSeekChatAgent")
        self.api_key = api_key or self._get_api_key_from_env()
        self.api_url = api_url or "https://api.deepseek.com/v1/chat/completions"
        self.model = "deepseek-chat"
        
    def _get_api_key_from_env(self) -> Optional[str]:
        """Get API key from environment or config"""
        import os
        return os.getenv("DEEPSEEK_API_KEY")
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute chat with DeepSeek
        
        Args:
            state: AgentState with message and optional images
                   state.data should contain:
                   - message: str - User message
                   - images: List[bytes] - Optional image data
                   - context: List[Dict] - Optional conversation history
        
        Returns:
            AgentState with AI response in state.data["response"]
        """
        try:
            message = state.data.get("message", "")
            images = state.data.get("images", [])
            context = state.data.get("context", [])
            
            if not message:
                state.error = "No message provided"
                state.status = "failed"
                return state
            
            # Build messages for API call
            messages = self._build_messages(message, images, context)
            
            # Call DeepSeek API
            response = await self._call_api(messages)
            
            # Extract response
            if response and "choices" in response:
                ai_response = response["choices"][0]["message"]["content"]
                state.data["response"] = ai_response
                state.status = "completed"
                logger.info(f"DeepSeek response generated successfully")
            else:
                state.error = "Invalid API response"
                state.status = "failed"
                
        except Exception as e:
            logger.error(f"Error in DeepSeek chat: {str(e)}")
            state.error = str(e)
            state.status = "failed"
        
        return state
    
    def _build_messages(
        self, 
        message: str, 
        images: List[bytes], 
        context: List[Dict]
    ) -> List[Dict]:
        """Build message list for API call"""
        messages = []
        
        # Add context/history
        if context:
            messages.extend(context)
        
        # Build current message
        current_message = {
            "role": "user",
            "content": message
        }
        
        # Add images if present (for vision models)
        if images:
            # Convert images to base64
            image_contents = []
            for img_bytes in images:
                b64_image = base64.b64encode(img_bytes).decode('utf-8')
                image_contents.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{b64_image}"
                    }
                })
            
            # Structure for vision input
            current_message["content"] = [
                {"type": "text", "text": message},
                *image_contents
            ]
        
        messages.append(current_message)
        return messages
    
    async def _call_api(self, messages: List[Dict]) -> Optional[Dict]:
        """Call DeepSeek API"""
        if not self.api_key:
            logger.warning("DeepSeek API key not configured, using mock response")
            return self._mock_response(messages)
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "temperature": 0.7,
                        "max_tokens": 2000
                    }
                )
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPError as e:
            logger.error(f"HTTP error calling DeepSeek API: {str(e)}")
            # Fallback to mock
            return self._mock_response(messages)
        except Exception as e:
            logger.error(f"Error calling DeepSeek API: {str(e)}")
            return None
    
    def _mock_response(self, messages: List[Dict]) -> Dict:
        """Generate mock response for testing"""
        last_message = messages[-1]["content"]
        has_images = False
        image_count = 0
        
        if isinstance(last_message, list):
            # Extract text from structured content
            text_content = next(
                (item["text"] for item in last_message if item.get("type") == "text"),
                ""
            )
            # Check for images
            image_count = sum(1 for item in last_message if item.get("type") == "image_url")
            has_images = image_count > 0
        else:
            text_content = last_message
        
        # Generate contextual mock response
        response = ""
        
        # Handle image-related queries
        if has_images:
            response = "⚠️ 注意：当前使用模拟响应模式，无法实际分析图片内容。\n\n"
            
            # Try to give contextual responses based on the question
            if "什么" in text_content or "描述" in text_content or "看到" in text_content:
                response += "我看到您上传了图片。如需真正的图片分析功能，请配置 DeepSeek API Key。\n\n"
                response += "配置后，我可以帮您：\n"
                response += "- 识别图片中的物体和场景\n"
                response += "- 分析图片内容和细节\n"
                response += "- 回答关于图片的问题\n"
                response += "- 提供训练数据建议"
            elif "猫" in text_content or "狗" in text_content or "动物" in text_content:
                response += "我注意到您在询问图片中的动物。在模拟模式下，我无法真正识别图片内容。\n\n"
                response += "如果配置了 DeepSeek API，我可以：\n"
                response += "- 识别动物的种类和特征\n"
                response += "- 描述动物的行为和姿态\n"
                response += "- 分析图片的质量和构图\n"
                response += "- 给出训练数据标注建议"
            else:
                response += f"关于您的问题：「{text_content}」\n\n"
                response += "我收到了您上传的图片，但在模拟模式下无法进行实际分析。配置 DeepSeek API Key 后即可使用完整的图片理解功能。"
        
        # Handle text-only queries
        elif "训练" in text_content or "train" in text_content.lower():
            response = "我可以帮您进行智能训练。系统将自动配置参数、优化数据集并监控训练进度。\n\n"
            response += "主要功能包括：\n- 自动数据预处理\n- 智能参数调优\n- 实时训练监控\n- 模型性能评估"
        elif "清洗" in text_content or "clean" in text_content.lower():
            response = "数据清洗功能可以帮您去除重复数据、检查标注质量、统一数据格式。\n\n"
            response += "清洗步骤：\n- 检测重复项\n- 验证标注准确性\n- 统一格式规范\n- 过滤异常数据"
        elif "学习" in text_content or "learn" in text_content.lower():
            response = "我可以教您如何使用系统、最佳实践以及高级功能。\n\n"
            response += "学习资源：\n- 快速入门指南\n- 最佳实践文档\n- 常见问题解答\n- 高级功能教程"
        else:
            response = f"收到您的消息：「{text_content}」\n\n我会尽力帮助您。您可以：\n"
            response += "- 点击「智能训练」开始训练流程\n"
            response += "- 点击「数据清洗」处理数据集\n"
            response += "- 点击「学习」了解系统使用方法"
        
        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": response
                    },
                    "finish_reason": "stop"
                }
            ]
        }
    
    def get_tools(self) -> list:
        """Get tools for chat agent"""
        return [
            {
                "name": "smart_training",
                "description": "启动智能训练流程",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dataset_path": {"type": "string"},
                        "model_type": {"type": "string"}
                    }
                }
            },
            {
                "name": "data_cleaning",
                "description": "执行数据清洗",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dataset_path": {"type": "string"}
                    }
                }
            }
        ]
