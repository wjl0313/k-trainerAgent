# 数据集存储结构说明

## 概述

自动扩展功能会按照训练规范创建完整的项目目录结构，包含原始图片、扩展图片和对应的 caption 标注文件。

## 目录结构

每次点击"自动扩展"都会创建一个新的项目：

```
d:\k-trainer\datasets\projects\
├── proj_abc12345\                  # 项目 1
│   ├── original_xxxxx.jpg          # 原始上传图片（保存在项目根目录）
│   └── 10_Role_001\               # 角色 1（Repeat=10，训练时重复10次）
│       ├── pose_01_xxxxx.png       # 姿态 1
│       ├── pose_01_xxxxx.txt       # 姿态 1 的 caption
│       ├── pose_02_xxxxx.png       # 姿态 2
│       ├── pose_02_xxxxx.txt       # 姿态 2 的 caption
│       ├── pose_03_xxxxx.png       # 姿态 3
│       ├── pose_03_xxxxx.txt       # 姿态 3 的 caption
│       ├── pose_04_xxxxx.png       # 姿态 4（如果生成成功）
│       └── pose_04_xxxxx.txt       # 姿态 4 的 caption
│
└── proj_def67890\                  # 项目 2
    └── ...                         # 相同结构
```

## 目录说明

### 项目根目录 - 原始图片
- **用途**：保存用户上传的原始图片
- **位置**：直接在项目根目录（`proj_abc12345/`）
- **文件命名**：`original_<文件名>`
- **重要性**：可以作为训练的一部分，或者用于后续的参考

### `10_Role_001/` - 角色目录（简化版）
- **命名规则**：`<Repeat>_Role_<ID>`
  - `10` = Repeat 次数（训练时该角色的重复次数）
  - `Role_001` = 角色 ID
- **用途**：直接存放该角色的所有训练图片和 caption
- **内容**：
  - AI 生成的扩展图片（`pose_01_xxxxx.png`）
  - 对应的 caption 文件（`pose_01_xxxxx.txt`）
- **可扩展**：可以创建多个角色目录（`10_Role_002`, `10_Role_003` 等）

## Caption 文件格式

每个 `.txt` 文件包含该图片的文本描述：

```
zimg_char_role_001, 保持角色外观和画风不变，改为站立姿态，全身像，正面视角，简洁背景
```

格式：`<触发词>, <提示词>`

- **触发词**：`zimg_char_role_001` - 用于训练和推理时触发该角色
- **提示词**：描述图片内容（姿态、场景等）

## 实际文件位置

### Windows (默认)
```
d:\k-trainer\datasets\projects\proj_xxxxxxxx\
```

### 自定义路径
可以在 `.env` 文件中配置：
```
TEMP_DIR=/your/custom/path
```

## 如何访问图片

### 通过 HTTP（前端显示）
```
http://localhost:8000/projects/proj_xxxxxxxx/raw/original_xxxxx.jpg
http://localhost:8000/projects/proj_xxxxxxxx/10_Role_001/augmented/pose_01_xxxxx.png
```

### 通过文件系统（训练使用）
直接使用本地路径访问：
```
/tmp/k-trainer/projects/proj_xxxxxxxx/10_Role_001/augmented/
```

## 用于训练

### 方法 1: 指定角色目录

如果只训练一个角色：
```bash
--train_data_dir=d:/k-trainer/datasets/projects/proj_xxxxxxxx/10_Role_001
```

### 方法 2: 指定项目目录

如果训练多个角色：
```bash
--train_data_dir=d:/k-trainer/datasets/projects/proj_xxxxxxxx
```

训练程序会自动：
1. 扫描所有 `<Repeat>_Role_<ID>` 目录
2. 根据目录名提取 Repeat 次数
3. 读取 `augmented/` 中的图片和 caption

### 方法 3: 合并到一个目录

如果需要传统的单目录结构：
```bash
# 创建合并目录
mkdir d:\k-trainer\datasets\merged_001

# 复制所有图片和 caption
copy d:\k-trainer\datasets\projects\proj_*\10_Role_*\*.png d:\k-trainer\datasets\merged_001\
copy d:\k-trainer\datasets\projects\proj_*\10_Role_*\*.txt d:\k-trainer\datasets\merged_001\
```

## 数据管理建议

### 保留原始项目结构
- ✅ 便于追溯每个角色的来源
- ✅ 便于管理多个角色
- ✅ 便于重新生成或调整

### 定期清理旧项目
```bash
# Windows
# 查看项目大小
dir d:\k-trainer\datasets\projects

# 删除旧项目
rmdir /s /q d:\k-trainer\datasets\projects\proj_old12345
```

### 备份重要项目
```bash
# 备份到其他位置
xcopy /e /i d:\k-trainer\datasets\projects\proj_abc12345 e:\backups\k-trainer\proj_abc12345
```

## Caption 自定义

如果需要修改 caption，编辑对应的 `.txt` 文件：

```bash
# Windows 记事本编辑
notepad d:\k-trainer\datasets\projects\proj_abc12345\10_Role_001\pose_01_xxxxx.txt
```

Caption 建议格式：
```
<触发词>, <核心特征>, <姿态>, <场景>, <画风>
```

示例：
```
zimg_char_role_001, 1girl, short brown hair, blue eyes, standing, outdoor, anime style
```

## 多角色训练示例

如果要训练多个角色（未来功能）：

```
/tmp/k-trainer/projects/proj_multi/
├── 10_Role_001/     # 角色 1 (Repeat=10)
│   └── augmented/   # 10 张图片
├── 10_Role_002/     # 角色 2 (Repeat=10)
│   └── augmented/   # 10 张图片
└── 15_Role_003/     # 角色 3 (Repeat=15，重要角色多训练)
    └── augmented/   # 15 张图片
```

训练时指定项目目录即可：
```bash
--train_data_dir=/tmp/k-trainer/projects/proj_multi
```

## 常见问题

### Q: 为什么要分 raw/ 和 augmented/?
A: 
- `raw/` 保留原始图片作为参考
- `augmented/` 存放 AI 生成的扩展图片
- 两者可以分别或合并用于训练

### Q: 为什么是 10_Role_001?
A: 
- `10` 是 Repeat 次数，表示训练时每张图片重复10次
- `Role_001` 是角色 ID，支持多角色训练
- 这是 LoRA 训练的标准命名规范

### Q: Caption 文件可以删除吗？
A: 不建议删除。Caption 文件用于训练时告诉模型每张图片的内容，删除会影响训练效果。

### Q: 可以手动添加图片吗？
A: 可以！将图片复制到 `augmented/` 目录，并创建同名的 `.txt` caption 文件。

### Q: 项目太多了怎么办？
A: 定期清理不需要的项目，或将重要项目备份到其他硬盘/位置。所有数据都在 `d:\k-trainer\datasets` 目录下，便于管理。

## 总结

- ✅ **原始图片**保存在 `raw/` - 不会丢失
- ✅ **生成图片**保存在 `10_Role_001/augmented/` - 符合训练规范
- ✅ **Caption 文件**自动生成 - 每张图配对一个 `.txt`
- ✅ **目录结构**规范化 - 可直接用于训练
- ✅ **支持扩展**- 可添加更多角色和图片
