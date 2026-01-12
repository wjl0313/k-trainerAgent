# LangChain Agent 架构文档

## 🎯 架构概述

本系统使用 **LangChain + LangGraph** 构建智能 Agent 系统，采用多 Agent 协作模式。

```
用户输入
    ↓
IntentAnalysisAgent (LLM驱动)
    ├→ 意图: question/chat → DeepSeekChatAgent → 直接回复
    ├→ 意图: train/clean/learn → FunctionInteraction → 配置 → WorkflowExecution
    └→ 不确定 → 默认对话模式
    
WorkflowExecution
    ↓
OrchestratorAgent (LangGraph编排)
    ├→ 多个小Agent按工作流执行
    ├→ 每个Agent可独立重试
    └→ 状态持久化和检查点
```

## 📐 核心组件

### 1. IntentAnalysisAgent - 意图分析 (新增)

**位置**: `app/agents/intent_analysis.py`

**功能**: 使用 LLM 智能分析用户输入，判断用户真实意图

**使用 LangChain 组件**:
- `ChatOpenAI` - DeepSeek LLM
- `HumanMessage` / `SystemMessage` - 消息格式化

**工作原理**:
```python
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

class IntentAnalysisAgent(BaseAgent):
    def __init__(self, llm=None):
        self.llm = llm  # ChatOpenAI instance
    
    async def execute(self, state: AgentState):
        # 使用 LLM 分析用户意图
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        response = await self.llm.ainvoke(messages)
        # 解析结果并返回意图类型
```

**输出结果**:
```json
{
  "intent_type": "question|chat|train|clean|learn",
  "confidence": 0.8,
  "reasoning": "用户在询问概念，不是要执行任务",
  "needs_config": false,
  "suggested_response": "LoRA是一种参数高效的微调方法..."
}
```

**智能判断逻辑**:
1. 检测问题指示词（什么、为什么、如何）→ `question`
2. 检测明确行动词（帮我、开始、执行）→ 工具类型
3. 优先对话而不是工具调用（不确定时）
4. 考虑上下文和语义而不是简单关键词

### 2. DeepSeekChatAgent - 对话

**位置**: `app/agents/deepseek_chat.py`

**功能**: 处理用户问题和自然对话

**LangChain 集成**:
```python
from langchain_openai import ChatOpenAI

class DeepSeekChatAgent(BaseAgent):
    def __init__(self, api_key, api_url):
        self.client = ChatOpenAI(
            model="deepseek-chat",
            openai_api_key=api_key,
            openai_api_base=api_url
        )
    
    async def execute(self, state: AgentState):
        # 支持多模态（文本+图片）
        response = await self.client.ainvoke(messages)
```

### 3. OrchestratorAgent - 工作流编排

**位置**: `app/agents/orchestrator.py`

**功能**: 使用 LangGraph 编排多个 Agent，管理工作流状态

**LangGraph 架构**:
```python
from langgraph.graph import StateGraph, END
from langgraph.checkpoint import MemorySaver

class OrchestratorAgent(BaseAgent):
    def __init__(self):
        self.workflow = self._build_workflow()
        self.checkpointer = MemorySaver()  # 状态持久化
    
    def _build_workflow(self) -> StateGraph:
        workflow = StateGraph(WorkflowState)
        
        # 添加节点（每个节点是一个 Agent）
        workflow.add_node("ingest", self.ingest_node)
        workflow.add_node("preprocess", self.preprocess_node)
        workflow.add_node("augment", self.augment_node)
        workflow.add_node("label", self.label_node)
        workflow.add_node("curate", self.curate_node)
        workflow.add_node("config", self.config_node)
        workflow.add_node("train", self.train_node)
        
        # 添加边（定义流程）
        workflow.add_edge("ingest", "preprocess")
        workflow.add_edge("preprocess", "augment")
        workflow.add_edge("augment", "label")
        workflow.add_edge("label", "curate")
        workflow.add_edge("curate", "config")
        workflow.add_edge("config", "train")
        workflow.add_edge("train", END)
        
        workflow.set_entry_point("ingest")
        
        return workflow.compile(checkpointer=self.checkpointer)
```

**状态管理**:
```python
class WorkflowState(TypedDict):
    project_id: str
    current_stage: str
    stages_completed: List[str]
    data: Dict[str, Any]
    errors: List[Dict[str, str]]
    metadata: Dict[str, Any]
```

### 4. 具体功能 Agent

每个 Agent 继承 `BaseAgent`，职责单一：

