"""调用豆包视觉模型 API 的图片标注脚本"""
import os
import base64
import requests
from pathlib import Path
from PIL import Image
import io
import json

# ==================== 配置区域 ====================
# 豆包 API 配置
ARK_API_KEY = "01620405-9067-4141-a7ff-d569df09b03e"
ARK_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"

# 提示词文件路径
PROMPT_FILE = "prompt.txt"

# 图片压缩配置
IMAGE_SIZE_LIMIT = 80 * 1024  # 80KB

# 其他选项
MAX_TOKENS = 1000
SKIP_EXISTING = True
SUPPORTED_FORMATS = [".jpg", ".jpeg", ".png", ".webp", ".gif"]
# ==================================================


def compress_and_encode_image(image_path, max_size=IMAGE_SIZE_LIMIT):
    """压缩图片并编码为 base64，确保不超过大小限制"""
    img = Image.open(image_path)
    
    # 转换为 RGB
    if img.mode != 'RGB':
        img = img.convert('RGB')
    
    # 初始质量
    quality = 85
    
    while quality > 10:
        # 压缩图片到内存
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=quality, optimize=True)
        img_data = buffer.getvalue()
        
        # 编码为 base64
        b64_data = base64.b64encode(img_data).decode('utf-8')
        
        # 检查大小
        if len(b64_data) <= max_size:
            return b64_data
        
        # 如果还是太大，降低质量或缩小尺寸
        if quality > 50:
            quality -= 10
        else:
            # 缩小图片尺寸
            width, height = img.size
            img = img.resize((int(width * 0.8), int(height * 0.8)), Image.Resampling.LANCZOS)
            quality = 85
    
    # 最后尝试：大幅缩小
    buffer = io.BytesIO()
    img.thumbnail((800, 800), Image.Resampling.LANCZOS)
    img.save(buffer, format='JPEG', quality=60, optimize=True)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def caption_image(image_path, model_id, prompt):
    """调用豆包视觉 API 为图片生成描述"""
    
    # 压缩并编码图片
    base64_image = compress_and_encode_image(image_path)
    
    # 构建请求
    headers = {
        "Authorization": f"Bearer {ARK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 豆包 API 的消息格式
    payload = {
        "model": model_id,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ],
        "max_tokens": MAX_TOKENS
    }
    
    try:
        response = requests.post(
            ARK_API_URL,
            headers=headers,
            data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
            timeout=120
        )
        response.raise_for_status()
        
        result = response.json()
        caption = result["choices"][0]["message"]["content"]
        return caption
    
    except Exception as e:
        print(f"❌ 处理失败: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   响应内容: {e.response.text}")
        return None


def process_images(image_dir, model_id, prompt):
    """批量处理图片文件夹（包括所有子文件夹）"""
    
    image_dir = Path(image_dir)
    if not image_dir.exists():
        print(f"❌ 图片文件夹不存在: {image_dir}")
        return
    
    # 递归获取所有支持的图片文件（包括子文件夹）
    image_files = []
    for ext in SUPPORTED_FORMATS:
        image_files.extend(image_dir.rglob(f"*{ext}"))
        image_files.extend(image_dir.rglob(f"*{ext.upper()}"))
    
    image_files = sorted(set(image_files))
    
    if not image_files:
        print(f"❌ 在 {image_dir} 及其子文件夹中没有找到支持的图片文件")
        return
    
    print(f"📁 找到 {len(image_files)} 张图片（包括子文件夹）")
    print(f"🚀 开始处理...\n")
    
    success_count = 0
    for i, image_path in enumerate(image_files, 1):
        relative_path = image_path.relative_to(image_dir)
        print(f"[{i}/{len(image_files)}] 处理: {relative_path}")
        
        # 检查是否已存在描述文件
        txt_path = image_path.with_suffix('.txt')
        if SKIP_EXISTING and txt_path.exists():
            print(f"   ⏭️  跳过（已存在描述文件）")
            continue
        
        # 生成描述
        caption = caption_image(image_path, model_id, prompt)
        
        if caption:
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(caption)
            print(f"   ✅ 已保存: {txt_path.name}")
            success_count += 1
        else:
            print(f"   ❌ 生成失败")
        
        print()
    
    print(f"\n🎉 完成！成功处理 {success_count}/{len(image_files)} 张图片")


if __name__ == "__main__":
    print("=" * 60)
    print("🖼️  豆包视觉模型图片标注工具")
    print("=" * 60)
    
    # 检查 API Key
    if not ARK_API_KEY or ARK_API_KEY == "YOUR_ARK_API_KEY":
        print("❌ 请先设置 ARK_API_KEY")
        print()
        print("获取 API Key 的步骤：")
        print("1. 访问火山引擎控制台")
        print("2. 创建 API Key")
        print("3. 在脚本中替换 ARK_API_KEY 的值")
        print()
        exit(1)
    
    print(f"API 地址: {ARK_API_URL}")
    print("=" * 60)
    print()
    
    # 模型选择
    models = {
        "1": {
            "name": "doubao-seed-1-6-vision (推荐)",
            "id": "doubao-seed-1-6-vision-250815"
        },
        "2": {
            "name": "doubao-1-5-vision-pro",
            "id": "doubao-1-5-vision-pro-250328"
        },
        "3": {
            "name": "doubao-vision-pro",
            "id": "doubao-vision-pro-32k"
        },
        "4": {
            "name": "doubao-vision-lite",
            "id": "doubao-vision-lite-32k"
        }
    }
    
    print("请选择模型:")
    for key, model in models.items():
        print(f"  {key}. {model['name']}")
    print()
    
    model_choice = input("请输入模型序号 (直接回车使用默认): ").strip()
    
    if not model_choice:
        model_choice = "1"
    
    if model_choice not in models:
        print(f"❌ 无效的选择，使用默认模型")
        model_choice = "1"
    
    selected_model = models[model_choice]
    selected_model_id = selected_model["id"]
    
    print(f"✅ 已选择: {selected_model['name']}")
    print(f"   模型ID: {selected_model_id}")
    print()
    
    # 读取提示词
    try:
        with open(PROMPT_FILE, 'r', encoding='utf-8') as f:
            prompt = f.read().strip()
        print(f"✅ 已加载提示词文件: {PROMPT_FILE}")
        print(f"   提示词长度: {len(prompt)} 字符")
    except FileNotFoundError:
        prompt = "请详细描述这张图片的内容，包括物体、动作、场景、光线和构图。"
        print(f"⚠️  未找到 {PROMPT_FILE}，使用默认提示词")
    print()
    
    # 让用户输入图片文件夹路径
    image_dir = input("📁 请输入图片文件夹路径: ").strip()
    
    # 去除可能的引号
    image_dir = image_dir.strip('"').strip("'")
    
    if not image_dir:
        print("❌ 未输入路径，程序退出")
        exit(1)
    
    print()
    process_images(image_dir, selected_model_id, prompt)
