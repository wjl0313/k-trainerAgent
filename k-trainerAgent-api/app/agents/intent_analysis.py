"""
Intent Analysis Agent
使用 LLM 智能分析用户意图，决定对话流程
"""
from typing import Dict, Any, Optional
from loguru import logger
from pydantic import BaseModel, Field

from .base import BaseAgent, AgentState


class IntentResult(BaseModel):
    """意图分析结果"""
    intent_type: str = Field(description="意图类型: 'question', 'train', 'clean', 'learn', 'chat'")
    confidence: float = Field(description="置信度 0-1", ge=0, le=1)
    reasoning: str = Field(description="推理过程")
    needs_config: bool = Field(description="是否需要配置页面")
    action_keywords: Optional[list] = Field(default=None, description="检测到的行动关键词")
    possible_intents: Optional[list] = Field(default=None, description="可能的意图列表（按概率排序）")
    suggested_response: Optional[str] = Field(default=None, description="建议的回复（对于问题类）")
    extracted_params: Optional[Dict[str, Any]] = Field(default=None, description="提取的参数")


class IntentAnalysisAgent(BaseAgent):
    """
    意图分析 Agent
    
    使用 LLM 分析用户输入，判断：
    1. 用户是在提问 → 直接对话回答
    2. 用户想使用工具 → 跳转到配置页面
    3. 用户的具体意图（训练/清洗/学习/其他）
    """
    
    def __init__(self, llm=None):
        super().__init__("IntentAnalysisAgent")
        self.llm = llm
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        分析用户意图
        
        Input state.data:
            - user_message: str - 用户消息
            - user_images: list - 用户图片（可选）
            - context: dict - 对话上下文（可选）
        
        Output state.data:
            - intent: IntentResult - 意图分析结果
        """
        try:
            user_message = state.data.get("user_message", "")
            user_images = state.data.get("user_images", [])
            
            logger.info(f"Analyzing intent for message: {user_message[:100]}...")
            
            # 使用 LLM 分析意图
            intent_result = await self._analyze_intent(user_message, user_images)
            
            # 保存结果
            state.data["intent"] = intent_result.dict()
            state.status = "completed"
            
            logger.info(f"Intent analysis result: {intent_result.intent_type} (confidence: {intent_result.confidence})")
            
        except Exception as e:
            logger.error(f"Error in intent analysis: {str(e)}")
            state.error = str(e)
            state.status = "failed"
        
        return state
    
    async def _analyze_intent(self, message: str, images: list) -> IntentResult:
        """使用 LLM 分析用户意图"""
        
        # 构建分析提示
        system_prompt = """你是一个专业的意图分析助手，精确判断用户是否想使用具体工具。

可用的功能工具：
1. **智能训练 (train)**: 训练 AI 模型、LoRA、DreamBooth、微调、fine-tune
2. **数据清洗 (clean)**: 数据集处理、去重、格式化、质量筛选
3. **学习辅助 (learn)**: 学习教程、了解概念、获取帮助

关键判断标准：

✅ **需要工具配置 (needs_config=true)** 的情形：
- 明确说“帮我/请帮我/我想/开始” + 动作词（训练/清洗/处理）
- 表达要执行具体任务，如“训练一个模型”、“清洗数据集”
- 学习类请求，如“学习XX训练”、“教我如何XX” → 使用学习工具
- 带有行动意图，而不是单纯询问

❌ **不需要配置 (needs_config=false)** 的情形：
- 问问题：“什么是...”、“怎么...”、“为什么...”、“区别是...”
- 寻求解释：“介绍一下...”、“说明...”
- 闲聊：“你好”、“谢谢”
- 单纯咨询能力：“你能做什么”

重要：
1. 严格区分 “问问题” 和 “做事情”
2. 只有明确要执行任务才设置 needs_config=true
3. 不确定时，选择 needs_config=false

