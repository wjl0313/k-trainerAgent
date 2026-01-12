# 任务JSON更新修复文档

## 修复的问题

### 问题描述

**症状**:
1. 继续往已有项目添加图片时，图片被保存到文件夹了
2. 但是任务JSON中没有新增图片的信息
3. 选择历史任务时，只显示JSON中的图片，文件夹中的其他图片不显示

**根本原因**:
1. **后端问题**: `upload_images` 和 `process_images` API 在更新任务时，直接替换整个图片列表，而不是追加新图片
2. **前端问题**: `loadTaskById` 只加载JSON中的图片，没有扫描文件夹

## 修复方案

### 1. 后端修复 - 追加图片而非替换

**文件**: `d:\k-trainer\api\server.py`

#### upload_images API (第 1106-1157 行)

**修复前**:
```python
# 更新任务信息
if task_id:
    # 准备图片信息列表
    task_images = []
    for img in saved_images:
        task_images.append({
            "filename": img["filename"],
            "path": img["path"],
            "action": img["action"],
            "added_at": datetime.now().isoformat(),
            "labeled": False
        })
    
    # ❌ 直接替换整个图片列表
    task_manager.update_task(task_id, {
        "images": task_images,  # 替换，不是追加
        "total_images": len(task_images),
        "status": "uploading"
    })
```

**修复后**:
```python
# 更新任务信息
if task_id:
    # 读取现有任务
    existing_task = task_manager.read_task(task_id)
    
    if existing_task:
        # 获取现有图片列表
        existing_images = existing_task.get("images", [])
        existing_filenames = {img.get("filename") for img in existing_images}
        
        print(f"[INFO] 任务中已有 {len(existing_images)} 张图片")
        
        # ✅ 只添加新图片（避免重复）
        new_images_added = []
        for img in saved_images:
            if img["filename"] not in existing_filenames:
                new_images_added.append({
                    "filename": img["filename"],
                    "path": img["path"],
                    "action": img["action"],
                    "added_at": datetime.now().isoformat(),
                    "labeled": False
                })
        
        # ✅ 合并图片列表（追加）
        all_task_images = existing_images + new_images_added
        
        # 更新任务
        task_manager.update_task(task_id, {
            "images": all_task_images,
            "total_images": len(all_task_images),
            "status": "uploading"
        })
        print(f"[INFO] 任务 {task_id} 新增 {len(new_images_added)} 张图片，总共 {len(all_task_images)} 张")
```

#### process_images API (第 1349-1400 行)

同样的修复逻辑应用到 `process_images` API。

### 2. 前端修复 - 扫描文件夹补充图片

**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

#### 修改 loadTaskById() 方法

**修复前**:
```javascript
// 加载任务中的图片
if (task.images && task.images.length > 0) {
  task.images.forEach((img, index) => {
    // ... 加载图片
  });
  
  console.log(`[INFO] 已加载 ${this.uploadedImages.length} 张图片`);
  
  // ❌ 只检查打标状态，不扫描文件夹
  await this.checkLabelStatus();
}
```

**修复后**:
```javascript
// 加载任务中的图片
if (task.images && task.images.length > 0) {
  task.images.forEach((img, index) => {
    // ... 加载图片
  });
  
  console.log(`[INFO] 从任务JSON加载了 ${this.uploadedImages.length} 张图片`);
  
  // ✅ 扫描文件夹，加载JSON中没有的图片
  await this.scanProjectFolder(task.project_id, task.project_path);
  
  // 检查打标状态
  await this.checkLabelStatus();
}
```

#### 新增 scanProjectFolder() 方法

```javascript
async scanProjectFolder(projectId, projectPath) {
  /**
   * 扫描项目文件夹，加载JSON中没有的图片
   */
  try {
    // 获取项目文件夹中的所有文件
    const response = await fetch(`http://localhost:8198/datasets/projects/${projectId}/10_Role_001/`);
    const html = await response.text();
    
    // 解析HTML，提取图片文件名
    const parser = new DOMParser();
    const doc = parser.parseFromString(html, 'text/html');
    const links = doc.querySelectorAll('a');
    
    const imageExtensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif'];
    const existingFilenames = new Set(this.uploadedImages.map(img => {
      return img.preview.split('/').pop();
    }));
    
    let newImagesCount = 0;
    
    links.forEach(link => {
      const filename = link.textContent.trim();
      const ext = filename.substring(filename.lastIndexOf('.')).toLowerCase();
      
      // 检查是否是图片且不在已加载列表中
      if (imageExtensions.includes(ext) && !existingFilenames.has(filename)) {
        const previewUrl = `http://localhost:8198/datasets/projects/${projectId}/10_Role_001/${filename}`;
        
        this.uploadedImages.push({
          file: null,
          preview: previewUrl,
          uploaded: true,
          index: this.uploadedImages.length + 1,
          labeled: false,  // 默认未打标
          localPath: `${projectPath}\\${filename}`
        });
        
        newImagesCount++;
      }
    });
    
    if (newImagesCount > 0) {
      console.log(`[INFO] 从文件夹扫描到 ${newImagesCount} 张JSON中没有的图片`);
      console.log(`[INFO] 总共 ${this.uploadedImages.length} 张图片`);
    }
  } catch (error) {
    console.error('扫描项目文件夹失败:', error);
  }
}
```

## 工作流程

### 场景 1: 继续添加图片到已有项目

**修复前**:
```
用户有项目 proj_xxx (JSON中5张图片)
  ↓
