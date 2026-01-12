# 豆包视觉 API 正确实现方式

## 更新说明

根据官方示例代码，已重新实现豆包视觉 API 调用。

## 关键变化

### 1. 使用官方 SDK

**之前**: 使用 `requests` 库直接调用 HTTP API
```python
import requests
response = requests.post(api_url, headers=headers, json=payload)
```

**现在**: 使用官方 `volcenginesdkarkruntime` SDK
```python
from volcenginesdkarkruntime import AsyncArk

client = AsyncArk(
    base_url='https://ark.cn-beijing.volces.com/api/v3',
    api_key=api_key
)

response = await client.responses.create(...)
```

### 2. 使用 responses API

**之前**: 调用 `/chat/completions` 端点
```python
api_url = f"{base_url}/chat/completions"
```

**现在**: 使用 SDK 的 `responses.create()` 方法
```python
response = await client.responses.create(
    model=model,
    input=[...]
)
```

### 3. 图片路径格式

**之前**: Base64 编码
```python
base64_image = base64.b64encode(image_data).decode('utf-8')
url = f"data:image/jpeg;base64,{base64_image}"
```

**现在**: 使用 `file://` 协议（本地文件路径）
```python
absolute_path = str(image_path.resolve())
file_url = f"file://{absolute_path}"
```

### 4. 消息格式

**之前**: 
```json
{
  "type": "image_url",
  "image_url": {"url": "data:image/jpeg;base64,..."}
}
```

**现在**:
```json
{
  "type": "input_image",
  "image_url": "file:///path/to/image.png"
}
```

### 5. 异步调用

所有函数都改为异步（async/await）:
```python
async def generate_image_caption(...):
    response = await client.responses.create(...)
```

## 完整示例

```python
from pathlib import Path
from volcenginesdkarkruntime import AsyncArk

async def generate_caption(image_path: Path, prompt: str, api_key: str):
    # 初始化客户端
    client = AsyncArk(
        base_url='https://ark.cn-beijing.volces.com/api/v3',
        api_key=api_key
    )
    
    # 构建文件路径
    absolute_path = str(image_path.resolve())
    file_url = f"file://{absolute_path}"
    
    # 调用 API
    response = await client.responses.create(
        model="doubao-seed-1-6-251015",
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_image",
                        "image_url": file_url
                    },
                    {
                        "type": "input_text",
                        "text": prompt
                    }
                ]
            }
        ]
    )
    
    # 提取结果
    if response and hasattr(response, 'output'):
        return response.output.text.strip()
    return None
```

## 配置模型

### 默认模型

```python
# config.py
DOUBAO_VISION_MODEL: str = "doubao-seed-1-6-251015"
```

### 可选模型

根据官方文档，以下模型可用：
- `doubao-seed-1-6-251015` - Seed 1.6 版本（官方示例使用）
- `doubao-vision-pro-32k` - 通用视觉理解
- `doubao-vision-lite-32k` - 轻量级版本

## 模型激活

如果遇到 `ModelNotOpen` 错误：

1. 访问 [火山引擎 Ark 控制台](https://console.volcengine.com/)
2. 进入**模型服务**或**Ark 模型广场**
3. 搜索并激活对应模型
4. 重启服务

## 在 training.py 中使用

```python
from app.utils.doubao_vision import generate_image_caption

# 在异步端点中
@router.post("/auto-label")
async def auto_label_images(request: LabelRequest):
    # ...
    
    for img_path in image_files:
        # 异步调用
        caption = await generate_image_caption(
            image_path=img_path,
            prompt=prompt,
            api_key=api_key,
            base_url=settings.SEEDDREAM_API_URL,
            model=settings.DOUBAO_VISION_MODEL
        )
        
        # 处理结果
        if caption:
            # 保存标注
            pass
```

## 测试方法

1. **重启服务**（重要！）
   ```bash
   cd d:\k-trainerAgent
   python main.py
   ```

2. **上传图片并点击自动打标**

3. **查看日志输出**
   ```
   [INFO] Labeling image: pose_01.png
   [SUCCESS] Generated caption for pose_01.png: ...
   ```

## 常见问题

### Q: 为什么要使用 file:// 而不是 base64？

官方 SDK 支持本地文件路径，这样可以：
- 避免 base64 编码的开销
- 减少内存使用
- 简化代码逻辑

### Q: 必须使用异步吗？

是的，官方 SDK 使用 `AsyncArk` 客户端，必须在异步环境中使用。FastAPI 的端点已经是异步的，所以可以直接使用 `await`。

### Q: 如何切换模型？

修改 `.env` 文件：
```bash
DOUBAO_VISION_MODEL=doubao-vision-pro-32k
```

然后重启服务。

## 参考资料

- 官方示例代码（用户提供）
- 火山引擎 Ark 平台文档: https://www.volcengine.com/docs/82379
- volcenginesdkarkruntime SDK 文档