示例：
❌ "什么是 LoRA？" → {"intent_type": "question", "needs_config": false}
❌ "LoRA 和 DreamBooth 有什么区别？" → {"intent_type": "question", "needs_config": false}
❌ "你能帮我做什么？" → {"intent_type": "chat", "needs_config": false}
✅ "帮我训练一个 LoRA 模型" → {"intent_type": "train", "needs_config": true}
✅ "我想训练模型" → {"intent_type": "train", "needs_config": true}
✅ "请清洗数据集" → {"intent_type": "clean", "needs_config": true}
✅ "开始训练" → {"intent_type": "train", "needs_config": true}
✅ "学习lora训练" → {"intent_type": "learn", "needs_config": true}
✅ "教我如何训练" → {"intent_type": "learn", "needs_config": true}
"""

        user_prompt = f"""用户输入：{message}

{'用户还上传了 ' + str(len(images)) + ' 张图片' if images else '用户没有上传图片'}

请仔细分析用户是否想执行具体任务，然后返回 JSON 格式：

{{
    "intent_type": "question|chat|train|clean|learn",
    "confidence": 0.0-1.0,
    "reasoning": "详细说明判断依据，如：'用户使用了行动词帮我，明确要执行训练任务'",
    "needs_config": true/false,
    "action_keywords": ["list", "of", "detected", "keywords"],
    "possible_intents": [
        {{"type": "train", "probability": 0.9}},
        {{"type": "question", "probability": 0.1}}
    ],
    "suggested_response": "如果 needs_config=false，给出简短回复"
}}

