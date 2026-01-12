# 删除图片状态重算和文件夹加载修复文档

## 修复的问题

### 问题 1: 删除图片后未重新计算状态

**问题描述**：
- 用户有 5 张已打标的图片，处于训练步骤
- 删除 2 张图片后，只剩 3 张
- 界面仍然停留在训练步骤，显示"开始训练"按钮
- 实际上图片不足 5 张，不应该能训练

**场景示例**：
```
初始状态:
  - 5张图片，都已打标
  - currentStep = 'train'
  - 显示"开始训练"按钮

用户操作:
  - 点击 remove-btn 删除 2 张图片
  - 剩余 3 张图片

❌ 错误行为（修复前）:
  - currentStep 仍为 'train'
  - 仍显示"开始训练"按钮
  - 图片不足但可以训练

✅ 正确行为（修复后）:
  - currentStep 自动切换为 'upload'
  - 显示"还需 2 张图片"提示
  - 不能开始训练
```

### 问题 2: 拖入项目图片时未加载整个文件夹

**问题描述**：
- 项目文件夹有 10 张图片
- 用户只拖入其中 2 张
- 其余 8 张图片未自动加载

**期望行为**：
- 检测到图片来自某个项目文件夹
- 自动加载该文件夹中的所有图片
- 一次性展示完整的训练集

### 问题 3: 项目路径显示条件不合理

**问题描述**：
- 只有 `projectId && projectPath` 时才显示
- 有时候有图片但没有显示路径

**期望行为**：
- 只要列表中有图片就显示项目路径
- 方便用户查看和管理

## 修复方案

### 1. 删除图片后重新计算状态

#### 修改 removeImage 函数

```javascript
removeImage(index) {
  // 删除图片
  this.uploadedImages.splice(index, 1);
  
  // 如果删除到只剩0张图片，则重置项目
  if (this.uploadedImages.length === 0) {
    this.currentStep = 'upload';
    this.projectId = null;
    this.projectPath = null;
    return;
  }
  
  // ✅ 重新计算状态
  const labeledCount = this.uploadedImages.filter(img => img.labeled).length;
  const totalCount = this.uploadedImages.length;
  
  console.log(`[DEBUG] 删除后图片数量: ${totalCount}, 已打标: ${labeledCount}`);
  
  // 根据图片数量和打标状态重新设置步骤
  if (totalCount < 5) {
    // 图片不足5张，回到上传步骤
    this.currentStep = 'upload';
    console.log('[INFO] 图片不足5张，回到上传步骤');
  } else if (labeledCount < totalCount) {
    // 还有图片未打标，回到打标步骤
    this.currentStep = 'label';
    console.log('[INFO] 还有图片未打标，回到打标步骤');
  } else if (labeledCount === totalCount && totalCount >= 5) {
    // 所有图片都已打标且数量足够，保持在训练步骤
    this.currentStep = 'train';
    console.log('[INFO] 图片数量和打标都满足，保持训练步骤');
  }
}
```

#### 状态切换逻辑

| 删除后图片数 | 已打标数 | 切换到步骤 | 原因 |
|------------|---------|-----------|------|
| 0 | - | `upload` | 无图片，重置项目 |
| 1-4 | - | `upload` | 图片不足5张 |
| ≥5 | < 总数 | `label` | 有未打标图片 |
| ≥5 | = 总数 | `train` | 全部已打标 |

### 2. 自动加载项目文件夹的所有图片

#### 后端修改（server.py）

##### upload-images API

```python
# 统计实际保存的新文件数
new_files = [img for img in saved_images if img['action'] == 'uploaded']
existing_files_list = [img for img in saved_images if img['action'] == 'existing']

# ✅ 检查是否检测到了已有项目（有文件被标记为 existing）
all_project_images = []
if len(existing_files_list) > 0:
    print(f"[INFO] Detected existing project, loading all images from {project_dir}")
    # 扫描项目目录中的所有图片
    image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif'}
    for img_file in sorted(project_dir.glob("*")):
        if img_file.is_file() and img_file.suffix.lower() in image_extensions:
            # 检查是否已在 saved_images 中
            if not any(img['filename'] == img_file.name for img in saved_images):
                all_project_images.append({
                    'filename': img_file.name,
                    'path': str(img_file),
                    'action': 'existing'
                })
    
    if len(all_project_images) > 0:
        print(f"[INFO] Found {len(all_project_images)} additional images")
        saved_images.extend(all_project_images)

return {
    "loaded_from_folder": len(all_project_images),  # 新增字段
    # ...
}
```

