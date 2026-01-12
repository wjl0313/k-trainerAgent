"""
豆包多模态 API 调用工具
使用 doubao-vision 模型进行图像理解和描述生成
基于官方 volcenginesdkarkruntime SDK
"""
import os
import base64
from pathlib import Path
from typing import Optional
from volcenginesdkarkruntime import AsyncArk


def image_to_base64_url(image_path: Path) -> str:
    """
    将图片转换为 base64 data URL
    
    Args:
        image_path: 图片文件路径
        
    Returns:
        base64 编码的 data URL
    """
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    # 获取图片扩展名
    ext = image_path.suffix.lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.gif': 'image/gif'
    }
    mime_type = mime_types.get(ext, 'image/png')
    
    # 转换为 base64
    base64_data = base64.b64encode(image_data).decode('utf-8')
    
    # 返回 data URL 格式
    return f"data:{mime_type};base64,{base64_data}"


async def generate_image_caption(
    image_path: Path,
    prompt: str,
    api_key: str,
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
    model: str = "doubao-seed-1-8-251228"
) -> Optional[str]:
    """
    使用豆包多模态模型生成图像描述（异步版本）
    基于官方 chat.completions API
    
    Args:
        image_path: 图片文件路径
        prompt: 提示词
        api_key: 豆包 API Key
        base_url: API 基础 URL
        model: 模型名称（默认：doubao-seed-1-8-251228）
        
    Returns:
        生成的图像描述文本，失败返回 None
    """
    try:
        # 初始化异步客户端（支持高并发）
        client = AsyncArk(
            base_url=base_url,
            api_key=api_key,
            timeout=60.0,  # 60秒超时
            max_retries=2  # 最多重试2次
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
            ],
            timeout=60.0  # 单个请求60秒超时
        )
        
        # 提取响应文本（标准 OpenAI 格式）
        if response and response.choices and len(response.choices) > 0:
            content = response.choices[0].message.content
            if content:
                return content.strip()
        
        print(f"[WARNING] Unexpected response format: {response}")
        return None
        
    except Exception as e:
        print(f"[ERROR] Failed to generate caption: {str(e)}")
        return None


async def batch_generate_captions(
    image_paths: list[Path],
    prompt: str,
    api_key: str,
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
    model: str = "doubao-seed-1-8-251228"
) -> dict[str, str]:
    """
    批量生成图像描述（异步版本）
    
    Args:
        image_paths: 图片文件路径列表
        prompt: 提示词
        api_key: 豆包 API Key
        base_url: API 基础 URL
        model: 模型名称
        
    Returns:
        字典，key 为图片文件名，value 为生成的描述
    """
    results = {}
    
    for img_path in image_paths:
        print(f"[INFO] Processing {img_path.name}...")
        caption = await generate_image_caption(
            image_path=img_path,
            prompt=prompt,
            api_key=api_key,
            base_url=base_url,
            model=model
        )
        
        if caption:
            results[img_path.name] = caption
            print(f"[SUCCESS] Generated caption for {img_path.name}")
        else:
            print(f"[ERROR] Failed to generate caption for {img_path.name}")
    
    return results
