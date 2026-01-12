# 豆包视觉 API 修复说明

## 问题原因

之前的实现存在以下问题：
1. **错误的模型ID**: 使用了 `doubao-seed-1-6-251228`，该模型不存在
2. **错误的API端点**: 使用了 `responses.create()` 而非标准的 chat completions API
3. **硬编码的配置**: 模型名称在代码中硬编码，不便于配置

## 修复内容

### 1. 更新 API 调用实现 (doubao_vision.py)

**之前**:
- 使用 Ark SDK 的 `client.responses.create()`
- 使用错误的模型 `doubao-seed-1-6-251228`

**现在**:
- 使用标准的 HTTP requests 调用 `/chat/completions` 端点
- 使用正确的模型 `doubao-seed-1-6-vision-250815`
- 请求格式完全符合豆包 API 规范

### 2. 更新配置系统

**config.py**:
```python
DOUBAO_VISION_MODEL: str = "doubao-seed-1-6-vision-250815"
```

**.env.example**:
```bash
DOUBAO_VISION_MODEL=doubao-seed-1-6-vision-250815
```

### 3. 移除硬编码

**training.py**:
- 不再硬编码模型名称
- 使用 `settings.DOUBAO_VISION_MODEL`
- 使用 `settings.SEEDDREAM_API_URL`

## 可用的豆包视觉模型

根据 `image_caption_doubao.py` 参考实现，以下模型可用：

### 推荐配置（按激活难度排序）

1. **doubao-vision-pro-32k** (默认) ✅
   - 通用视觉理解模型
   - **通常默认已激活，无需额外开通**
   - 支持长文本输出（32k tokens）
   - 性能稳定可靠

2. **doubao-vision-lite-32k**
   - 轻量级版本
   - 速度快，成本低
   - 通常默认已激活

3. **doubao-1-5-vision-pro-250328**
   - 1.5 Pro 版本
   - 高级视觉理解能力
   - 可能需要在控制台激活

4. **doubao-seed-1-6-vision-250815**
   - Seed 1.6 版本的视觉模型
   - 最新模型，性能优秀
   - **需要在火山引擎 Ark 控制台激活**

### ⚠️ 模型激活说明

如果遇到 `ModelNotOpen` 错误，说明你的账号未激活该模型：
- **推荐方案**: 使用默认的 `doubao-vision-pro-32k`（已修改）
- **备选方案**: 依次测试 `doubao-vision-lite-32k` 等其他模型
- **最佳方案**: 访问火山引擎控制台激活最新模型

详细激活步骤请查看 `MODEL_ACTIVATION_GUIDE.md`

## API 端点说明

**正确的端点**: `https://ark.cn-beijing.volces.com/api/v3/chat/completions`

**请求格式**:
```json
{
  "model": "doubao-seed-1-6-vision-250815",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "image_url",
          "image_url": {
            "url": "data:image/jpeg;base64,{base64_image}"
          }
        },
        {
          "type": "text",
          "text": "请描述这张图片"
        }
      ]
    }
  ],
  "max_tokens": 1000
}
```

## 使用方法

### 方式1: 使用默认配置

直接调用，会使用配置中的默认模型：
```python
from app.utils.doubao_vision import generate_image_caption

caption = generate_image_caption(
    image_path=Path("image.jpg"),
    prompt="请描述这张图片",
    api_key="your-api-key"
)
```

### 方式2: 指定模型

```python
caption = generate_image_caption(
    image_path=Path("image.jpg"),
    prompt="请描述这张图片",
    api_key="your-api-key",
    model="doubao-1-5-vision-pro-250328"  # 使用其他模型
)
```

### 方式3: 通过环境变量配置

在 `.env` 文件中设置：
```bash
DOUBAO_VISION_MODEL=doubao-vision-pro-32k
```

## 测试方法

1. **重启服务**以加载新的代码
2. 上传 5 张或以上图片
3. 点击"✨ 自动打标"按钮
4. 检查日志，应该看到成功的标注输出

预期日志输出：
```
[INFO] Starting auto-labeling for 8 images in project proj_xxxxx
[INFO] Labeling image: image_001.png
[SUCCESS] Generated caption for image_001.png: ...
[SUCCESS] All 8 images have been labeled. Ready for training.
```

## 参考文件

- `image_caption_doubao.py` - 豆包视觉 API 的参考实现
- `doubao_vision.py` - 修复后的实现
- `config.py` - 配置管理
- `training.py` - 调用示例