##### process-images API

同样的逻辑也应用到 `process-images` API。

#### 前端处理

```javascript
// uploadFiles 和 processFilePaths 中
if (result.loaded_from_folder > 0) {
  console.log(`🗂️ 检测到项目文件夹，自动加载了 ${result.loaded_from_folder} 张其他图片`);
}
```

#### 工作流程

```
用户拖入 pose_01.png（来自项目文件夹）
  ↓
后端检测: 文件在 proj_xxx/10_Role_001/ 中
  ↓
标记为 action: 'existing'
  ↓
触发文件夹扫描
  ↓
找到: pose_02.png, pose_03.png, ... pose_10.png
  ↓
返回: 10 张图片（1张用户拖入，9张自动加载）
  ↓
前端显示: "检测到项目文件夹，自动加载了 9 张其他图片"
  ↓
所有图片都加载到列表 ✅
```

### 3. 修改项目路径显示条件

#### 模板修改

**修改前**：
```vue
<div v-if="projectId && projectPath" class="project-path-info">
```

**修改后**：
```vue
<div v-if="uploadedImages.length > 0 && projectPath" class="project-path-info">
```

#### 显示逻辑

- ✅ 有图片 + 有路径 → 显示
- ❌ 无图片 → 不显示
- ❌ 有图片但无路径 → 不显示（理论上不会发生）

## 修改的文件

### 前端

**`d:\k-trainer\frontend\src\components\TrainConfig.vue`**:

1. **模板** (第 98 行)
   - 修改 `project-path-info` 的显示条件

2. **removeImage 函数** (第 767-798 行)
   - 添加状态重新计算逻辑
   - 根据图片数量和打标状态切换步骤

3. **uploadFiles 函数** (第 671-673 行)
   - 添加加载文件夹图片的日志

4. **processFilePaths 函数** (第 756-758 行)
   - 添加加载文件夹图片的日志

### 后端

**`d:\k-trainer\api\server.py`**:

1. **upload-images API** (第 1060-1092 行)
   - 检测到已有项目时扫描文件夹
   - 返回 `loaded_from_folder` 字段

2. **process-images API** (第 1227-1259 行)
   - 检测到已有项目时扫描文件夹
   - 返回 `loaded_from_folder` 字段

## 调试日志

### 场景 1: 删除图片后重新计算

```
用户删除图片
  ↓
[DEBUG] 删除后图片数量: 3, 已打标: 3
[INFO] 图片不足5张，回到上传步骤
  ↓
currentStep = 'upload'
显示: "还需 2 张图片"
```

### 场景 2: 拖入项目图片，自动加载文件夹

```
后端:
[INFO] Found identical file in project: proj_ca723ef2
[INFO] Detected existing project, loading all images from D:\k-trainer\datasets\projects\proj_ca723ef2\10_Role_001
[INFO] Found 9 additional images in project directory

前端:
✅ 成功处理 10 张图片！
🗂️ 检测到项目文件夹，自动加载了 9 张其他图片
[DEBUG] 检查项目 proj_ca723ef2 的打标状态...
[DEBUG] 已更新打标状态: 10/10 张已打标
[INFO] 所有图片都已打标，自动进入训练步骤
```

## 测试步骤

### 测试 1: 删除图片后状态重算

1. 准备 5 张已打标的图片

2. 进入训练步骤（currentStep = 'train'）

3. 点击删除按钮，删除 2 张图片

4. **预期结果**：
   - ✅ 剩余 3 张图片
   - ✅ currentStep 切换为 'upload'
   - ✅ 显示"还需 2 张图片"
   - ✅ 控制台日志：`图片不足5张，回到上传步骤`

5. 再删除 1 张图片

6. **预期结果**：
   - ✅ 剩余 2 张图片
   - ✅ 仍在 'upload' 步骤
   - ✅ 显示"还需 3 张图片"

