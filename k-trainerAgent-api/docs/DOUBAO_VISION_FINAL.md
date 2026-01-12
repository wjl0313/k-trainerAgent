# 豆包视觉 API 最终实现方案

## ✅ 已修复并根据官方示例实现

基于用户提供的火山引擎官方 SDK 示例，已完成正确实现。

## 核心修改

### 1. 使用正确的 API 端点

**之前（错误）**:
```python
response = await client.responses.create(...)  # ❌ 不存在的 API
```

**现在（正确）**:
```python
response = await client.chat.completions.create(...)  # ✅ 官方 API
```

### 2. 使用标准消息格式

**官方格式**（类似 OpenAI）:
```python
messages=[
    {
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {
                    "url": "data:image/png;base64,..."  # 或 https://...
                }
            },
            {
                "type": "text",
                "text": "请描述这张图片"
            }
        ]
    }
]
```

### 3. 使用标准响应格式

```python
# 提取响应内容
content = response.choices[0].message.content
```

## 完整实现

### doubao_vision.py

```python
from pathlib import Path
from typing import Optional
import base64
from volcenginesdkarkruntime import AsyncArk


def image_to_base64_url(image_path: Path) -> str:
    """将图片转换为 base64 data URL"""
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    ext = image_path.suffix.lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.gif': 'image/gif'
    }
    mime_type = mime_types.get(ext, 'image/png')
    
    base64_data = base64.b64encode(image_data).decode('utf-8')
    return f"data:{mime_type};base64,{base64_data}"


async def generate_image_caption(
    image_path: Path,
    prompt: str,
    api_key: str,
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
    model: str = "doubao-seed-1-8-251228"
) -> Optional[str]:
    """
    使用豆包多模态模型生成图像描述
    基于官方 chat.completions API
    """
    try:
        # 初始化异步客户端
        client = AsyncArk(
            base_url=base_url,
            api_key=api_key
        )
        
        # 将图片转换为 base64 data URL
        image_data_url = image_to_base64_url(image_path)
        
        # 调用 chat.completions API（官方推荐）
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_data_url
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        # 提取响应文本（标准 OpenAI 格式）
        if response and response.choices and len(response.choices) > 0:
            content = response.choices[0].message.content
            if content:
                return content.strip()
        
        return None
        
    except Exception as e:
        print(f"[ERROR] Failed to generate caption: {str(e)}")
        return None
```

## 配置说明

### 默认配置

```python
# config.py
DOUBAO_VISION_MODEL: str = "doubao-seed-1-8-251228"
```

### 环境变量

```bash
# .env
SEEDDREAM_API_KEY=your-api-key-here
DOUBAO_VISION_MODEL=doubao-seed-1-8-251228
```

### 推理接入点 ID

注意：`doubao-seed-1-8-251228` 是**推理接入点 ID**，不是模型名称。

获取方法：
1. 访问 [火山引擎 Ark 控制台](https://console.volcengine.com/)
2. 进入**推理接入点**管理
3. 创建或查看现有接入点
4. 复制接入点 ID（形如 `doubao-seed-1-8-251228`）

## 测试方法

### 1. 重启服务

```bash
cd d:\k-trainerAgent
# 停止服务 (Ctrl+C)
python main.py
```

### 2. 上传图片并打标

1. 上传 5 张或以上图片
2. 点击"✨ 自动打标"按钮
3. 查看日志输出

### 3. 预期日志

**成功**:
```
[INFO] Starting auto-labeling for 8 images in project proj_xxxxx
[INFO] Labeling image: pose_01.png
[SUCCESS] Generated caption for pose_01.png: A character in white outfit...
[INFO] Labeling image: pose_02.png
[SUCCESS] Generated caption for pose_02.png: The person is wearing...
...
[INFO] Auto-labeling completed: 8 success, 0 failed
[SUCCESS] All 8 images have been labeled. Ready for training.
```

**失败**:
```
[ERROR] Failed to generate caption: Error code: 404 - ModelNotOpen
```
→ 需要在控制台激活模型或创建推理接入点

## 关键修改对比

| 项目 | 之前 | 现在 |
|------|------|------|
| API 端点 | `responses.create()` | `chat.completions.create()` ✅ |
| 消息字段 | `input` | `messages` ✅ |
| 图片类型 | `input_image` | `image_url` ✅ |
| 文本类型 | `input_text` | `text` ✅ |
| 响应格式 | `response.output.text` | `response.choices[0].message.content` ✅ |
| 图片传输 | `file://` 路径 → base64 | base64 data URL ✅ |
| 模型 | `doubao-seed-1-6-251015` | `doubao-seed-1-8-251228` ✅ |

## 官方示例对比

### 官方示例（用户提供）
```python
from volcenginesdkarkruntime import Ark

client = Ark(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=os.environ.get("ARK_API_KEY"),
)

response = client.chat.completions.create(
    model="doubao-seed-1-8-251228",
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "https://ark-project.tos-cn-beijing.ivolces.com/images/view.jpeg"
                    },
                },
                {"type": "text", "text": "这是哪里？"},
            ],
        }
    ],
)

print(response.choices[0])
```

### 我们的实现（异步版本）
```python
from volcenginesdkarkruntime import AsyncArk

client = AsyncArk(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=api_key
)

response = await client.chat.completions.create(
    model="doubao-seed-1-8-251228",
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image_data_url  # base64 编码
                    }
                },
                {"type": "text", "text": prompt}
            ]
        }
    ]
)

content = response.choices[0].message.content
```

## 常见问题

### Q1: 为什么使用异步版本？

FastAPI 端点本身是异步的，使用 `AsyncArk` 可以避免阻塞。

### Q2: 可以使用图片 URL 吗？

可以！如果图片在网络上，可以直接使用 URL：
```python
"image_url": {"url": "https://example.com/image.jpg"}
```

### Q3: 如何切换模型？

修改 `.env` 文件：
```bash
DOUBAO_VISION_MODEL=your-endpoint-id
```

### Q4: 推理接入点 ID 在哪里找？

1. 登录火山引擎控制台
2. 进入 Ark 平台
3. 查看**推理接入点**列表
4. 每个接入点都有唯一的 ID

## 参考资料

- 火山引擎 Ark 控制台: https://console.volcengine.com/
- volcenginesdkarkruntime SDK 文档
- OpenAI Chat Completions API（格式类似）
