# 任务管理系统文档

## 概述

K-Trainer 项目已实现任务管理系统，用于跟踪和管理训练项目的整个生命周期。当用户上传的图片不在项目文件夹中时，系统会创建新的项目文件夹，并同时创建一个对应的任务ID，将项目ID、图片信息等相关数据保存到JSON文档中。

## 核心组件

### 1. TaskManager 类

**文件位置**: `d:\k-trainer\api\task_manager.py`

**功能**: 负责创建、读取、更新和删除任务信息。

#### 主要方法

| 方法 | 说明 |
|------|------|
| `generate_task_id()` | 生成新的任务ID (格式: `task_xxxxxxxx`) |
| `create_task()` | 创建新任务并保存到JSON文件 |
| `read_task()` | 读取任务信息 |
| `update_task()` | 更新任务信息 |
| `update_task_status()` | 更新任务状态 |
| `add_images_to_task()` | 向任务添加图片 |
| `update_labeled_status()` | 更新图片打标状态 |
| `find_task_by_project_id()` | 根据项目ID查找任务 |
| `list_all_tasks()` | 列出所有任务 |
| `delete_task()` | 删除任务 |

### 2. JSON 数据结构

#### 任务信息结构

```json
{
  "task_id": "task_abc123def456",
  "project_id": "proj_12345678",
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_12345678\\10_Role_001",
  "created_at": "2026-01-09T10:57:00.123456",
  "updated_at": "2026-01-09T11:30:15.654321",
  "status": "uploading",
  "images": [
    {
      "filename": "img_001_abc12345.jpg",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_12345678\\10_Role_001\\img_001_abc12345.jpg",
      "action": "uploaded",
      "added_at": "2026-01-09T10:57:00.123456",
      "labeled": false
    },
    {
      "filename": "img_002_def67890.jpg",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_12345678\\10_Role_001\\img_002_def67890.jpg",
      "action": "uploaded",
      "added_at": "2026-01-09T10:58:30.987654",
      "labeled": true
    }
  ],
  "total_images": 5,
  "labeled_count": 1,
  "metadata": {
    "trigger_word": "a photo of TOK",
    "training_steps": 1500,
    "learning_rate": 0.0001,
    "batch_size": 1
  }
}
```

#### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务唯一标识符 |
| `project_id` | string | 项目ID |
| `project_path` | string | 项目文件夹路径 |
| `created_at` | string | 创建时间 (ISO 8601) |
| `updated_at` | string | 更新时间 (ISO 8601) |
| `status` | string | 任务状态 (见下方状态说明) |
| `images` | array | 图片列表 |
| `total_images` | int | 图片总数 |
| `labeled_count` | int | 已打标的图片数量 |
| `metadata` | object | 训练配置元数据 |

#### 任务状态

| 状态 | 说明 |
|------|------|
| `created` | 任务已创建 |
| `uploading` | 正在上传图片 |
| `labeling` | 正在打标 |
| `training` | 正在训练 |
| `completed` | 训练完成 |
| `failed` | 训练失败 |

#### 图片动作类型

| 动作 | 说明 |
|------|------|
| `uploaded` | 新上传的图片 |
| `existing` | 已存在于项目目录的图片 |
| `copied` | 从外部复制的图片 |

### 3. 文件存储

**存储位置**: `datasets/tasks/`

**命名格式**: `{task_id}.json`

**示例**: `datasets/tasks/task_abc123def456.json`

## API 端点

### 任务管理 API

#### 1. 列出所有任务

```http
GET /api/tasks
```

**响应**:
```json
{
  "success": true,
  "tasks": [...],
  "total": 10
}
```

#### 2. 获取任务详情

```http
GET /api/tasks/{task_id}
```

**响应**:
```json
{
  "success": true,
  "task": {
    "task_id": "task_xxx",
    "project_id": "proj_xxx",
    ...
  }
}
```

#### 3. 根据项目ID获取任务

```http
GET /api/tasks/by-project/{project_id}
```

**响应**:
```json
{
  "success": true,
  "task": {
    "task_id": "task_xxx",
    "project_id": "proj_xxx",
    ...
  }
}
```

