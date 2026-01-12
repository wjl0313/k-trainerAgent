# 图片命名和打标修复说明

## 修复的问题

### 问题 1: 用户上传的图片保持原文件名

**问题描述**:
- 用户通过拖拽上传的图片被正确重命名为 `img_xxx_xxxxxxxx.ext` 格式
- 但通过文件选择器添加的图片，如果已在项目目录中，会保留原文件名
- 导致项目中存在多种文件名格式

**根本原因**:
在 `server.py` 的 `/api/process-images` 接口中，如果检测到文件已在项目目录中，会直接使用原文件名而不重命名。

**修复方案**:
1. 检查文件名是否符合标准格式（`img_xxx_xxx.ext`）
2. 如果不符合，即使文件在项目目录中，也进行重命名
3. 统一所有图片使用 `img_{序号}_{随机ID}.{扩展名}` 格式

### 问题 2: 自动打标时未打标所有图片

**问题描述**:
- 自动打标只处理了部分图片
- 用户上传的原始图片可能没有被打标

**可能原因**:
1. 图片格式支持不全（只支持 png/jpg/jpeg）
2. 文件名格式不标准，可能被错误排除
3. 调试信息不足，无法定位问题

**修复方案**:
1. 扩展支持的图片格式：png, jpg, jpeg, webp, bmp, gif（包括大小写）
2. 添加调试日志，打印所有找到的图片文件名
3. 避免重复添加（防止大小写混用导致的重复）

## 修改的文件

### 1. `d:\k-trainer\api\server.py`

#### `/api/upload-images` 接口（拖拽上传）

**修复序号计算逻辑**:
```python
# 之前：只统计部分格式，逻辑混乱
existing_files = list(project_dir.glob("img_*.jpg")) + list(project_dir.glob("img_*.png"))
existing_files.extend(list(project_dir.glob("*.jpeg")) + list(project_dir.glob("*.gif")))

# 现在：统一统计所有 img_ 开头的文件
existing_files = []
for img_file in project_dir.glob("img_*"):
    if img_file.is_file() and not img_file.name.startswith("original"):
        existing_files.append(img_file)

start_idx = len(existing_files) + 1
```

#### `/api/process-images` 接口（文件选择器）

**修复文件命名和序号计算**:
```python
# 1. 计算正确的起始序号
existing_files = []
for img_file in project_dir.glob("img_*"):
    if img_file.is_file() and not img_file.name.startswith("original"):
        existing_files.append(img_file)

start_idx = len(existing_files) + 1
current_idx = start_idx

# 2. 检查文件名格式
if file_path.name.startswith("img_") and len(file_path.name.split("_")) >= 3:
    # 格式正确，保留
    existing_filename = file_path.name
else:
    # 格式不正确，重命名
    filename = f"img_{current_idx:03d}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
    if is_in_project:
        file_path.rename(dest_path)  # 重命名
    else:
        shutil.copy2(file_path, dest_path)  # 复制并重命名
    current_idx += 1
```

### 2. `d:\k-trainerAgent\app\api\v1\endpoints\training.py`

#### `/auto-label` 接口

**扩展图片格式支持**:
```python
# 之前：只支持 png/jpg/jpeg
for img_path in role_dir.glob("*.png"):
    if not img_path.name.startswith("original"):
        image_files.append(img_path)

# 现在：支持所有常见格式
image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.webp', '*.bmp', '*.gif', 
                    '*.PNG', '*.JPG', '*.JPEG']
image_files = []

for ext_pattern in image_extensions:
    for img_path in role_dir.glob(ext_pattern):
        if not img_path.name.startswith("original"):
            if img_path not in image_files:  # 避免重复
                image_files.append(img_path)

# 添加调试日志
print(f"[DEBUG] Found images in {role_dir}:")
for img in image_files:
    print(f"  - {img.name}")
```

## 文件命名规范

### 标准格式

```
img_{序号:03d}_{随机ID:8位16进制}.{扩展名}
```

示例：
```
img_001_a3b2c1d4.png
img_002_f7e6d5c4.jpg
img_003_12ab34cd.webp
```

### 格式说明

| 组成部分 | 说明 | 示例 |
|---------|------|------|
| `img_` | 固定前缀 | `img_` |
| 序号 | 3位数字，基于现有文件数量 | `001`, `002`, `123` |
| `_` | 分隔符 | `_` |
| 随机ID | 8位16进制字符，避免冲突 | `a3b2c1d4` |
| `.` | 扩展名分隔符 | `.` |
| 扩展名 | 保留原始文件扩展名 | `png`, `jpg` |

### 排除的文件

- 以 `original_` 开头的文件（这些是备份文件）

## 自动打标流程

### 1. 扫描图片文件

