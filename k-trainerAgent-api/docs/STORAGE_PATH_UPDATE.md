# 存储路径更新说明

## 📁 新的存储位置

所有生成的项目数据现在保存在 **`d:\k-trainer\datasets`** 目录下，而不是系统临时目录。

---

## 🎯 更改原因

**之前**：数据保存在系统临时目录
- Windows: `C:\Users\用户名\AppData\Local\Temp\k-trainer\`
- 问题：
  - ❌ 路径太深，不易查找
  - ❌ 临时目录可能被系统清理
  - ❌ 不便于管理和备份

**现在**：数据保存在项目目录
- **`d:\k-trainer\datasets`**
- 优势：
  - ✅ 路径清晰，易于访问
  - ✅ 与项目代码在同一位置
  - ✅ 方便管理、备份和分享
  - ✅ 不会被系统自动清理

---

## 📂 完整目录结构

```
d:\k-trainer\
├── datasets\                      # ⭐ 新增：所有数据存储在这里
│   └── projects\
│       ├── proj_abc12345\         # 项目 1
│       │   ├── original_xxx.jpg
│       │   └── 10_Role_001\
│       │       ├── pose_01.png
│       │       └── pose_01.txt
│       └── proj_def67890\         # 项目 2
│           └── ...
│
├── frontend\                      # 前端代码
├── api\                          # 后端 API
└── ...
```

---

## 🔧 配置说明

### 默认配置

默认路径已设置为 `d:/k-trainer/datasets`，无需额外配置。

### 自定义路径（可选）

如果需要使用其他路径，可以在 `.env` 文件中配置：

**创建/编辑 `.env` 文件**：
```bash
# 复制示例文件
copy .env.example .env

# 编辑配置
notepad .env
```

**添加自定义路径**：
```env
# 自定义存储路径
TEMP_DIR=e:/my-training-data

# 或者使用绝对路径
TEMP_DIR=C:/Users/YourName/Documents/k-trainer-data
```

---

## 🚀 如何使用

### 1. 首次启动

直接启动服务即可，系统会自动创建 `d:\k-trainer\datasets` 目录：

```bash
cd d:\k-trainerAgent
python main.py
```

**日志输出**：
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
[INFO] Storage directory created: d:\k-trainer\datasets
```

### 2. 查看生成的数据

**打开文件管理器**：
```
Win + E → 进入 d:\k-trainer\datasets\projects
```

或者通过命令行：
```bash
# 查看所有项目
dir d:\k-trainer\datasets\projects

# 打开项目目录
explorer d:\k-trainer\datasets\projects
```

### 3. 训练时使用

直接指定项目路径：
```bash
--train_data_dir=d:/k-trainer/datasets/projects/proj_abc12345/10_Role_001
```

---

## 📊 数据管理

### 查看磁盘使用

```bash
# Windows
dir /s d:\k-trainer\datasets

# 或使用图形界面
explorer d:\k-trainer\datasets
```

### 备份项目

```bash
# 备份单个项目到其他位置
xcopy /e /i d:\k-trainer\datasets\projects\proj_abc12345 e:\backups\proj_abc12345

# 压缩备份
# 右键 proj_abc12345 文件夹 → 发送到 → 压缩(zipped)文件夹
```

### 清理旧项目

```bash
# 删除不需要的项目
rmdir /s /q d:\k-trainer\datasets\projects\proj_old12345

# 或通过文件管理器手动删除
explorer d:\k-trainer\datasets\projects
```

---

## 🔄 迁移现有数据（如果有）

如果你之前使用了旧版本，可以迁移数据：

### 步骤 1: 查找旧数据

旧数据可能在：
```
C:\Users\<用户名>\AppData\Local\Temp\k-trainer\projects\
```

### 步骤 2: 复制到新位置

```bash
# 复制所有旧项目
xcopy /e /i "C:\Users\<用户名>\AppData\Local\Temp\k-trainer\projects" "d:\k-trainer\datasets\projects"
```

### 步骤 3: 验证

```bash
# 查看新位置的项目
dir d:\k-trainer\datasets\projects
```

---

## 🌐 HTTP 访问路径

**不变**！前端仍然通过相同的 URL 访问图片：

```
http://localhost:8000/projects/proj_xxxxxxxx/original_xxxxx.jpg
http://localhost:8000/projects/proj_xxxxxxxx/10_Role_001/pose_01_xxxxx.png
```

后端会自动从新的存储路径提供文件。

---

## ⚙️ 技术细节

### 代码更改

**`app/core/config.py`**:
```python
# 修改前
TEMP_DIR: Path = Path("/tmp/k-trainer")

# 修改后
TEMP_DIR: Path = Path("d:/k-trainer/datasets")
```

### 路径解析

- **Windows**: `d:/k-trainer/datasets` 自动转换为 `d:\k-trainer\datasets`
- **跨平台兼容**: 使用 `pathlib.Path` 自动处理路径分隔符

---

## 📝 更新的文档

以下文档已更新为新路径：

1. ✅ `AUTO_EXPAND_README.md`
2. ✅ `DATASET_STRUCTURE.md`
3. ✅ `QUICK_START.md`
4. ✅ `WORKFLOW_STEPS.md`
5. ✅ `.env.example`

---

## 🐛 故障排查

### 问题 1: 找不到生成的图片

**解决**：
```bash
# 确认目录是否存在
dir d:\k-trainer\datasets\projects

# 检查服务日志
# 查找类似 "[INFO] Project saved at: d:\k-trainer\datasets\projects\proj_xxx"
```

### 问题 2: 权限错误

**解决**：
- 确保 `d:\k-trainer` 目录有写入权限
- 如果在网络驱动器，建议使用本地磁盘

### 问题 3: 磁盘空间不足

**解决**：
- 检查 D 盘剩余空间：`dir d:\`
- 或配置到其他磁盘：`.env` 中设置 `TEMP_DIR=e:/k-trainer/datasets`

---

## 💡 建议

### 1. 定期备份

**重要项目备份到云盘**：
```bash
# 复制到 OneDrive/Google Drive
xcopy /e /i d:\k-trainer\datasets\projects\proj_important e:\OneDrive\k-trainer-backups\proj_important
```

### 2. 磁盘监控

保持至少 **10GB** 可用空间用于训练数据：
- 每个项目约 50-200MB
- 训练模型额外需要 1-5GB

### 3. 目录组织

可以创建子目录分类：
```
d:\k-trainer\datasets\
├── projects\          # 当前项目
├── archive\          # 归档项目
└── exports\          # 导出的数据集
```

---

## 📞 需要帮助？

如果遇到路径相关问题：

1. **检查配置**: 查看 `.env` 文件中的 `TEMP_DIR` 设置
2. **查看日志**: 启动服务时注意日志中的路径信息
3. **手动创建**: 如果目录不存在，手动创建 `d:\k-trainer\datasets`
4. **权限检查**: 确保目录有读写权限

---

## ✅ 总结

- 📁 新路径：`d:\k-trainer\datasets`
- ✅ 更易管理
- ✅ 更安全（不会被清理）
- ✅ 更方便（与项目代码在一起）
- ⚙️ 可自定义（通过 `.env` 配置）

**现在你可以在 `d:\k-trainer\datasets\projects` 中轻松找到所有生成的数据！** 🎉
