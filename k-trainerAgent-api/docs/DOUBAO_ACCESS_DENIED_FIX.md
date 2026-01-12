# 修复 AccessDenied 错误

## 问题原因

使用 `file://` 协议访问本地文件时，豆包 API 返回 403 AccessDenied 错误：
```
AccessDenied: The request failed because you do not have access to the requested resource.
```

## 解决方案

改用 **base64 编码 + 官方 SDK** 的组合方式：

### 之前（不工作）
```python
# 使用 file:// 协议
file_url = f"file://{absolute_path}"

response = await client.responses.create(
    model=model,
    input=[{
        "role": "user",
        "content": [{
            "type": "input_image",
            "image_url": file_url  # ❌ 导致 403 错误
        }]
    }]
)
```

### 现在（已修复）
```python
# 将图片转换为 base64 data URL
def image_to_base64_url(image_path: Path) -> str:
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    base64_data = base64.b64encode(image_data).decode('utf-8')
    return f"data:image/png;base64,{base64_data}"

# 使用 base64 编码的图片
image_data_url = image_to_base64_url(image_path)

response = await client.responses.create(
    model=model,
    input=[{
        "role": "user",
        "content": [{
            "type": "input_image",
            "image_url": image_data_url  # ✅ 使用 base64
        }]
    }]
)
```

## 技术细节

### 为什么 file:// 不工作？

1. **权限限制**: 豆包 API 在云端运行，无法访问客户端的本地文件系统
2. **安全原因**: 直接访问本地文件可能导致安全问题
3. **环境差异**: `file://` 协议主要用于浏览器或桌面应用，不适合 API 调用

### Base64 编码的优势

1. ✅ **跨平台**: 可以在任何环境中工作
2. ✅ **无需文件访问**: 将图片数据直接嵌入请求
3. ✅ **标准格式**: 符合 HTTP API 的常见做法
4. ✅ **兼容性好**: 所有视觉模型都支持 base64

### Base64 编码的注意事项

- **大小限制**: Base64 编码会增加约 33% 的数据大小
- **内存开销**: 需要将整个图片加载到内存
- **性能影响**: 编码/解码有一定开销（但对单张图片影响很小）

## 当前实现

### 完整的 generate_image_caption 函数

```python
async def generate_image_caption(
    image_path: Path,
    prompt: str,
    api_key: str,
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
    model: str = "doubao-seed-1-6-251015"
) -> Optional[str]:
    """使用豆包多模态模型生成图像描述（异步版本）"""
    try:
        # 1. 初始化客户端
        client = AsyncArk(
            base_url=base_url,
            api_key=api_key
        )
        
        # 2. 转换为 base64 data URL
        image_data_url = image_to_base64_url(image_path)
        
        # 3. 调用 API
        response = await client.responses.create(
            model=model,
            input=[{
                "role": "user",
                "content": [
                    {
                        "type": "input_image",
                        "image_url": image_data_url  # base64 编码
                    },
                    {
                        "type": "input_text",
                        "text": prompt
                    }
                ]
            }]
        )
        
        # 4. 提取响应
        if response and hasattr(response, 'output'):
            return response.output.text.strip()
        return None
        
    except Exception as e:
        print(f"[ERROR] Failed to generate caption: {str(e)}")
        return None
```

## 测试方法

**重启服务后测试**：

```bash
cd d:\k-trainerAgent
# 停止服务 (Ctrl+C)
python main.py
```

然后：
1. 上传图片
2. 点击"自动打标"
3. 查看日志，应该看到成功的输出

预期日志：
```
[INFO] Starting auto-labeling for 8 images in project proj_xxxxx
[INFO] Labeling image: pose_01.png
[SUCCESS] Generated caption for pose_01.png: A character in a white...
[SUCCESS] All 8 images have been labeled. Ready for training.
```

## 可能的其他错误

### 1. ModelNotOpen 错误
说明账号未激活该模型，需要：
- 访问火山引擎 Ark 控制台
- 激活 `doubao-seed-1-6-251015` 模型
- 或修改 `.env` 使用其他已激活的模型

### 2. InvalidAPIKey 错误
检查 API Key 是否正确：
```bash
# .env 文件
SEEDDREAM_API_KEY=your-actual-api-key-here
```

### 3. RateLimitExceeded 错误
API 调用频率超限，稍后重试或升级账号配额。

## 参考资料

- 官方 SDK 文档: volcenginesdkarkruntime
- 豆包 API 文档: https://www.volcengine.com/docs/82379
- Base64 编码标准: RFC 4648
