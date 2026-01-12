"""
Training endpoints for auto-expansion and training management
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Optional
import httpx
import uuid
import aiofiles
from pathlib import Path
import os
import base64
import json

from app.core.config import settings
from app.utils.doubao_vision import generate_image_caption

router = APIRouter()


class LabelRequest(BaseModel):
    """打标请求"""
    project_id: str
    trigger_word: Optional[str] = "zimg_char_role_001"

# 使用默认 API Key 如果环境变量未设置
DEFAULT_SEEDDREAM_API_KEY = '6a9e27ac-c792-4dc3-af9b-fff146a479b3'


def image_to_base64(image_path: Path) -> str:
    """将图片文件转换为 base64 编码"""
    with open(image_path, 'rb') as f:
        image_data = f.read()
        base64_str = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/png;base64,{base64_str}"


@router.post("/upload-multiple")
async def upload_multiple_images(files: List[UploadFile] = File(...)):
    """
    批量上传多张图片，创建项目目录
    用于手动上传5张或更多图片的场景
    """
    # 验证图片数量
    if len(files) < 5:
        raise HTTPException(400, "至少需要上传 5 张图片")
    
    # 生成项目 ID
    project_id = f"proj_{uuid.uuid4().hex[:8]}"
    print(f"[INFO] Created project: {project_id}")
    
    # 创建项目目录
    project_root = settings.TEMP_DIR / "projects" / project_id
    role_dir = project_root / "10_Role_001"
    
    print(f"[INFO] Creating directories for {len(files)} images...")
    role_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存所有图片
    saved_images = []
    
    try:
        for idx, file in enumerate(files, 1):
            # 验证文件类型
            if not file.content_type.startswith("image/"):
                print(f"[WARNING] Skipping non-image file: {file.filename}")
                continue
            
            # 生成文件名
            ext = file.filename.split('.')[-1] if '.' in file.filename else 'png'
            filename = f"manual_{idx:02d}_{uuid.uuid4().hex[:8]}.{ext}"
            file_path = role_dir / filename
            
            # 保存文件
            print(f"[INFO] Saving {filename}...")
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # 构造访问 URL
            image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{filename}"
            saved_images.append(image_url)
            
            print(f"[SUCCESS] Saved image {idx}/{len(files)}: {filename}")
        
        if len(saved_images) < 5:
            raise HTTPException(400, f"有效图片不足 5 张，实际保存了 {len(saved_images)} 张")
        
        print(f"[INFO] Successfully uploaded {len(saved_images)} images to project {project_id}")
        
        return {
            "success": True,
            "project_id": project_id,
            "project_path": str(project_root),
            "total_images": len(saved_images),
            "images": saved_images,
            "message": f"成功上传 {len(saved_images)} 张图片"
        }
        
    except Exception as e:
        import traceback
        print(f"[ERROR] Failed to upload images: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(500, f"上传失败: {str(e)}")


@router.post("/auto-expand")
async def auto_expand_dataset(
    file: UploadFile = File(None),
    project_id: str = Form(None),
    reference_filename: str = Form(None)
):
    """
    Auto-expand single image to 4 training images using SeeDream 4.5
    按照项目规范创建目录结构并保存图片
    
    支持两种模式：
    1. 新项目模式：上传新文件，创建新项目
    2. 继续扩展模式：使用已有项目中的图片作为参考
    
    目录结构:
    project_id/
      ├── raw/                    # 原始上传图片
      │   └── original.jpg
      └── 10_Role_001/           # 角色 1 (Repeat=10)
          └── augmented/
              ├── pose_01.jpg
              ├── pose_01.txt    # caption文件
              └── ...
    """
    # 模式1：上传新文件，创建新项目
    if file and file.filename:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(400, "File must be an image")
        
        # 生成项目 ID
        project_id = f"proj_{uuid.uuid4().hex[:8]}"
        print(f"[INFO] Created new project: {project_id}")
        
        # 打印存储配置信息
        print(f"[INFO] Storage TEMP_DIR: {settings.TEMP_DIR}")
        
        # 创建项目目录结构
        project_root = settings.TEMP_DIR / "projects" / project_id
        role_dir = project_root / "10_Role_001"  # Repeat=10, 第一个角色
        
        print(f"[INFO] Project root: {project_root}")
        print(f"[INFO] Role directory: {role_dir}")
        
        # 创建目录
        print(f"[INFO] Creating directories...")
        role_dir.mkdir(parents=True, exist_ok=True)
        print(f"[INFO] ✅ Directories created successfully")
        
        # 保存原始上传图片到 10_Role_001 目录
        original_filename = f"original_{file.filename}"
        raw_image_path = role_dir / original_filename
        
        print(f"[INFO] Saving original image to: {raw_image_path}")
        async with aiofiles.open(raw_image_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
    
    # 模式2：使用已有项目中的图片
    elif project_id and reference_filename:
        print(f"[INFO] Continue expanding in existing project: {project_id}")
        print(f"[INFO] Reference image: {reference_filename}")
        
        # 验证项目是否存在
        project_root = settings.TEMP_DIR / "projects" / project_id
        role_dir = project_root / "10_Role_001"
        raw_image_path = role_dir / reference_filename
        
        if not project_root.exists():
            raise HTTPException(404, f"项目不存在: {project_id}")
        
        if not raw_image_path.exists():
            raise HTTPException(404, f"参考图片不存在: {reference_filename}")
        
        print(f"[INFO] Using existing image: {raw_image_path}")
    
    else:
        raise HTTPException(400, "必须提供 file 或 (project_id + reference_filename)")
    
    # Preset prompt templates for character training dataset expansion
    # 中文提示词，保持画风一致，不同场景和姿态
    prompt_templates = [
        "保持角色外观、画风、色调、背景风格一致性，改为站立姿态，全身像，正面视角，简洁背景",
        "保持角色外观、画风、色调、背景风格一致性，改为坐姿，半身像，放松的姿态，室内场景",
        "保持角色外观、画风、色调、背景风格一致性，改为特写肖像，脸朝正面，脸部细节清晰",
        "保持角色外观、画风、色调、背景风格一致性，改为动态姿势，四分之三侧面，整体颜色改变色调不变"
    ]
    
    # 将参考图片转换为 base64
    print(f"[INFO] Converting reference image to base64...")
    reference_image_base64 = image_to_base64(raw_image_path)
    
    # 存储所有图片信息
    all_images = []
    
    # 如果是新项目模式，添加原始图片到列表
    if file and file.filename:
        original_image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{original_filename}"
        all_images.append({
            'url': original_image_url,
            'local_path': str(raw_image_path),
            'type': 'original',
            'prompt': '原始上传图片',
            'index': 0
        })
        print(f"[INFO] Original image added: {original_image_url}")
    
    # 如果是继续扩展模式，读取现有目录中的所有图片
    else:
        print(f"[INFO] Loading existing images from project...")
        existing_images = sorted(role_dir.glob("*.png")) + sorted(role_dir.glob("*.jpg")) + sorted(role_dir.glob("*.jpeg"))
        for idx, img_path in enumerate(existing_images):
            img_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{img_path.name}"
            all_images.append({
                'url': img_url,
                'local_path': str(img_path),
                'type': 'existing',
                'prompt': '现有图片',
                'index': idx
            })
        print(f"[INFO] Found {len(existing_images)} existing images")
    
    expanded_images = []
    
    try:
        # 获取 API 配置（优先使用环境变量，否则使用默认值）
        api_key = settings.SEEDDREAM_API_KEY or DEFAULT_SEEDDREAM_API_KEY
        api_url = settings.SEEDDREAM_API_URL
        model = settings.SEEDDREAM_MODEL
        
        print(f"[INFO] Using SeeDream API: {api_url}")
        print(f"[INFO] Model: {model}")
        
        # Generate 4 images using 豆包 SeeDream API directly
        async with httpx.AsyncClient(timeout=120.0) as client:
            for idx, prompt in enumerate(prompt_templates, 1):
                # 准备豆包 API 请求
                headers = {
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json'
                }
                
                # 使用参考图片进行图生图
                payload = {
                    'model': model,
                    'prompt': prompt,
                    'image': reference_image_base64,  # 参考图片 (base64)
                    'size': '2K',  # 3:4 比例
                    'watermark': False
                }
                
                try:
                    print(f"[INFO] Generating image {idx}/4 with prompt: {prompt[:50]}...")
                    
                    # 调用豆包 SeedDream API
                    response = await client.post(
                        f"{api_url}/images/generations",
                        json=payload,
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        # 检查返回数据
                        if 'data' in result and len(result['data']) > 0:
                            image_url = result['data'][0].get('url')
                            
                            if image_url:
                                # 下载图片到本地
                                print(f"[INFO] Downloading image from {image_url[:50]}...")
                                img_response = await client.get(image_url, timeout=30)
                                
                                if img_response.status_code == 200:
                                    # 保存图片到 10_Role_001/ 目录（不需要 augmented 子目录）
                                    filename = f"pose_{idx:02d}_{uuid.uuid4().hex[:8]}.png"
                                    local_path = role_dir / filename
                                    
                                    async with aiofiles.open(local_path, 'wb') as f:
                                        await f.write(img_response.content)
                                    
                                    # 暂不生成 caption 文件，等待后续打标步骤
                                    
                                    # 返回完整 URL（前端可以访问）
                                    image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{filename}"
                                    
                                    expanded_images.append({
                                        'url': image_url,
                                        'local_path': str(local_path),
                                        'type': 'augmented',
                                        'prompt': prompt,
                                        'index': idx,
                                        'needs_caption': True
                                    })
                                    print(f"[SUCCESS] Generated and saved image {idx}/4 to {local_path}")
                                else:
                                    print(f"[ERROR] Failed to download image {idx}: {img_response.status_code}")
                        else:
                            print(f"[ERROR] No image data in response for image {idx}")
                    else:
                        error_msg = response.text[:200]
                        print(f"[ERROR] SeeDream API error for image {idx} (Status {response.status_code}): {error_msg}")
                        
                        # 解析错误信息
                        try:
                            error_data = response.json()
                            if 'error' in error_data:
                                error_code = error_data['error'].get('code', '')
                                if 'SensitiveContent' in error_code:
                                    print(f"[WARNING] Image {idx} filtered by content safety - skipping")
                                    # 内容审核失败时跳过这张图，继续生成其他图片
                                    continue
                        except:
                            pass
                
                except httpx.TimeoutException:
                    print(f"[ERROR] Timeout while generating image {idx}")
                except Exception as e:
                    print(f"[ERROR] Failed to generate image {idx}: {str(e)}")
                    import traceback
                    traceback.print_exc()
        
        # 合并原始图片和生成的图片
        all_images.extend(expanded_images)
        
        if len(expanded_images) == 0:
            raise HTTPException(500, "Failed to generate any images. All attempts were filtered or failed.")
        
        # 如果少于4张，说明有些被过滤了
        if len(expanded_images) < len(prompt_templates):
            print(f"[WARNING] Only generated {len(expanded_images)}/{len(prompt_templates)} augmented images (some were filtered)")
        
        print(f"[INFO] Project saved at: {project_root}")
        print(f"[INFO] Total images: {len(all_images)} (1 original + {len(expanded_images)} augmented)")
        
        return {
            "success": True,
            "project_id": project_id,
            "project_path": str(project_root),
            "expanded_images": [img['url'] for img in all_images],  # 包含原始图片和生成图片
            "details": {
                "all_images": all_images,
                "original_image": all_images[0],
                "augmented_images": expanded_images
            },
            "total_generated": len(expanded_images),
            "total_requested": len(prompt_templates),
            "total_images": len(all_images)
        }
    
    except Exception as e:
        import traceback
        print(f"[ERROR] Auto-expand failed: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(500, f"Auto-expand failed: {str(e)}")


@router.post("/add-images")
async def add_images_from_paths(
    file_paths: List[str] = Form(...),
    project_id: Optional[str] = Form(None)
):
    """
    从文件路径添加图片到项目
    
    逻辑：
    1. 如果图片在 datasets 目录中，直接引用
    2. 如果不在 datasets 中，复制到项目目录
    3. 如果没有项目ID，创建新项目
    """
    import shutil
    
    print(f"[INFO] Adding {len(file_paths)} images from paths")
    
    # 获取 datasets 根目录的绝对路径
    datasets_root = settings.TEMP_DIR.resolve()
    print(f"[INFO] Datasets root: {datasets_root}")
    
    # 如果没有项目ID，创建新项目
    if not project_id:
        project_id = f"proj_{uuid.uuid4().hex[:8]}"
        print(f"[INFO] Created new project: {project_id}")
    else:
        print(f"[INFO] Adding to existing project: {project_id}")
    
    # 项目目录
    project_root = settings.TEMP_DIR / "projects" / project_id
    role_dir = project_root / "10_Role_001"
    role_dir.mkdir(parents=True, exist_ok=True)
    
    added_images = []
    
    try:
        for idx, file_path_str in enumerate(file_paths, 1):
            file_path = Path(file_path_str).resolve()
            
            # 验证文件存在
            if not file_path.exists():
                print(f"[WARNING] File not found: {file_path}")
                continue
            
            # 验证是图片文件
            if file_path.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif']:
                print(f"[WARNING] Not an image file: {file_path}")
                continue
            
            print(f"[INFO] Processing file {idx}/{len(file_paths)}: {file_path.name}")
            
            # 检查文件是否在 datasets 目录中
            try:
                # 尝试获取相对于 datasets 的路径
                rel_path = file_path.relative_to(datasets_root)
                print(f"[INFO] File is in datasets: {rel_path}")
                
                # 如果文件已经在当前项目目录中，直接引用
                if str(rel_path).startswith(f"projects/{project_id}/"):
                    print(f"[INFO] File already in project, using directly")
                    image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{file_path.name}"
                    added_images.append(image_url)
                else:
                    # 文件在 datasets 中但不在当前项目，复制到项目目录
                    print(f"[INFO] File in datasets but not in project, copying...")
                    filename = f"added_{idx:02d}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
                    dest_path = role_dir / filename
                    shutil.copy2(file_path, dest_path)
                    
                    image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{filename}"
                    added_images.append(image_url)
                    print(f"[SUCCESS] Copied from datasets: {filename}")
                
            except ValueError:
                # 文件不在 datasets 目录中，复制到项目目录
                print(f"[INFO] File not in datasets, copying to project...")
                filename = f"added_{idx:02d}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
                dest_path = role_dir / filename
                shutil.copy2(file_path, dest_path)
                
                image_url = f"http://localhost:8000/projects/{project_id}/10_Role_001/{filename}"
                added_images.append(image_url)
                print(f"[SUCCESS] Copied from external: {filename}")
        
        if len(added_images) == 0:
            raise HTTPException(400, "没有有效的图片文件")
        
        print(f"[INFO] Successfully added {len(added_images)} images to project {project_id}")
        
        return {
            "success": True,
            "project_id": project_id,
            "project_path": str(project_root),
            "total_images": len(added_images),
            "images": added_images,
            "message": f"成功添加 {len(added_images)} 张图片"
        }
        
    except Exception as e:
        import traceback
        print(f"[ERROR] Failed to add images: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(500, f"添加图片失败: {str(e)}")


@router.get("/validate-labels/{project_id}")
async def validate_labels(project_id: str):
    """
    验证项目中所有图片是否都有对应的 .txt 标注文件
    返回验证结果和缺失标注的图片列表
    """
    # 检查项目目录是否存在
    project_root = settings.TEMP_DIR / "projects" / project_id
    if not project_root.exists():
        raise HTTPException(404, f"Project not found: {project_id}")
    
    role_dir = project_root / "10_Role_001"
    if not role_dir.exists():
        raise HTTPException(404, f"Role directory not found in project: {project_id}")
    
    # 获取所有图片文件（排除 original 图片）
    image_files = []
    for ext in ["*.png", "*.jpg", "*.jpeg"]:
        for img_path in role_dir.glob(ext):
            if not img_path.name.startswith("original"):
                image_files.append(img_path)
    
    if len(image_files) == 0:
        raise HTTPException(404, "No images found in project")
    
    # 检查每张图片是否有对应的 .txt 文件
    missing_labels = []
    has_labels = []
    
    for img_path in image_files:
        txt_path = img_path.with_suffix('.txt')
        if txt_path.exists():
            has_labels.append(img_path.name)
        else:
            missing_labels.append(img_path.name)
    
    is_complete = len(missing_labels) == 0
    
    print(f"[INFO] Label validation for project {project_id}:")
    print(f"  Total images: {len(image_files)}")
    print(f"  Labeled: {len(has_labels)}")
    print(f"  Missing labels: {len(missing_labels)}")
    
    return {
        "project_id": project_id,
        "is_complete": is_complete,
        "total_images": len(image_files),
        "labeled_count": len(has_labels),
        "missing_count": len(missing_labels),
        "missing_labels": missing_labels,
        "message": "所有图片都已标注" if is_complete else f"还有 {len(missing_labels)} 张图片未标注",
        "can_train": is_complete
    }


@router.post("/clear-labels/{project_id}")
async def clear_labels(project_id: str):
    """
    清空项目中所有的 .txt 标注文件
    用于重新打标场景
    """
    # 检查项目目录是否存在
    project_root = settings.TEMP_DIR / "projects" / project_id
    if not project_root.exists():
        raise HTTPException(404, f"Project not found: {project_id}")
    
    role_dir = project_root / "10_Role_001"
    if not role_dir.exists():
        raise HTTPException(404, f"Role directory not found in project: {project_id}")
    
    # 删除所有 .txt 文件
    txt_files = list(role_dir.glob("*.txt"))
    deleted_count = 0
    
    for txt_path in txt_files:
        try:
            txt_path.unlink()
            deleted_count += 1
            print(f"[INFO] Deleted label file: {txt_path.name}")
        except Exception as e:
            print(f"[WARNING] Failed to delete {txt_path.name}: {str(e)}")
    
    print(f"[INFO] Cleared {deleted_count} label files from project {project_id}")
    
    return {
        "success": True,
        "project_id": project_id,
        "deleted_count": deleted_count,
        "message": f"已清空 {deleted_count} 个标注文件，可以重新打标"
    }


@router.post("/auto-label")
async def auto_label_images(request: LabelRequest):
    """
    自动为图片打标（生成 caption 文件）
    使用豆包多模态 API 分析图片并生成 Stable Diffusion 提示词
    """
    project_id = request.project_id
    trigger_word = request.trigger_word
    
    # 检查项目目录是否存在
    project_root = settings.TEMP_DIR / "projects" / project_id
    if not project_root.exists():
        raise HTTPException(404, f"Project not found: {project_id}")
    
    role_dir = project_root / "10_Role_001"
    if not role_dir.exists():
        raise HTTPException(404, f"Role directory not found in project: {project_id}")
    
    # 获取所有图片文件（排除 original 开头的图片）
    # 支持所有常见图片格式
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.webp', '*.bmp', '*.gif', '*.PNG', '*.JPG', '*.JPEG']
    image_files = []
    
    for ext_pattern in image_extensions:
        for img_path in role_dir.glob(ext_pattern):
            # 排除 original 开头的文件（这些是原始备份）
            if not img_path.name.startswith("original"):
                # 避免重复添加（因为可能有大小写混用）
                if img_path not in image_files:
                    image_files.append(img_path)
    
    # 打印所有找到的图片文件名（用于调试）
    print(f"[DEBUG] Found images in {role_dir}:")
    for img in image_files:
        print(f"  - {img.name}")
    
    if len(image_files) == 0:
        raise HTTPException(404, "No images found to label")
    
    print(f"[INFO] Starting auto-labeling for {len(image_files)} images in project {project_id}")
    
    # 豆包视觉理解 API 配置（独立的配置，不同于图像生成）
    doubao_vision_api_key = settings.DOUBAO_VISION_API_KEY
    
    if not doubao_vision_api_key:
        raise HTTPException(500, "Doubao 视觉 API 密钥未配置。请在您的设置中设置 DOUBAO_VISION_API_KEY .env")
    
    # 统一的提示词（用于所有图片）
    prompt = "请为这幅图像撰写一个不超过 250 个单词的稳定扩散中文提示词。请勿提及图像的分辨率。请勿使用任何含糊不清的表述。"
    
    labeled_count = 0
    failed_count = 0
    
    # 使用信号量控制并发数（最多同时处理5个图片）
    import asyncio
    semaphore = asyncio.Semaphore(5)
    
    async def label_single_image(img_path: Path) -> dict:
        """标注单张图片"""
        async with semaphore:
            try:
                print(f"[INFO] Labeling image: {img_path.name}")
                
                # 使用豆包多模态 API 生成 caption（异步调用）
                caption = await generate_image_caption(
                    image_path=img_path,
                    prompt=prompt,
                    api_key=doubao_vision_api_key,
                    base_url=settings.DOUBAO_VISION_API_URL,
                    model=settings.DOUBAO_VISION_MODEL
                )
                
                if caption:
                    # 保存纯粹的图片描述到 .txt 文件（不包含触发词）
                    # 触发词应该在训练配置中设置，不应写入标注文件
                    caption_path = img_path.with_suffix('.txt')
                    async with aiofiles.open(caption_path, 'w', encoding='utf-8') as f:
                        await f.write(caption)
                    
                    print(f"[SUCCESS] Generated caption for {img_path.name}: {caption[:80]}...")
                    return {"success": True, "filename": img_path.name}
                else:
                    print(f"[ERROR] Failed to generate caption for {img_path.name}")
                    return {"success": False, "filename": img_path.name, "error": "Empty caption"}
            
            except Exception as e:
                error_msg = str(e)
                print(f"[ERROR] Failed to label {img_path.name}: {error_msg}")
                return {"success": False, "filename": img_path.name, "error": error_msg}
    
    try:
        # 并发处理所有图片（最多同时5个）
        print(f"[INFO] Starting concurrent labeling with max 5 parallel requests...")
        tasks = [label_single_image(img_path) for img_path in image_files]
        results = await asyncio.gather(*tasks)
        
        # 统计结果
        for result in results:
            if result["success"]:
                labeled_count += 1
            else:
                failed_count += 1
        
        print(f"[INFO] Auto-labeling completed: {labeled_count} success, {failed_count} failed")
        
        # 打标完成后，验证所有图片是否都有对应的 .txt 文件
        missing_labels = []
        labeled_images = []  # 已打标的图片文件名列表
        
        for img_path in image_files:
            txt_path = img_path.with_suffix('.txt')
            if not txt_path.exists():
                missing_labels.append(img_path.name)
            else:
                labeled_images.append(img_path.name)
        
        is_complete = len(missing_labels) == 0
        can_train = is_complete and labeled_count > 0
        
        if is_complete:
            print(f"[SUCCESS] All {len(image_files)} images have been labeled. Ready for training.")
        else:
            print(f"[WARNING] {len(missing_labels)} images are still missing labels: {missing_labels}")
        
        print(f"[DEBUG] Labeled images: {labeled_images}")
        
        return {
            "success": True,
            "project_id": project_id,
            "labeled_count": labeled_count,
            "failed_count": failed_count,
            "total_images": len(image_files),
            "is_complete": is_complete,
            "missing_count": len(missing_labels),
            "missing_labels": missing_labels,
            "labeled_images": labeled_images,  # 添加已打标的图片列表
            "can_train": can_train,
            "message": f"成功为 {labeled_count} 张图片生成了标注" if is_complete else f"打标完成，但还有 {len(missing_labels)} 张图片未成功标注，请重新打标"
        }
    
    except Exception as e:
        import traceback
        print(f"[ERROR] Auto-labeling failed: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(500, f"Auto-labeling failed: {str(e)}")


@router.get("/check-labels/{project_id}")
async def check_label_status(project_id: str):
    """
    检查项目中所有图片的打标状态
    返回已打标和未打标的图片列表
    """
    try:
        # 检查项目目录是否存在
        project_root = settings.TEMP_DIR / "projects" / project_id
        if not project_root.exists():
            raise HTTPException(404, f"Project not found: {project_id}")
        
        role_dir = project_root / "10_Role_001"
        if not role_dir.exists():
            raise HTTPException(404, f"Role directory not found in project: {project_id}")
        
        # 获取所有图片文件
        image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.webp', '*.bmp', '*.gif', '*.PNG', '*.JPG', '*.JPEG']
        image_files = []
        
        for ext_pattern in image_extensions:
            for img_path in role_dir.glob(ext_pattern):
                if not img_path.name.startswith("original"):
                    if img_path not in image_files:
                        image_files.append(img_path)
        
        # 检查每张图片的打标状态
        labeled_images = []
        unlabeled_images = []
        
        for img_path in image_files:
            txt_path = img_path.with_suffix('.txt')
            if txt_path.exists():
                labeled_images.append(img_path.name)
            else:
                unlabeled_images.append(img_path.name)
        
        print(f"[DEBUG] Check labels for project {project_id}:")
        print(f"  - Total images: {len(image_files)}")
        print(f"  - Labeled: {len(labeled_images)}")
        print(f"  - Unlabeled: {len(unlabeled_images)}")
        
        return {
            "success": True,
            "project_id": project_id,
            "total_images": len(image_files),
            "labeled_count": len(labeled_images),
            "unlabeled_count": len(unlabeled_images),
            "labeled_images": labeled_images,
            "unlabeled_images": unlabeled_images,
            "is_complete": len(unlabeled_images) == 0
        }
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"[ERROR] Check labels failed: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(500, f"Check labels failed: {str(e)}")