#### 4. 更新任务信息

```http
PUT /api/tasks/{task_id}
```

**请求体**:
```json
{
  "updates": {
    "status": "training",
    "metadata": {
      "trigger_word": "TOK"
    }
  }
}
```

**响应**:
```json
{
  "success": true,
  "task": {...},
  "message": "任务更新成功"
}
```

#### 5. 删除任务

```http
DELETE /api/tasks/{task_id}
```

**响应**:
```json
{
  "success": true,
  "message": "任务 task_xxx 已删除"
}
```

### 修改的现有 API

#### 1. 上传图片 API

**端点**: `POST /api/upload-images`

**新增响应字段**:
```json
{
  "success": true,
  "project_id": "proj_xxx",
  "task_id": "task_xxx",  // ← 新增
  "project_path": "...",
  "images": [...]
}
```

#### 2. 处理图片路径 API

**端点**: `POST /api/process-images`

**新增响应字段**:
```json
{
  "success": true,
  "project_id": "proj_xxx",
  "task_id": "task_xxx",  // ← 新增
  "project_path": "...",
  "images": [...]
}
```

## 工作流程

### 场景 1: 创建新项目

```
用户上传外部图片
  ↓
检测: 图片不在 datasets 目录中
  ↓
创建新项目ID: proj_12345678
  ↓
创建项目目录: datasets/projects/proj_12345678/10_Role_001
  ↓
创建任务: task_abc123def456
  ↓
保存任务JSON: datasets/tasks/task_abc123def456.json
  ↓
复制图片到项目目录
  ↓
更新任务信息（添加图片列表）
  ↓
返回 project_id 和 task_id 给前端
  ↓
前端保存 projectId 和 taskId ✅
```

### 场景 2: 使用已有项目

```
用户上传项目内的图片
  ↓
检测: 图片在 datasets/projects/proj_xxx/ 中
  ↓
使用已有项目ID: proj_xxx
  ↓
查找已有任务
  ↓
找到任务: task_xyz987uvw654
  ↓
更新任务信息（添加新图片）
  ↓
返回 project_id 和 task_id 给前端
  ↓
前端保存 projectId 和 taskId ✅
```

### 场景 3: 完整训练流程

```
1. 上传图片
   status: created → uploading
   images: [img1, img2, ...]
   labeled_count: 0

2. 自动打标
   status: uploading → labeling
   images: [..., labeled: true]
   labeled_count: 5

3. 开始训练
   status: labeling → training
   metadata: {trigger_word, steps, lr, ...}

4. 训练完成
   status: training → completed
   updated_at: 2026-01-09T12:30:00
```

## 前端集成

### Vue 组件修改

**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

#### 1. 添加 taskId 数据字段

```javascript
data() {
  return {
    projectId: null,
    taskId: null,  // ← 新增
    projectPath: null,
    uploadedImages: [],
    // ...
  }
}
```

#### 2. 保存 task_id

在 `uploadFiles()` 和 `processFilePaths()` 中：

```javascript
if (result.project_id) {
  this.projectId = result.project_id;
  this.taskId = result.task_id;  // ← 新增
  this.projectKtrainerPath = result.project_path;
  console.log(`[INFO] 项目ID: ${this.projectId}, 任务ID: ${this.taskId}`);
}
```

#### 3. 使用 task_id

后续可以用 `this.taskId` 来:
- 查询任务状态
- 更新训练配置
- 记录训练进度
- 关联训练结果

## 调试日志

### 创建新项目时

```
[INFO] Created new project: proj_12345678
[INFO] Project directory: D:\k-trainer\datasets\projects\proj_12345678\10_Role_001
[INFO] Created task: task_abc123def456
[INFO] Updated task task_abc123def456 with 5 images
[INFO] 项目ID: proj_12345678, 任务ID: task_abc123def456
```

### 使用已有项目时