**已实现**:
- `DatasetIngestAgent` - 数据接入
- `ImagePreprocessAgent` - 图片预处理
- `DatasetAugmentationAgent` - 数据增强
- `AutoLabelingAgent` - 自动标注
- `DatasetCurationAgent` - 数据筛选
- `TrainingConfigAgent` - 配置生成
- `TrainingLauncherAgent` - 训练启动
- `ModelRegistryAgent` - 模型注册

**Agent 基类**:
```python
class BaseAgent:
    def __init__(self, name: str):
        self.name = name
    
    async def execute(self, state: AgentState) -> AgentState:
        """每个 Agent 实现此方法"""
        raise NotImplementedError
    
    def get_tools(self) -> list:
        """返回 Agent 使用的工具"""
        return []
```

## 🔄 完整执行流程

### 场景 1: 用户提问

```
用户: "什么是 LoRA？"
    ↓
IntentAnalysisAgent
    ├─ LLM 分析: 这是问题，不是要执行任务
    └─ 返回: intent_type='question', needs_config=false
    ↓
DeepSeekChatAgent
    ├─ 生成回复: "LoRA (Low-Rank Adaptation) 是..."
    └─ 返回给用户
```

### 场景 2: 用户想训练模型

```
用户: "帮我训练一个 LoRA 模型"
    ↓
IntentAnalysisAgent
    ├─ LLM 分析: 明确的训练任务，需要配置
    └─ 返回: intent_type='train', needs_config=true
    ↓
FunctionInteraction (前端)
    ├─ 显示配置表单
    ├─ 用户填写参数
    └─ 提交配置
    ↓
WorkflowExecution API
    ↓
OrchestratorAgent (LangGraph)
    ├─ DatasetIngestAgent → 数据接入
    ├─ ImagePreprocessAgent → 预处理
    ├─ DatasetAugmentationAgent → 数据增强
    ├─ AutoLabelingAgent → 自动标注
    ├─ DatasetCurationAgent → 数据筛选
    ├─ TrainingConfigAgent → 配置生成
    ├─ TrainingLauncherAgent → 启动训练
    └─ ModelRegistryAgent → 模型注册
    ↓
完成
```

### 场景 3: 用户闲聊

```
用户: "你好"
    ↓
IntentAnalysisAgent
    ├─ LLM 分析: 普通寒暄
    └─ 返回: intent_type='chat', needs_config=false
    ↓
DeepSeekChatAgent
    └─ 返回: "你好！我是 AI 训练助手，我可以帮你..."
```

## 🛠️ LangChain 工具集成

### 当前使用的 LangChain 组件

1. **LLM 客户端**
   ```python
   from langchain_openai import ChatOpenAI
   
   llm = ChatOpenAI(
       model="deepseek-chat",
       openai_api_key=settings.DEEPSEEK_API_KEY,
       openai_api_base=settings.DEEPSEEK_API_URL,
       temperature=0.3
   )
   ```

2. **消息类型**
   ```python
   from langchain.schema import (
       HumanMessage,
       SystemMessage,
       AIMessage
   )
   ```

3. **LangGraph 工作流**
   ```python
   from langgraph.graph import StateGraph, END
   from langgraph.checkpoint import MemorySaver
   ```

### 未来可扩展的工具

1. **工具调用 (Tools)**
   ```python
   from langchain.tools import Tool
   
   tools = [
       Tool(
           name="dataset_info",
           func=get_dataset_info,
           description="获取数据集信息"
       ),
       Tool(
           name="model_list",
           func=list_models,
           description="列出可用模型"
       )
   ]
   ```

2. **记忆系统 (Memory)**
   ```python
   from langchain.memory import ConversationBufferMemory
   
   memory = ConversationBufferMemory(
       return_messages=True
   )
   ```

3. **检索增强 (RAG)**
   ```python
   from langchain.vectorstores import FAISS
   from langchain.embeddings import OpenAIEmbeddings
   
   vectorstore = FAISS.from_documents(
       documents,
       OpenAIEmbeddings()
   )
   ```

## 📊 Agent 通信协议

### AgentState 数据结构

```python
@dataclass
class AgentState:
    project_id: str              # 项目ID
    current_stage: str = ""      # 当前阶段
    status: str = "pending"      # pending/running/completed/failed
    data: Dict[str, Any] = field(default_factory=dict)       # 数据
    metadata: Dict[str, Any] = field(default_factory=dict)   # 元数据
    error: Optional[str] = None  # 错误信息
    
    def to_dict(self) -> Dict[str, Any]:
        """序列化"""
        return {...}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """反序列化"""
        return cls(...)
```

