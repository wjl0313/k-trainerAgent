# Add-More 添加图片修复文档

## 修复的问题

### 问题描述

用户从"添加更多"按钮（add-more-btn）中添加已在项目文件夹中的图片时：

1. **原文件被重命名** - 原来的图片文件（如 `pose_01.png`）被重命名为新格式（如 `img_005_abc123.png`）
2. **打标文件失效** - 原来的打标文件（如 `pose_01.txt`）对应不上新文件名
3. **数据丢失** - 已完成的打标工作失效

### 问题场景

```
项目文件夹:
  ├── pose_01.png  ← 已有图片
  ├── pose_01.txt  ← 已打标
  ├── pose_02.png
  └── pose_02.txt

用户操作:
  1. 点击"添加更多"按钮
  2. 选择 pose_01.png（已在项目中）
  
❌ 错误行为（修复前）:
  - 重命名: pose_01.png → img_005_abc123.png
  - 结果: pose_01.txt 找不到对应图片
  
✅ 正确行为（修复后）:
  - 保持原文件名不变
  - pose_01.txt 继续有效
```

## 根本原因

### 后端问题（server.py）

**之前的逻辑**：

```python
if is_in_project and existing_filename:
    # 文件已在项目且格式正确，直接使用
    processed_images.append({'filename': existing_filename, 'action': 'existing'})
else:
    if is_in_project:
        # ❌ 问题：文件在项目中但格式不对，执行重命名
        file_path.rename(dest_path)
        action = 'renamed'
    else:
        # 文件不在项目中，复制
        shutil.copy2(file_path, dest_path)
        action = 'copied'
```

**问题点**：
- 只有文件名是 `img_xxx_xxx` 格式才被认为"格式正确"
- 如果文件在项目中但不是这个格式（如 `pose_01.png`），会被重命名
- 重命名导致打标文件（txt）失效

### 前端问题（TrainConfig.vue）

**之前的逻辑**：

```javascript
result.images.forEach((img) => {
    // ❌ 问题：直接 push，没有检查重复
    this.uploadedImages.push({
        filename: img.filename,
        // ...
    });
});
```

**问题点**：
- 如果用户选择已在列表中的图片，会重复添加
- 造成列表中同一张图片显示多次

## 修复方案

### 1. 后端修复（server.py）

#### 新逻辑：保持已有文件名不变

```python
# 检查文件是否已在项目目录中
is_in_project = False

try:
    _ = file_path.relative_to(project_dir)
    is_in_project = True
    print(f"[INFO] File already in project directory: {file_path.name}")
except ValueError:
    pass

if is_in_project:
    # ✅ 文件已在项目中，保持原文件名不变
    # 不管文件名格式如何，都不重命名，避免破坏已有的打标文件
    processed_images.append({
        'filename': file_path.name,  # 使用原文件名
        'path': str(file_path),
        'action': 'existing'
    })
    print(f"[INFO] Using existing file without renaming: {file_path.name}")
else:
    # ✅ 文件不在项目中，复制并重命名为标准格式
    filename = f"img_{current_idx:03d}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
    dest_path = project_dir / filename
    shutil.copy2(file_path, dest_path)
    print(f"[SUCCESS] Copied from external: {file_path.name} -> {filename}")
    
    processed_images.append({
        'filename': filename,
        'path': str(dest_path),
        'action': 'copied'
    })
    current_idx += 1
```

**改进点**：
- ✅ 已在项目中的文件：保持原文件名，不重命名
- ✅ 从外部复制的文件：统一重命名为 `img_xxx_xxx` 格式
- ✅ 保护已有的打标文件（txt）

### 2. 前端修复（TrainConfig.vue）

#### 添加去重逻辑

```javascript
// 添加新图片到列表（去重）
if (result.images && result.images.length > 0) {
  result.images.forEach((img) => {
    const filename = img.filename;
    const previewUrl = `http://localhost:8198/datasets/projects/${this.projectId}/10_Role_001/${filename}`;
    
    // ✅ 检查是否已在列表中（避免重复添加）
    const isDuplicate = this.uploadedImages.some(existing => 
      existing.preview.includes(filename) || existing.localPath === img.path
    );
    
    if (!isDuplicate) {
      this.uploadedImages.push({
        file: null,
        preview: previewUrl,
        uploaded: true,
        localPath: img.path,
        action: img.action,
        labeled: false
      });
      console.log(`[INFO] 添加图片到列表: ${filename}`);
    } else {
      console.log(`[INFO] 跳过重复图片: ${filename}`);
    }
  });
}
```

**改进点**：
- ✅ 检查文件名和路径，避免重复添加
- ✅ 保持列表唯一性

## 修改的文件

### 后端

**`d:\k-trainer\api\server.py`** (第 1162-1197 行):
- 简化了文件检查逻辑
- 移除了重命名已有文件的代码
- 只对外部文件进行重命名

### 前端

**`d:\k-trainer\frontend\src\components\TrainConfig.vue`** (第 737-764 行):
- 在 `processFilePaths` 函数中添加去重检查
- 使用 `some()` 检查文件名和路径是否已存在

## 工作流程对比

### 场景 1: 添加项目中已有的图片

#### 修复前（❌ 错误）

```
用户点击"添加更多" → 选择 pose_01.png（已在项目中）
  ↓