```
[INFO] Found existing project: proj_12345678
[INFO] Project directory: D:\k-trainer\datasets\projects\proj_12345678\10_Role_001
[INFO] Found existing task: task_abc123def456
[INFO] Updated task task_abc123def456 with 8 images
[INFO] 项目ID: proj_12345678, 任务ID: task_abc123def456
```

## 使用示例

### Python 后端

```python
# 初始化任务管理器
from api.task_manager import TaskManager
from pathlib import Path

task_manager = TaskManager(Path("datasets"))

# 创建任务
task_info = task_manager.create_task(
    project_id="proj_12345678",
    project_path="datasets/projects/proj_12345678/10_Role_001",
    images=[],
    metadata={"trigger_word": "TOK"}
)

# 更新任务
task_manager.update_task(task_info["task_id"], {
    "status": "labeling",
    "labeled_count": 3
})

# 查找任务
task = task_manager.find_task_by_project_id("proj_12345678")
print(f"Task ID: {task['task_id']}")
```

### JavaScript 前端

```javascript
// 获取任务信息
async getTaskInfo() {
  if (!this.taskId) return;
  
  const response = await fetch(`http://localhost:8198/api/tasks/${this.taskId}`);
  const result = await response.json();
  
  if (result.success) {
    console.log('任务信息:', result.task);
    console.log('打标进度:', `${result.task.labeled_count}/${result.task.total_images}`);
  }
}

// 更新训练配置
async updateTrainingConfig(config) {
  if (!this.taskId) return;
  
  const response = await fetch(`http://localhost:8198/api/tasks/${this.taskId}`, {
    method: 'PUT',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      updates: {
        metadata: config,
        status: 'training'
      }
    })
  });
  
  const result = await response.json();
  console.log('配置已更新:', result.task.metadata);
}
```

## 数据持久化

### 存储结构

```
datasets/
  ├── projects/
  │   ├── proj_12345678/
  │   │   └── 10_Role_001/
  │   │       ├── img_001_abc.jpg
  │   │       ├── img_001_abc.txt
  │   │       └── ...
  │   └── proj_87654321/
  │       └── 10_Role_001/
  │           └── ...
  └── tasks/
      ├── task_abc123def456.json  ← 对应 proj_12345678
      └── task_xyz987uvw654.json  ← 对应 proj_87654321
```

### 数据关联

- **项目目录** → **任务文件**: 通过 `project_id` 关联
- **任务文件** → **图片文件**: 通过 `images[].path` 关联
- **图片文件** → **标签文件**: 通过 `{filename}.txt` 关联

## 优势总结

### 1. 完整的任务追踪
- ✅ 每个项目都有对应的任务ID
- ✅ 记录完整的图片列表和状态
- ✅ 追踪从上传到训练的整个流程

### 2. 灵活的状态管理
- ✅ 任务状态清晰 (created/uploading/labeling/training/completed)
- ✅ 图片打标状态实时更新
- ✅ 支持中断和恢复

### 3. 可扩展的元数据
- ✅ 存储训练配置参数
- ✅ 可添加自定义字段
- ✅ 便于后续功能扩展

### 4. 易于调试和维护
- ✅ JSON 格式易读
- ✅ 详细的日志输出
- ✅ 清晰的 API 接口

## 未来扩展

### 可能的增强功能

1. **训练历史记录**
   - 记录每次训练的参数和结果
   - 保存训练过程中的loss曲线
   - 支持版本对比

2. **任务队列管理**
   - 支持多任务并行
   - 任务优先级排序
   - 资源分配优化

3. **数据统计分析**
   - 项目数量统计
   - 打标效率分析
   - 训练时间估算

4. **任务分享和导入**
   - 导出任务配置
   - 导入已有任务
   - 团队协作支持

## 相关文档

- `REMOVE_IMAGE_AND_FOLDER_LOAD_FIX.md` - 删除图片和文件夹加载
- `AUTO_EXPAND_LABEL_CHECK_FIX.md` - 自动扩展后打标检测
- `LABEL_STATUS_FIX.md` - 打标状态修复

---

**总结**: 任务管理系统通过JSON文档记录项目全生命周期信息，实现完整的任务追踪和状态管理！✨
