# 豆包多模态 API 使用说明

## 📦 功能概述

使用豆包（ByteDance）的 **doubao-seed-1-8-251228** 多模态模型进行图像理解和描述生成，用于自动为训练图片生成 caption 标注。

---

## 🔧 配置

### 1. 安装依赖

```bash
cd d:\k-trainerAgent
pip install volcengine-python-sdk[ark]
```

### 2. 配置 API Key

在 `.env` 文件中配置：

```env
SEEDDREAM_API_KEY=01620405-9067-4141-a7ff-d569df09b03e
```

---

## 🚀 使用方法

### 方式1: 通过 API 端点

#### 1. 启动服务

```bash
cd d:\k-trainerAgent
python main.py
```

#### 2. 调用打标接口

**请求**:
```bash
POST http://localhost:8000/api/v1/training/auto-label
Content-Type: application/json

{
  "project_id": "proj_abc12345",
  "trigger_word": "zimg_char_role_001"
}
```

**响应**:
```json
{
  "success": true,
  "project_id": "proj_abc12345",
  "labeled_count": 4,
  "failed_count": 0,
  "total_images": 4,
  "message": "成功为 4 张图片生成了标注"
}
```

---

### 方式2: 独立 Python 脚本

#### 测试单张图片

```bash
cd d:\k-trainerAgent
python test_doubao_vision.py --mode single --image path/to/your/image.png
```

#### 批量测试

```bash
# 1. 创建测试目录并放入图片
mkdir test_images
# 将测试图片放入 test_images/ 目录

# 2. 运行批量测试
python test_doubao_vision.py --mode batch
```

---

### 方式3: 在代码中使用

```python
from pathlib import Path
from app.utils.doubao_vision import generate_image_caption

# 配置
api_key = "01620405-9067-4141-a7ff-d569df09b03e"
prompt = "请为这幅图像撰写一个不超过 250 个单词的稳定扩散提示。请勿提及图像的分辨率。请勿使用任何含糊不清的表述。"

# 生成描述
caption = generate_image_caption(
    image_path=Path("image.png"),
    prompt=prompt,
    api_key=api_key,
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    model="doubao-seed-1-8-251228"
)

if caption:
    print(f"生成的描述: {caption}")
    # 保存到 .txt 文件
    Path("image.txt").write_text(caption, encoding='utf-8')
```

---

## 📝 API 参数说明

### generate_image_caption()

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| `image_path` | `Path` | 图片文件路径 | - |
| `prompt` | `str` | 提示词 | - |
| `api_key` | `str` | 豆包 API Key | - |
| `base_url` | `str` | API 基础 URL | `https://ark.cn-beijing.volces.com/api/v3` |
| `model` | `str` | 模型名称 | `doubao-seed-1-8-251228` |

**返回值**: `str | None` - 生成的描述文本，失败返回 `None`

---

## 🎯 提示词模板

### Stable Diffusion 提示词（推荐）

```
请为这幅图像撰写一个不超过 250 个单词的稳定扩散提示。请勿提及图像的分辨率。请勿使用任何含糊不清的表述。
```

### 详细描述

```
请详细描述这张图片，包括：人物特征、服装、姿态、场景、光线、画风等。使用英文，不超过 200 个单词。
```

### 简洁标签

```
请用简洁的英文标签描述这张图片，格式：主体，特征1，特征2，...，画风。不超过 50 个单词。
```

---

## 📂 生成的文件结构

```
d:\k-trainer\datasets\projects\proj_abc12345\
└── 10_Role_001\
    ├── original_xxxxx.jpg
    ├── pose_01_xxxxx.png
    ├── pose_01_xxxxx.txt    # ← 生成的 caption
    ├── pose_02_xxxxx.png
    ├── pose_02_xxxxx.txt    # ← 生成的 caption
    └── ...
```

### Caption 格式

```
zimg_char_role_001, 1girl, long brown hair, blue eyes, standing, full body, outdoor, natural lighting, anime style, clean composition
```

---

## 🔍 响应格式解析

### 成功响应

豆包 API 返回的 `response.output` 可能有多种格式：

1. **有 text 属性**:
   ```python
   response.output.text
   ```

2. **字典格式**:
   ```python
   response.output['text']
   ```

3. **有 content 属性**:
   ```python
   response.output.content
   ```

4. **直接字符串**:
   ```python
   str(response.output)
   ```

工具函数 `generate_image_caption()` 会自动处理这些情况。

---

## ⚠️ 注意事项

1. **API Key**: 请确保使用有效的豆包 API Key
2. **图片格式**: 支持 PNG, JPG, JPEG, WEBP, GIF
3. **图片大小**: 建议不超过 10MB
4. **调用频率**: 注意 API 的限流策略
5. **错误处理**: 函数会捕获异常并返回 `None`

---

## 🐛 故障排查

### 问题1: 导入错误

```
ModuleNotFoundError: No module named 'volcenginesdkarkruntime'
```

**解决**: 安装依赖
```bash
pip install volcengine-python-sdk[ark]
```

### 问题2: API 调用失败

检查日志中的错误信息：
```
[ERROR] Failed to generate caption: ...
```

可能原因：
- API Key 无效或过期
- 网络连接问题
- 图片格式不支持
- API 限流

### 问题3: 响应格式异常

如果看到：
```
[WARNING] Unexpected response format: ...
```

说明 API 返回了新的响应格式，需要更新 `doubao_vision.py` 中的解析逻辑。

---

## 📊 性能

- **单张图片**: 约 2-5 秒
- **批量处理**: 串行处理，时间 = 单张时间 × 图片数量
- **并发**: 可以使用 `asyncio` 实现并发调用（需修改代码）

---

## 🔗 相关文档

- [豆包 API 文档](https://www.volcengine.com/docs/82379/1099475)
- [volcengine-python-sdk](https://github.com/volcengine/volcengine-python-sdk)

---

## 💡 最佳实践

1. **触发词**: 在生成的 caption 前添加训练触发词
   ```python
   full_caption = f"{trigger_word}, {caption}"
   ```

2. **批量处理**: 使用 `batch_generate_captions()` 函数

3. **错误重试**: 可以添加重试机制
   ```python
   for attempt in range(3):
       caption = generate_image_caption(...)
       if caption:
           break
       time.sleep(1)
   ```

4. **日志记录**: 启用详细日志以便调试
   ```python
   print(f"[INFO] Processing {img_path.name}...")
   ```

---

## ✅ 完整工作流

```
1. 上传图片
   ↓
2. 自动扩展 (SeedDream API)
   → 生成 4 张不同姿态的图片
   ↓
3. 自动打标 (Seed 多模态 API)
   → 为每张图片生成 caption 文件
   ↓
4. 开始训练
   → 使用图片 + caption 进行 LoRA 训练
```

---

**现在可以开始使用豆包多模态 API 进行自动打标了！** 🎉