后端检查: 文件在项目中，但不是 img_ 格式
  ↓
执行重命名: pose_01.png → img_005_abc123.png
  ↓
前端添加: img_005_abc123.png 到列表
  ↓
问题: pose_01.txt 找不到对应图片
```

#### 修复后（✅ 正确）

```
用户点击"添加更多" → 选择 pose_01.png（已在项目中）
  ↓
后端检查: 文件在项目中
  ↓
保持原文件名: pose_01.png（不重命名）
  ↓
前端检查: pose_01.png 已在列表中
  ↓
跳过重复添加
  ↓
结果: pose_01.txt 继续有效 ✓
```

### 场景 2: 从外部添加新图片

#### 修复前和修复后（都正确）

```
用户点击"添加更多" → 选择 C:\Downloads\image.png
  ↓
后端检查: 文件不在项目中
  ↓
复制并重命名: image.png → img_006_xyz789.png
  ↓
前端添加到列表
  ↓
结果: 新文件使用标准命名 ✓
```

## 调试日志

### 后端日志示例

**添加已有图片**：
```
[INFO] Processing file: pose_01.png
[INFO] File already in project directory: pose_01.png
[INFO] Using existing file without renaming: pose_01.png
```

**添加外部图片**：
```
[INFO] Processing file: image.png
[SUCCESS] Copied from external: image.png -> img_006_xyz789.png
```

### 前端日志示例

**添加已有图片（重复）**：
```
[INFO] 跳过重复图片: pose_01.png
```

**添加新图片**：
```
[INFO] 添加图片到列表: img_006_xyz789.png
[DEBUG] 检查项目 proj_xxx 的打标状态...
[DEBUG] 已更新打标状态: 5/6 张已打标
```

## 测试步骤

### 测试 1: 添加已有已打标图片

1. 准备项目文件夹
   ```
   datasets/projects/proj_xxx/10_Role_001/
     ├── pose_01.png
     ├── pose_01.txt  ← 已打标
     ├── pose_02.png
     └── pose_02.txt  ← 已打标
   ```

2. 在前端列表中显示这些图片

3. 点击"添加更多"按钮

4. 选择 `pose_01.png`（已在项目中）

5. **预期结果**：
   - ✅ 后端日志：`Using existing file without renaming: pose_01.png`
   - ✅ 前端日志：`跳过重复图片: pose_01.png`
   - ✅ 文件名不变：仍为 `pose_01.png`
   - ✅ 打标文件有效：`pose_01.txt` 仍匹配图片
   - ✅ 打标图标显示：右下角显示绿色对勾

### 测试 2: 添加外部新图片

1. 准备外部图片：`C:\Downloads\new_image.png`

2. 点击"添加更多"按钮

3. 选择外部图片

4. **预期结果**：
   - ✅ 后端日志：`Copied from external: new_image.png -> img_006_xyz.png`
   - ✅ 前端日志：`添加图片到列表: img_006_xyz.png`
   - ✅ 文件被复制并重命名为标准格式
   - ✅ 打标状态：未打标（无对勾）

### 测试 3: 混合场景

1. 同时选择：
   - 已在项目中的图片：`pose_01.png`
   - 外部新图片：`C:\Downloads\new_image.png`

2. **预期结果**：
   - ✅ `pose_01.png` 保持原名，跳过重复
   - ✅ `new_image.png` 复制并重命名为 `img_xxx`
   - ✅ 打标状态正确显示

## 文件命名规则总结

| 图片来源 | 是否在项目中 | 处理方式 | 文件名 |
|---------|------------|---------|--------|
| 拖拽上传 | ❌ | 上传并重命名 | `img_001_abc123.png` |
| 文件选择器（外部） | ❌ | 复制并重命名 | `img_002_def456.png` |
| 文件选择器（项目中） | ✅ | 保持原名 | `pose_01.png` |
| 添加更多（外部） | ❌ | 复制并重命名 | `img_003_ghi789.png` |
| 添加更多（项目中） | ✅ | 保持原名 | `pose_02.png` |

## 重要说明

### 为什么不强制统一文件名？

**理由**：
1. **保护已有工作** - 用户可能已经手动打标，文件名改变会导致工作丢失
2. **兼容性** - 支持用户自定义的文件名格式（如 `pose_01`, `character_a` 等）
3. **灵活性** - 允许用户使用有意义的文件名，而不是强制使用序号

**何时使用标准命名**：
- 只有从外部导入的新文件才使用 `img_xxx` 格式
- 这保证了新文件的一致性，同时不破坏已有文件

### 打标文件的命名规则

打标文件（txt）始终与图片文件同名：
- `pose_01.png` → `pose_01.txt`
- `img_001_abc123.png` → `img_001_abc123.txt`

这个规则在所有场景中保持一致。

## 相关文档

- `LABEL_STATUS_FIX.md` - 打标状态检测修复
- `UI_IMPROVEMENTS.md` - UI交互改进
- `IMAGE_NAMING_AND_LABELING_FIX.md` - 图片命名和打标修复

---

**总结**: 已在项目中的文件保持原名不变，只对外部导入的文件重命名，完美保护已有的打标工作！✅