注意：
1. action_keywords: 提取用户输入中的关键行动词（如：["帮我", "训练", "LoRA"]）
2. possible_intents: 按概率排序的可能意图列表
3. needs_config: 只有明确要执行任务才设为 true
"""

        try:
            if self.llm:
                # 使用配置的 LLM
                from langchain_core.messages import HumanMessage, SystemMessage
                
                messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt)
                ]
                
                logger.debug(f"Calling LLM for intent analysis...")
                response = await self.llm.ainvoke(messages)
                result_text = response.content
                logger.debug(f"LLM response: {result_text[:200]}...")
                
                # 解析 JSON
                import json
                import re
                
                # 提取 JSON（可能被包在代码块中）
                json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
                if json_match:
                    result_text = json_match.group(1)
                else:
                    # 尝试找到第一个 JSON 对象
                    json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
                    if json_match:
                        result_text = json_match.group(0)
                
                result_dict = json.loads(result_text)
                return IntentResult(**result_dict)
            
            else:
                # 回退到规则方法（如果没有 LLM）
                return self._fallback_rule_based_analysis(message, images)
        
        except Exception as e:
            logger.warning(f"LLM analysis failed, using rule-based fallback: {str(e)}")
            return self._fallback_rule_based_analysis(message, images)
    
    def _fallback_rule_based_analysis(self, message: str, images: list) -> IntentResult:
        """规则方法回退（当 LLM 不可用时）"""
        text = message.lower()
        original_text = message  # 保留原始文本用于关键词提取
        
        # 问题指示词
        question_indicators = ['什么', '为什么', '如何', '怎么', '是什么', '有什么', '吗', '？', '?', 
                              'what', 'why', 'how', 'is', 'are', 'can you explain', '区别']
        is_question = any(indicator in text for indicator in question_indicators)
        
        # 明确的行动词（扩展版）
        action_verbs = [
            '帮我', '请帮我', '我想', '我要', '要', '开始', '启动', '执行', '进行', '运行',
            '给我', '帮忙', '处理', '创建', '生成',
            'help me', 'start', 'run', 'execute', 'do', 'create', 'i want', 'i need'
        ]
        has_action = any(verb in text for verb in action_verbs)
        
        # 提取行动关键词
        detected_keywords = [verb for verb in action_verbs if verb in text]
        
        # 如果是问题且没有明确行动词 → 对话
        if is_question and not has_action:
            return IntentResult(
                intent_type='question',
                confidence=0.8,
                reasoning='检测到问题指示词，无明确行动意图',
                needs_config=False,
                action_keywords=[],
                suggested_response='这是一个问题，我来回答...'
            )
        
        # 检测训练相关
        train_keywords = ['训练', '模型', 'lora', 'dreambooth', '微调', 'train', 'fine-tune']
        detected_train_kw = [kw for kw in train_keywords if kw in text]
        
        if detected_train_kw:
            # 如果有行动词，高置信度
            if has_action:
                all_keywords = detected_keywords + detected_train_kw
                return IntentResult(
                    intent_type='train',
                    confidence=0.8,
                    reasoning=f'检测到训练相关关键词: {detected_train_kw} 和行动词: {detected_keywords}',
                    needs_config=True,
                    action_keywords=all_keywords,
                    possible_intents=[{'type': 'train', 'probability': 0.8}]
                )
            # 单独的工具词，也认为是要使用工具（较低置信度）
            elif text.strip() in train_keywords:
                return IntentResult(
                    intent_type='train',
                    confidence=0.7,
                    reasoning=f'用户仅输入工具关键词 "{text.strip()}"，推测为简洁的任务指令',
                    needs_config=True,
                    action_keywords=detected_train_kw,
                    possible_intents=[{'type': 'train', 'probability': 0.7}, {'type': 'question', 'probability': 0.3}]
                )
        
        # 检测清洗相关
        clean_keywords = ['清洗', '去重', '数据集', '数据处理', 'clean', 'dataset']
        detected_clean_kw = [kw for kw in clean_keywords if kw in text]
        
        if detected_clean_kw:
            if has_action:
                all_keywords = detected_keywords + detected_clean_kw
                return IntentResult(
                    intent_type='clean',
                    confidence=0.8,
                    reasoning=f'检测到清洗相关关键词: {detected_clean_kw} 和行动词: {detected_keywords}',
                    needs_config=True,
                    action_keywords=all_keywords,
                    possible_intents=[{'type': 'clean', 'probability': 0.8}]
                )
            elif text.strip() in clean_keywords:
                return IntentResult(
                    intent_type='clean',
                    confidence=0.7,
                    reasoning=f'用户仅输入工具关键词 "{text.strip()}"，推测为简洁的任务指令',
                    needs_config=True,
                    action_keywords=detected_clean_kw,
                    possible_intents=[{'type': 'clean', 'probability': 0.7}, {'type': 'question', 'probability': 0.3}]
                )
        
        # 检测学习相关（优先级最高，因为"学习XX"本身就是使用学习工具）
        learn_keywords = ['学习', '教程', '教我', 'tutorial', 'learn', 'teach me']
        detected_learn_kw = [kw for kw in learn_keywords if kw in text]
        
        if detected_learn_kw:
            # "学习"本身就是行动词，所以只要检测到就应该进入学习工具
            all_keywords = detected_keywords + detected_learn_kw
            # 检查是否有其他内容（如"学习lora训练"）
            has_content = len(text.strip()) > 2 and not text.strip() in learn_keywords
            
            if has_content or has_action:
                return IntentResult(
                    intent_type='learn',
                    confidence=0.85,
                    reasoning=f'检测到学习相关关键词: {detected_learn_kw}，用户想使用学习工具了解相关内容',
                    needs_config=True,
                    action_keywords=all_keywords,
                    possible_intents=[{'type': 'learn', 'probability': 0.85}]
                )
            else:
                # 单独的"学习"
                return IntentResult(
                    intent_type='learn',
                    confidence=0.7,
                    reasoning=f'用户仅输入工具关键词 "{text.strip()}"，推测为简洁的任务指令',
                    needs_config=True,
                    action_keywords=detected_learn_kw,
                    possible_intents=[{'type': 'learn', 'probability': 0.7}, {'type': 'question', 'probability': 0.3}]
                )
        
        # 默认：普通对话
        return IntentResult(
            intent_type='chat',
            confidence=0.5,
            reasoning='未检测到明确工具使用意图，保持对话模式',
            needs_config=False,
            action_keywords=detected_keywords if detected_keywords else [],
            suggested_response=None
        )
    
    def get_tools(self) -> list:
        """意图分析不需要额外工具"""
        return []
