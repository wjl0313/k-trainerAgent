# 更新日志 - 图片存储结构优化

## 日期
2026-01-07

## 修改概述

将自动扩展功能的图片存储从临时目录改为按照训练规范的项目目录结构，并保留用户上传的原始图片。

## 主要改动

### 1. 新的目录结构

**之前**:
```
/tmp/k-trainer/expanded_images/
├── expanded_1_xxxxx.png
├── expanded_2_xxxxx.png
├── expanded_3_xxxxx.png
└── expanded_4_xxxxx.png
```
- ❌ 没有保留原始图片
- ❌ 不符合训练规范
- ❌ 没有 caption 文件
- ❌ 无法追溯来源

**现在**:
```
/tmp/k-trainer/projects/proj_abc12345/
├── raw/
│   └── original_xxxxx.jpg          # ✅ 保留原始图片
└── 10_Role_001/                    # ✅ 符合训练规范
    └── augmented/
        ├── pose_01_xxxxx.png       # ✅ 生成的图片
        ├── pose_01_xxxxx.txt       # ✅ 配对的 caption
        ├── pose_02_xxxxx.png
        ├── pose_02_xxxxx.txt
        └── ...
```

### 2. Caption 文件自动生成

每张生成的图片都有对应的 `.txt` 标注文件：

```
zimg_char_role_001, 保持角色外观和画风不变，改为站立姿态，全身像，正面视角，简洁背景
```

格式：`<触发词>, <提示词>`

### 3. 前端显示优化

- ✅ 保留用户上传的原始图片（显示在第一位）
- ✅ 显示所有扩展生成的图片
- ✅ 提示信息更详细（包含原始图片、扩展图片、项目路径）

**提示示例**：
```
🎉 数据集生成成功！
• 原始图片: 1 张
• 扩展图片: 4 张
• 总计: 5 张训练图片
• 项目路径: /tmp/k-trainer/projects/proj_abc12345
```

### 4. API 返回值优化

**新增字段**：
```json
{
  "success": true,
  "project_id": "proj_abc12345",
  "project_path": "/tmp/k-trainer/projects/proj_abc12345",
  "expanded_images": [
    "http://localhost:8000/projects/proj_abc12345/raw/original_xxx.jpg",
    "http://localhost:8000/projects/proj_abc12345/10_Role_001/augmented/pose_01_xxx.png",
    "..."
  ],
  "details": {
    "all_images": [...],
    "original_image": {...},
    "augmented_images": [...]
  },
  "total_images": 5,
  "total_generated": 4,
  "total_requested": 4
}
```

## 修改的文件

### 后端 (k-trainerAgent)

1. **`app/api/v1/endpoints/training.py`**
   - 创建项目目录结构 (`proj_id/raw/`, `proj_id/10_Role_001/augmented/`)
   - 保存原始图片到 `raw/` 目录
   - 保存生成图片到 `augmented/` 目录
   - 自动生成 caption 文件
   - 返回包含原始图片的完整列表

2. **`main.py`**
   - 挂载 `/projects` 静态文件目录
   - 允许前端访问项目中的所有图片

3. **新增文档**:
   - `DATASET_STRUCTURE.md` - 数据集存储结构详细说明
   - `CHANGELOG_IMAGE_STORAGE.md` - 本更新日志

4. **更新文档**:
   - `AUTO_EXPAND_README.md` - 更新存储位置说明

### 前端 (k-trainer)

1. **`components/TrainConfig.vue`**
   - 显示包含原始图片的完整列表
   - 更新提示信息格式
   - 显示项目路径信息

## 优势

### 1. 符合训练规范 ✅
- 目录结构遵循 Training Agent Plan
- 支持多角色训练（`10_Role_001`, `10_Role_002` 等）
- Repeat 次数可配置（目录名前缀）

### 2. 数据完整性 ✅
- 保留原始上传图片
- 自动生成 caption 标注
- 可追溯数据来源

### 3. 易于管理 ✅
- 按项目组织数据
- 便于备份和清理
- 支持手动添加图片

### 4. 训练友好 ✅
- 可直接用于训练（指定项目目录即可）
- 支持多角色合并训练
- Caption 格式标准化

## 向后兼容

- ✅ 保留 `/temp` 挂载（兼容旧代码）
- ✅ API 接口不变（只是返回值增强）
- ✅ 前端逻辑兼容旧返回格式

## 使用示例

### 查看生成的数据

**Windows**:
```powershell
# 查看项目列表
dir C:\Users\<用户名>\AppData\Local\Temp\k-trainer\projects\

# 查看某个项目
dir C:\Users\<用户名>\AppData\Local\Temp\k-trainer\projects\proj_abc12345\
```

**Linux/Mac**:
```bash
# 查看项目列表
ls -l /tmp/k-trainer/projects/

# 查看某个项目
tree /tmp/k-trainer/projects/proj_abc12345/
```

### 用于训练

```python
# 训练配置示例
train_config = {
    "train_data_dir": "/tmp/k-trainer/projects/proj_abc12345/10_Role_001",
    "repeat": 10,  # 从目录名读取
    "trigger_word": "zimg_char_role_001"
}
```

### 备份项目

```bash
# 备份重要项目
cp -r /tmp/k-trainer/projects/proj_abc12345 ~/backups/my_character_001/

# 或打包
tar -czf my_character_001.tar.gz /tmp/k-trainer/projects/proj_abc12345
```

## 测试建议

1. **基本功能测试**
   - 上传图片 → 点击自动扩展 → 检查生成结果
   - 验证原始图片显示在列表第一位
   - 验证项目目录结构正确

2. **文件检查**
   - 检查 `raw/` 目录包含原始图片
   - 检查 `augmented/` 目录包含生成图片
   - 检查每张图片都有对应的 `.txt` caption

3. **URL 访问**
   - 测试原始图片 URL 可访问
   - 测试生成图片 URL 可访问

4. **训练集成**
   - 使用生成的数据集进行训练
   - 验证 caption 格式正确
   - 验证 Repeat 配置生效

## 后续优化建议

1. **多角色支持**
   - 允许一次生成多个角色（`10_Role_001`, `10_Role_002` 等）
   - 支持不同角色的不同 Repeat 次数

2. **Caption 编辑**
   - 提供前端界面编辑 caption
   - 支持批量修改 caption

3. **数据集管理**
   - 项目列表界面
   - 项目删除/备份功能
   - 数据集统计信息

4. **训练集成**
   - 直接从前端触发训练
   - 自动读取项目配置
   - 训练进度监控

## 问题反馈

如有问题请查看：
- `DATASET_STRUCTURE.md` - 详细的目录结构说明
- `AUTO_EXPAND_README.md` - 完整的使用文档
- `QUICK_TEST.md` - 测试指南
