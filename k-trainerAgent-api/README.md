# K-Trainer Agent System

基于LangGraph和多Agent架构的自动化LoRA训练系统，实现从单张参考图到完整训练集的自动化流程。

## 🎯 项目概述

K-Trainer Agent System 是一个智能化的AI训练平台后端，专注于：
- 📸 **单图启动**：仅需一张高质量参考图即可开始
- 🎨 **画风保持**：通过图像编辑模型（如SeeDream 4.0）保持原图画风
- 🤖 **全自动流程**：从数据预处理到模型训练的端到端自动化
- 🔄 **工作流编排**：基于LangGraph的状态机管理

## 🏗️ 系统架构

```
K-Trainer Agent System
├── Orchestrator (LangGraph编排器)
├── Dataset Ingest Agent (数据接入)
├── Image Preprocess Agent (图片预处理)
├── Dataset Augmentation Agent (数据扩增)
├── Auto Labeling Agent (自动打标)
├── Dataset Curation Agent (数据整理)
├── Training Config Agent (配置生成)
├── Training Launcher Agent (训练启动)
└── Model Registry Agent (模型注册)
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.9+
- CUDA 11.8+ (用于GPU训练)
- Redis (用于Celery任务队列)
- PostgreSQL (可选，用于持久化存储)

### 2. 安装依赖

```bash
# 克隆项目
cd d:\k-trainerAgent

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
# 复制环境变量模板
copy .env.example .env

# 编辑 .env 文件，配置必要的服务
```

### 4. 启动服务

```bash
# 启动Redis (如果使用Docker)
docker run -d -p 6379:6379 redis

# 启动Celery Worker (新终端)
celery -A app.core.celery worker --loglevel=info

# 启动主应用
python main.py
```

服务将运行在 `http://localhost:8000`

## 📡 API接口

### 项目管理

- `POST /api/v1/projects/create` - 创建新项目（上传参考图）
- `GET /api/v1/projects/list` - 列出所有项目
- `GET /api/v1/projects/{project_id}` - 获取项目详情
- `DELETE /api/v1/projects/{project_id}` - 删除项目

### 工作流控制

- `POST /api/v1/workflow/start/{project_id}` - 启动工作流
- `POST /api/v1/workflow/pause/{project_id}` - 暂停工作流
- `POST /api/v1/workflow/retry/{project_id}` - 重试失败阶段
- `GET /api/v1/workflow/status/{project_id}` - 获取工作流状态

### 系统状态

- `GET /api/v1/status/health` - 健康检查
- `GET /api/v1/status/system` - 系统资源状态
- `GET /api/v1/status/gpu` - GPU状态

## 🔧 配置说明

### 关键环境变量

```env
# LLM配置
OPENAI_API_KEY=your-key  # 用于LLM决策
VLM_SERVICE_URL=http://localhost:8081  # VLM服务地址

# 图像生成服务 (SeeDream 4.0)
IMAGE_GEN_SERVICE_URL=http://localhost:8080
IMAGE_GEN_API_KEY=your-key

# 训练平台
TRAINING_API_URL=http://localhost:8082
TRAINING_API_KEY=your-key

# 存储路径
STORAGE_ROOT=/data/k-trainer
```

## 🗂️ 项目结构

```
k-trainerAgent/
├── app/
│   ├── agents/          # Agent模块
│   │   ├── base.py     # 基础Agent类
│   │   ├── orchestrator.py  # LangGraph编排器
│   │   └── ...         # 各个功能Agent
│   ├── api/            # API接口
│   │   └── v1/
│   │       ├── endpoints/
│   │       └── router.py
│   ├── core/           # 核心配置
│   │   ├── config.py
│   │   └── logging.py
│   ├── services/       # 服务层
│   │   ├── image.py
│   │   ├── vlm.py
│   │   └── training.py
│   └── schemas/        # 数据模型
├── main.py            # 主入口
├── requirements.txt   # 依赖清单
└── .env.example      # 环境变量模板
```

## 🔄 工作流程

1. **上传阶段**：用户上传单张参考图
2. **预处理阶段**：
   - 图片质量增强（超分辨率）
   - 多版本裁切（portrait/half_body/full_body）
   - 画风信息提取（VLM分析）
3. **扩增阶段**：
   - 生成10个角色配置
   - 每个角色生成多个姿态/场景
   - 使用参考图+风格描述保持画风一致
4. **打标阶段**：
   - 自动生成caption
   - 确保触发词一致性
5. **整理阶段**：
   - Train/Val数据集划分
   - 文件组织和重命名
6. **配置阶段**：
   - 根据数据集大小自动调整超参数
   - 生成训练配置文件
7. **训练阶段**：
   - 调用训练平台API
   - 监控训练进度
8. **注册阶段**：
   - 模型验证
   - 生成使用示例

## 🔌 与前端集成

前端项目（`d:\k-trainer`）可以通过以下方式与本系统集成：

```javascript
// 创建项目
const formData = new FormData();
formData.append('file', imageFile);
formData.append('project_name', 'My Character');

const response = await fetch('http://localhost:8000/api/v1/projects/create', {
    method: 'POST',
    body: formData
});

// 获取工作流状态
const status = await fetch(`http://localhost:8000/api/v1/workflow/status/${projectId}`);
```

## 🛠️ 开发指南

### 添加新Agent

1. 在 `app/agents/` 创建新文件
2. 继承 `BaseAgent` 类
3. 实现 `execute()` 和 `get_tools()` 方法
4. 在 Orchestrator 中添加节点

### 扩展服务

1. 在 `app/services/` 添加服务模块
2. 实现具体的业务逻辑
3. 在Agent中调用服务

## 📝 TODO

- [ ] 实现数据库模型层
- [ ] 添加WebSocket支持（实时状态推送）
- [ ] 实现实际的VLM/图像生成服务集成
- [ ] 添加用户认证系统
- [ ] 实现训练监控和日志流
- [ ] 添加模型版本管理
- [ ] Docker容器化部署
- [ ] 添加单元测试

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

[MIT License](LICENSE)
