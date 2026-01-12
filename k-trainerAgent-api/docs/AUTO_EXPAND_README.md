# 自动扩展数据集功能

## 功能说明

此功能允许用户上传单张角色图片，系统会自动使用豆包 SeedDream 4.5 API（图生图模式）生成 4 张不同姿态和场景的训练图片。

**关键特性**：
- ✅ 使用上传的图片作为参考
- ✅ 保持角色外观和画风一致
- ✅ 只改变姿态、场景和构图
- ✅ 自动跳过被内容审核过滤的图片

## 架构

```
k-trainer Frontend (8188)
    ↓ 上传图片
k-trainerAgent (8000) API
    ↓ 调用豆包 SeedDream API
豆包 SeeDream 4.0 (云端)
    ↓ 返回生成的图片
k-trainerAgent 下载并保存
    ↓ 返回图片 URL
k-trainer Frontend 显示
```

**不需要 K-Storyboard**，完全独立运行！

## 配置

### 1. 环境变量（可选）

系统已内置默认的豆包 API Key，**可以直接使用，无需配置**。

如果需要使用自己的 API Key，可以：

1. 复制 `.env.example` 到 `.env`：
   ```bash
   copy .env.example .env
   ```

2. 编辑 `.env` 文件，添加你的 API Key：
   ```env
   SEEDDREAM_API_KEY=你的API密钥
   SEEDDREAM_API_URL=https://ark.cn-beijing.volces.com/api/v3
   SEEDDREAM_MODEL=doubao-seedream-4-0-250828
   ```

如果不设置，会使用默认的密钥（已内置）。

### 2. 提示词模板

在 `app/api/v1/endpoints/training.py` 中可以自定义提示词：

```python
prompt_templates = [
    "保持角色外观和画风不变，改为站立姿态，全身像，正面视角，简洁背景",
    "保持角色外观和画风不变，改为坐姿，半身像，放松的姿态，室内场景",
    "保持角色外观和画风不变，改为特写肖像，脸部细节清晰，柔和光影",
    "保持角色外观和画风不变，改为动态姿势，四分之三侧面，户外背景，自然光线"
]
```

**重要**：提示词必须强调"保持角色外观和画风不变"，这样才能确保生成的图片与参考图一致。

## 启动服务

### 只需要 2 个服务！

**Terminal 1: k-trainerAgent (8000)**
```bash
cd d:\k-trainerAgent
python main.py
```

**Terminal 2: k-trainer Frontend (8188)**
```bash
cd d:\k-trainer\frontend
npm run serve
```

## 使用流程

### 完整流程（1 张图 -> 训练）

1. **上传图片**
   - 在浏览器打开 `http://localhost:8188`
   - 进入训练配置页面
   - 上传 1 张角色图片

2. **自动扩展**
   - 点击 "🚀 自动扩展数据集"
   - 等待生成（约 40-80 秒）
   - 生成 4 张不同姿态/场景的图片

3. **自动打标**
   - 点击 "✨ 自动打标"
   - 等待 DeepSeek 分析图片（约 20-40 秒）
   - 为每张图片生成英文 caption 描述

4. **开始训练**
   - （可选）点击 "⚙️ 训练设置" 调整参数
   - 点击 "▶️ 开始训练"
   - 等待训练完成

## 生成的图片存储位置

**项目目录结构**（按照训练规范）：

```
d:\k-trainer\datasets\projects\proj_xxxxxxxx\
├── original_xxxxx.jpg          # 原始上传图片
└── 10_Role_001\                # 角色 1 (Repeat=10)
    ├── pose_01_xxxxx.png       # 生成的图片
    ├── pose_01_xxxxx.txt       # 对应的 caption 文件
    ├── pose_02_xxxxx.png
    ├── pose_02_xxxxx.txt
    └── ...
```

**访问 URL**：
- 原始图片：`http://localhost:8000/projects/proj_xxxxxxxx/original_xxxxx.jpg`
- 生成图片：`http://localhost:8000/projects/proj_xxxxxxxx/10_Role_001/pose_01_xxxxx.png`

**本地路径**：
- `d:\k-trainer\datasets\projects\proj_xxxxxxxx\`

**关键点**：
- ✅ 原始图片保留在项目根目录
- ✅ 生成图片直接保存在 `10_Role_001/` 目录
- ✅ 每张图片都有对应的 `.txt` caption 文件（自动打标生成）
- ✅ 目录命名遵循训练规范（`10_Role_001` 表示 Repeat=10）
- ✅ 简化的目录结构，更易于管理

## 故障排查

### 问题：生成失败

**检查日志中的错误信息：**

1. **网络错误** - 检查网络连接，确保能访问豆包 API
2. **内容审核失败** - 某些图片被过滤是正常的，系统会自动跳过并继续生成其他图片
3. **API 密钥无效** - 检查 `.env` 文件中的 API Key

### 问题：部分图片被过滤

这是正常现象！豆包 API 有内容安全审核机制，某些姿态或场景可能触发审核。系统会：
- ✅ 自动跳过被过滤的图片
- ✅ 继续生成其他图片
- ✅ 只要有至少 1 张成功即可

**建议**：
- 如果经常被过滤，可以修改提示词，避免敏感词汇
- 生成 3 张图片也足够进行训练（最少需要 5 张总数）

### 问题：图片无法显示

1. 检查 `k-trainerAgent` 是否正在运行
2. 检查浏览器控制台是否有 CORS 错误
3. 确认图片文件已保存到本地目录

## 技术细节

- **API**: FastAPI
- **图像生成**: 豆包 SeedDream 4.5（图生图模式）
- **参考图片**: 通过 base64 编码传递给 API
- **图片格式**: PNG
- **图片尺寸**: 2K (约 1024x1536，3:4 比例)
- **并发生成**: 串行（避免 API 限流）
- **超时设置**: 120 秒
- **内容审核**: 自动跳过被过滤的图片

## 扩展

如果需要生成更多图片或修改参数，编辑 `training.py`：

```python
# 增加到 8 张
prompt_templates = [
    # ... 添加更多提示词
]

# 修改图片尺寸
payload = {
    'size': '4K',  # 可选: 2K, 4K
    # ...
}
```