### 测试 2: 拖入项目图片加载整个文件夹

1. 准备项目文件夹
   ```
   proj_xxx/10_Role_001/
     ├── img_001.png
     ├── img_001.txt
     ├── img_002.png
     ├── img_002.txt
     ... (共10张图片)
   ```

2. 只拖入 `img_001.png`

3. **预期结果**：
   - ✅ 列表中显示 10 张图片（不是 1 张）
   - ✅ 所有图片都显示绿色对勾（已打标）
   - ✅ 控制台日志：`检测到项目文件夹，自动加载了 9 张其他图片`
   - ✅ 自动进入训练步骤

### 测试 3: 项目路径始终显示

1. 上传 1 张图片（任意步骤）

2. **预期结果**：
   - ✅ 显示项目路径信息区域
   - ✅ 可以点击复制路径
   - ✅ 可以点击打开文件夹

3. 删除图片直到列表为空

4. **预期结果**：
   - ✅ 项目路径信息消失

### 测试 4: 综合场景

1. 拖入项目中的 1 张图片
   - 应该自动加载整个文件夹（10张）
   - 检测打标状态
   - 如果全部打标，自动进入训练步骤

2. 删除 6 张图片，剩余 4 张
   - 自动回到上传步骤
   - 显示"还需 1 张图片"

3. 再上传 2 张新图片，总共 6 张
   - 切换到打标步骤（因为新图片未打标）
   - 显示"自动打标"按钮

4. 点击自动打标
   - 所有图片打标完成
   - 自动进入训练步骤

## API 响应格式

### upload-images 响应

```json
{
  "success": true,
  "project_id": "proj_ca723ef2",
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_ca723ef2\\10_Role_001",
  "total_images": 10,
  "images": [
    {
      "filename": "img_001.png",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_ca723ef2\\10_Role_001\\img_001.png",
      "action": "existing"
    },
    // ... 其他图片
  ],
  "new_files": 0,
  "existing_files": 1,
  "loaded_from_folder": 9,  // ← 新增字段
  "message": "成功处理 10 张图片（新增 0 张，已存在 1 张，从文件夹加载 9 张）"
}
```

### process-images 响应

```json
{
  "success": true,
  "project_id": "proj_ca723ef2",
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_ca723ef2\\10_Role_001",
  "total_images": 10,
  "images": [...],
  "loaded_from_folder": 9,  // ← 新增字段
  "message": "成功处理 10 张图片（从文件夹加载 9 张）"
}
```

## 状态切换流程图

```
删除图片
  ↓
检查剩余数量
  ↓
┌─────────────────┬─────────────────┬─────────────────┐
│ 0张图片         │ 1-4张图片       │ ≥5张图片        │
│ currentStep =   │ currentStep =   │ 检查打标状态    │
│ 'upload'        │ 'upload'        │                 │
│ 重置项目        │ 提示不足        │                 │
└─────────────────┴─────────────────┴─────┬───────────┘
                                          │
                      ┌───────────────────┼───────────────────┐
                      │                   │                   │
                  部分已打标          全部已打标          未打标
                      │                   │                   │
              currentStep =       currentStep =       currentStep =
                  'label'             'train'             'label'
```

## 优势总结

### 1. 智能状态管理
- ✅ 删除图片后自动重新计算状态
- ✅ 防止图片不足时仍能训练
- ✅ 根据打标情况智能切换步骤

### 2. 便捷的文件夹加载
- ✅ 拖入一张图片，自动加载整个项目
- ✅ 减少重复操作
- ✅ 完整展示训练集

### 3. 改进的 UI 反馈
- ✅ 项目路径信息始终可见
- ✅ 清晰的日志输出
- ✅ 准确的图片数量统计

## 相关文档

- `AUTO_TRAINING_STEP_FIX.md` - 自动进入训练步骤修复
- `LABEL_STATUS_FIX.md` - 打标状态检测修复
- `ADD_MORE_FIX.md` - 添加更多图片修复

---

**总结**: 删除图片自动重算状态，拖入项目图片自动加载整个文件夹，项目路径始终显示！✨