### Agent 间数据传递

```python
# Agent A 输出
state.data["preprocessed_images"] = [
    {"path": "/path/to/img1.png", "resolution": "512x512"},
    {"path": "/path/to/img2.png", "resolution": "512x512"}
]

# Agent B 输入
preprocessed = state.data.get("preprocessed_images", [])
```

## 🔐 安全性和错误处理

### 1. 输入验证

```python
from pydantic import BaseModel, Field, validator

class TrainRequest(BaseModel):
    dataset_path: str = Field(..., max_length=500)
    
    @validator('dataset_path')
    def validate_path(cls, v):
        # 防止路径遍历
        if '..' in v or v.startswith('/'):
            raise ValueError("Invalid path")
        return v
```

### 2. Agent 错误处理

```python
async def execute(self, state: AgentState) -> AgentState:
    try:
        result = await self.do_work()
        state.data["result"] = result
        state.status = "completed"
    except ValidationError as e:
        state.error = f"Validation error: {str(e)}"
        state.status = "failed"
    except Exception as e:
        logger.error(f"Agent {self.name} failed: {str(e)}")
        state.error = str(e)
        state.status = "failed"
    
    return state
```

### 3. LangGraph 检查点恢复

```python
# 保存检查点
checkpointer = MemorySaver()
workflow = workflow.compile(checkpointer=checkpointer)

# 从检查点恢复
state = workflow.get_state(config={"configurable": {"thread_id": "123"}})
```

## 📈 监控和日志

### 使用 LangSmith（可选）

```python
import os
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "your-api-key"
os.environ["LANGCHAIN_PROJECT"] = "k-trainer-agent"
```

### 自定义日志

```python
from loguru import logger

logger.add(
    "logs/agent_{time}.log",
    rotation="1 day",
    retention="7 days",
    level="INFO"
)

# Agent 中使用
logger.info(f"Agent {self.name} started")
logger.debug(f"State: {state.to_dict()}")
logger.error(f"Agent {self.name} failed: {error}")
```

## 🎓 最佳实践

### 1. Agent 设计原则

✅ **DO**:
- 单一职责：每个 Agent 只做一件事
- 幂等性：相同输入产生相同输出
- 明确输入输出：通过 AgentState 传递
- 错误处理：捕获异常并更新状态
- 日志记录：记录关键步骤

❌ **DON'T**:
- 不要创建"大而全"的 Agent
- 不要在 Agent 间直接通信（通过 state）
- 不要使用全局变量
- 不要忽略错误

### 2. LangGraph 工作流设计

✅ **DO**:
- 使用 LangGraph 管理复杂工作流
- 定义清晰的状态类型
- 使用检查点支持恢复
- 每个节点可独立测试

❌ **DON'T**:
- 不要过度嵌套工作流
- 不要在节点间创建循环依赖
- 不要忽略状态持久化

### 3. LLM 调用优化

✅ **DO**:
- 使用合适的 temperature（0.3-0.7）
- 设置超时和重试
- 缓存常见查询结果
- 监控 Token 使用量

❌ **DON'T**:
- 不要每次都调用 LLM（使用规则回退）
- 不要忽略 API 速率限制
- 不要在循环中调用 LLM

## 🔄 从旧架构迁移

### 旧架构（关键词匹配）
```javascript
// ❌ 硬编码关键词
const trainKeywords = ['训练', '模型', 'lora'];
if (trainKeywords.some(kw => text.includes(kw))) {
  return 'train';
}
```

### 新架构（AI 驱动）
```javascript
// ✅ LLM 智能分析
const result = await fetch('/intent/smart-route', {
  method: 'POST',
  body: formData
});

// AI 理解用户真实意图
// "什么是 LoRA？" → question（回答）
// "帮我训练 LoRA" → train（配置）
```

## 📚 相关文档

- [LangChain 官方文档](https://python.langchain.com/)
- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [DeepSeek API 文档](https://platform.deepseek.com/docs)
- `WORKFLOW_ARCHITECTURE.md` - 工作流架构
- `FUNCTION_INTERACTION_GUIDE.md` - 功能交互指南

---

**架构版本**: v2.0 (AI-Driven)  
**更新日期**: 2026-01-07  
**核心改进**: 从关键词匹配升级为 LLM 驱动的智能意图识别