继续上传 3 张新图片
  ↓
后端保存图片到文件夹 (文件夹中8张)
  ↓
❌ 任务JSON被替换为只有这3张新图片
  ↓
JSON中只有3张，丢失了原来的5张记录
```

**修复后**:
```
用户有项目 proj_xxx (JSON中5张图片)
  ↓
继续上传 3 张新图片
  ↓
后端保存图片到文件夹 (文件夹中8张)
  ↓
✅ 读取任务JSON (5张)
✅ 追加新图片 (3张)
✅ 更新任务JSON (8张)
  ↓
JSON中有8张，数据完整 ✅
```

### 场景 2: 从历史任务加载图片

**修复前**:
```
选择任务 proj_xxx
  ↓
JSON中有5张图片
文件夹中有8张图片
  ↓
❌ 只显示JSON中的5张
❌ 文件夹中的其他3张不显示
```

**修复后**:
```
选择任务 proj_xxx
  ↓
JSON中有5张图片
文件夹中有8张图片
  ↓
加载JSON中的5张
  ↓
✅ 扫描文件夹
✅ 找到3张JSON中没有的图片
✅ 追加到列表
  ↓
显示所有8张图片 ✅
```

## 调试日志

### 后端日志 - 追加图片

**添加新图片到已有项目**:
```
[INFO] 任务中已有 5 张图片
[INFO] 任务 task_abc123def456 新增 3 张图片，总共 8 张
```

**首次创建任务**:
```
[INFO] 创建任务 task_xyz789uvw012 的图片列表，共 5 张
```

### 前端日志 - 扫描文件夹

**加载任务时发现额外图片**:
```
[INFO] 从任务JSON加载了 5 张图片
[INFO] 从文件夹扫描到 3 张JSON中没有的图片
[INFO] 总共 8 张图片
[DEBUG] 检查项目 proj_xxx 的打标状态...
[DEBUG] 已更新打标状态: 5/8 张已打标
```

**加载任务时文件夹与JSON一致**:
```
[INFO] 从任务JSON加载了 5 张图片
(没有扫描日志，表示文件夹中没有额外图片)
[DEBUG] 检查项目 proj_xxx 的打标状态...
```

## 关键改进

### 1. 数据完整性
- ✅ 图片文件夹与任务JSON保持同步
- ✅ 追加图片不会丢失现有记录
- ✅ 去重逻辑避免重复添加

### 2. 容错能力
- ✅ 即使JSON不完整，也能从文件夹恢复
- ✅ 前端扫描补充缺失的图片
- ✅ 向后兼容旧的任务数据

### 3. 用户体验
- ✅ 历史任务显示完整的图片列表
- ✅ 继续添加图片不会破坏现有数据
- ✅ 自动同步文件夹和JSON

## 测试步骤

### 测试 1: 继续添加图片

1. 创建项目，上传 5 张图片
2. 查看任务JSON，确认有 5 张图片记录
3. 继续上传 3 张新图片
4. 再次查看任务JSON

**预期结果**:
- ✅ JSON中有 8 张图片
- ✅ 包含原来的 5 张
- ✅ 包含新增的 3 张
- ✅ 没有重复

### 测试 2: 加载历史任务

1. 手动在文件夹中添加 3 张图片（不通过前端）
2. 文件夹中有 8 张，JSON中有 5 张
3. 从历史任务下拉框选择该任务

**预期结果**:
- ✅ 前端显示 8 张图片
- ✅ JSON中的 5 张有打标状态
- ✅ 新增的 3 张默认未打标
- ✅ 所有图片都能正常显示

### 测试 3: 重复添加

1. 上传 5 张图片
2. 尝试再次上传相同的 5 张图片

**预期结果**:
- ✅ 后端检测到重复，不添加
- ✅ JSON中仍然是 5 张图片
- ✅ 日志显示：新增 0 张图片

## API 变化

### upload_images 响应

```json
{
  "success": true,
  "project_id": "proj_xxx",
  "task_id": "task_yyy",
  "images": [...],
  "new_files": 3,
  "existing_files": 0,
  "loaded_from_folder": 0
}
```

**日志输出**:
```
[INFO] 任务中已有 5 张图片
[INFO] 任务 task_yyy 新增 3 张图片，总共 8 张
```

### process_images 响应

同样的逻辑和响应格式。

## 相关文档

- `TASK_MANAGEMENT_SYSTEM.md` - 任务管理系统文档
- `TASK_SELECTOR_FEATURE.md` - 任务选择器功能文档
- `REMOVE_IMAGE_AND_FOLDER_LOAD_FIX.md` - 删除图片和文件夹加载修复

---

**总结**: 修复了任务JSON更新逻辑，确保图片数据完整性，支持从文件夹恢复缺失的图片！✨
