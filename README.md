# K-Trainer Agent

AI 图像训练和标注管理系统，包含本地训练服务、远程 AI 服务和前端界面。

## 项目结构

```
k-trainerAgent/
├── k-trainer/              # 本地训练服务 (Windows)
│   ├── api/               # 训练管理 API
│   ├── frontend/          # 前端界面
│   └── main.py           # 主程序入口
│
├── k-trainerAgent-api/     # AI 服务 (Linux 服务器)
│   ├── app/              # 图片生成和打标 API
│   └── main.py           # 主程序入口
│
└── 服务架构.md            # 服务架构说明
```

## 服务架构

### 1. k-trainer API (localhost:8198)
- **运行环境**: 本地 Windows
- **功能**: 
  - 训练管理
  - 打开本地文件夹

### 2. k-trainerAgent-api (localhost:8000)
- **运行环境**: Linux 服务器
- **功能**:
  - AI 图片生成
  - AI 图片打标

### 3. 前端界面 (localhost:8080)
- **运行环境**: 本地 Windows
- **集成**:
  - AI 功能 → 连接 8000 端口
  - 本地文件管理 → 连接 8198 端口

## 快速开始

### 1. 安装 k-trainer (本地训练服务)

```bash
cd k-trainer
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 启动前端
cd frontend
npm install
npm run serve

# 启动后端
python main.py
```

### 2. 安装 k-trainerAgent-api (AI 服务)

```bash
cd k-trainerAgent-api
python -m venv venv
source venv/bin/activate  # Linux
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件配置必要参数

# 启动服务
python main.py
```

## 环境要求

- Python 3.8+
- Node.js 14+
- Git

## 提交到 GitHub

```bash
# 初始化仓库（如果还没有）
git init

# 添加文件
git add .

# 提交
git commit -m "first commit"

# 关联远程仓库
git remote add origin <your-github-repo-url>

# 推送
git branch -M main
git push -u origin main
```

## 注意事项

- 虚拟环境 (`venv/`) 和依赖包 (`node_modules/`) 已在 `.gitignore` 中排除
- 确保在本地配置好 `.env` 文件后再运行服务
- k-trainer 运行在 Windows，k-trainerAgent-api 运行在 Linux 服务器

## 许可证

MIT