```
projects/
└── proj_8bb0144f/
    └── 10_Role_001/
        ├── img_001_a3b2c1d4.png  ✅ 会被打标
        ├── img_002_f7e6d5c4.jpg  ✅ 会被打标
        ├── img_003_12ab34cd.webp ✅ 会被打标
        ├── original_img_001.png  ❌ 不打标（备份文件）
        └── photo.jpg              ✅ 会被打标（但应该被重命名）
```

### 2. 生成标注文件

对每个图片文件生成对应的 `.txt` 文件：
```
img_001_a3b2c1d4.png  → img_001_a3b2c1d4.txt
img_002_f7e6d5c4.jpg  → img_002_f7e6d5c4.txt
```

### 3. 标注内容

标注文件只包含纯粹的图片描述，不包含触发词：
```
A character wearing white outfit standing in a well-lit room...
```

## 验证方法

### 1. 检查文件命名

查看项目目录中的所有文件：
```bash
dir "d:\k-trainer\datasets\projects\proj_xxx\10_Role_001"
```

预期结果：
```
img_001_a3b2c1d4.png
img_001_a3b2c1d4.txt
img_002_f7e6d5c4.jpg
img_002_f7e6d5c4.txt
img_003_12ab34cd.png
img_003_12ab34cd.txt
```

### 2. 检查打标日志

重启服务并执行自动打标，查看日志：
```
[DEBUG] Found images in d:\k-trainer\datasets\projects\proj_xxx\10_Role_001:
  - img_001_a3b2c1d4.png
  - img_002_f7e6d5c4.jpg
  - img_003_12ab34cd.png
[INFO] Starting auto-labeling for 3 images in project proj_xxx
[INFO] Labeling image: img_001_a3b2c1d4.png
[SUCCESS] Generated caption for img_001_a3b2c1d4.png: ...
```

### 3. 验证标注文件

检查每个图片是否都有对应的 txt 文件：
```bash
# 应该返回 0（没有缺失标注的图片）
find "d:\k-trainer\datasets\projects\proj_xxx\10_Role_001" -name "img_*.png" -o -name "img_*.jpg" | wc -l
find "d:\k-trainer\datasets\projects\proj_xxx\10_Role_001" -name "img_*.txt" | wc -l
# 两个数字应该相等
```

## 测试步骤

### 1. 清理旧数据（可选）

如果需要清理现有项目中的非标准文件名：
```bash
# 手动重命名或删除非标准格式的文件
```

### 2. 重启服务

```bash
# k-trainer 服务
cd d:\k-trainer
python api/server.py

# k-trainerAgent 服务
cd d:\k-trainerAgent
python main.py
```

### 3. 测试上传

1. **拖拽上传测试**
   - 拖拽几张图片到上传区域
   - 检查生成的文件名是否为 `img_xxx_xxxxxxxx.ext` 格式

2. **文件选择器测试**
   - 点击选择文件按钮
   - 选择外部图片
   - 检查是否被正确重命名

3. **重新添加测试**
   - 通过文件选择器重新添加项目中已有的图片
   - 检查是否保持原有的 `img_xxx` 格式（不重复）

### 4. 测试打标

1. 确保图片数量 >= 5
2. 点击"自动打标"按钮
3. 查看控制台日志，确认：
   - 找到的图片数量正确
   - 所有图片文件名都被打印
   - 每个图片都尝试生成标注

## 常见问题

### Q1: 我的项目中有非标准格式的文件名怎么办？

**答**: 
1. 通过文件选择器重新添加这些图片，系统会自动重命名
2. 或者手动删除后重新上传

### Q2: 打标时为什么有些图片被跳过？

**答**: 检查：
1. 文件名是否以 `original_` 开头（这些是备份文件）
2. 文件扩展名是否支持（应支持 png/jpg/jpeg/webp/bmp/gif）
3. 查看控制台日志中的 `[DEBUG] Found images` 部分

### Q3: 如何确认所有图片都被打标了？

**答**: 
1. 检查打标后的日志：`Auto-labeling completed: X success, Y failed`
2. 检查目录中 `.txt` 文件数量是否等于图片文件数量
3. 在前端点击"自动打标"，如果所有图片都有标注会显示成功信息

### Q4: 序号会冲突吗？

**答**: 不会，因为：
1. 序号基于现有文件数量动态计算
2. 每个文件名还有8位随机ID，冲突概率极低
3. 即使序号相同，随机ID也几乎不可能相同

## 相关文档

- `TRIGGER_WORD_USAGE.md` - 触发词使用说明
- `DOUBAO_VISION_FINAL.md` - 豆包视觉API实现说明
- `CONFIG_VERIFICATION.md` - 配置验证指南
