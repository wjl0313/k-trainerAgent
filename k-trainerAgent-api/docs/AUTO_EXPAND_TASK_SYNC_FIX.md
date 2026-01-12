# 自动扩展任务同步修复文档

## 修复的问题

### 问题描述

**症状**:
1. 使用自动扩展功能生成图片后，图片被保存到 `datasets/projects/proj_xxx/10_Role_001/` 文件夹
2. 但是 `datasets/tasks/task_xxx.json` 中没有记录这些图片
3. 再次从历史任务下拉框选择该项目时，无法显示扩展后的数据集图片

**根本原因**:
1. k-trainerAgent 的 `auto-expand` API 只生成图片，不创建任务
2. 前端 `autoExpand()` 方法完成后没有调用 k-trainer 的任务管理 API
3. 导致图片文件夹和任务JSON不同步

## 修复方案

### 1. 前端修复 - 自动扩展后创建/同步任务

**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

#### 修改 autoExpand() 方法

**修复前**:
```javascript
// 保存项目 ID 和路径
this.projectId = result.project_id;
this.taskId = result.task_id;  // ❌ auto-expand API 不返回 task_id
this.projectPath = result.project_path;

// ❌ 没有创建或同步任务
await this.checkLabelStatus();
```

**修复后**:
```javascript
// 保存项目 ID 和路径
this.projectId = result.project_id;
this.projectPath = result.project_path;
this.projectKtrainerPath = result.project_path;

// ✅ 创建或查找任务，然后同步图片信息
await this.ensureTaskAndSync();

// 检查打标状态
await this.checkLabelStatus();
```

#### 新增 ensureTaskAndSync() 方法

```javascript
async ensureTaskAndSync() {
  /**
   * 确保任务存在，并同步图片信息
   * 用于自动扩展后创建或查找任务
   */
  if (!this.projectId) {
    console.warn('[WARN] 没有项目ID，无法创建任务');
    return;
  }
  
  try {
    // 1. 查找是否已有该项目的任务
    console.log(`[INFO] 查找项目 ${this.projectId} 的任务...`);
    
    const findResponse = await fetch(`http://localhost:8198/api/tasks/by-project/${this.projectId}`);
    
    if (findResponse.ok) {
      // ✅ 找到现有任务
      const findResult = await findResponse.json();
      if (findResult.success && findResult.task) {
        this.taskId = findResult.task.task_id;
        console.log(`[INFO] 找到现有任务: ${this.taskId}`);
      }
    } else if (findResponse.status === 404) {
      // ✅ 任务不存在，创建新任务
      console.log('[INFO] 任务不存在，创建新任务...');
      
      // 准备图片列表
      const imagesList = [];
      for (const img of this.uploadedImages) {
        const filename = img.preview.split('/').pop();
        imagesList.push({
          filename: filename,
          path: `${this.projectPath}\\${filename}`,
          action: 'expanded',
          added_at: new Date().toISOString(),
          labeled: false
        });
      }
      
      // 创建任务
      const createResponse = await fetch('http://localhost:8198/api/tasks/create-from-expand', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          project_id: this.projectId,
          project_path: this.projectPath,
          images: imagesList
        })
      });
      
      if (createResponse.ok) {
        const createResult = await createResponse.json();
        this.taskId = createResult.task_id;
        console.log(`[INFO] ✅ 创建新任务: ${this.taskId}`);
        
        // 刷新任务列表并自动选中
        await this.loadHistoricalTasks();
        this.selectedTaskId = this.taskId;
        
        return;
      }
    }
    
    // 2. 同步图片信息到任务
    await this.syncTaskImages();
    
    // 3. 刷新任务列表并自动选中
    await this.loadHistoricalTasks();
    this.selectedTaskId = this.taskId;
    
  } catch (error) {
    console.error('[ERROR] 确保任务存在失败:', error);
  }
}
```

#### 新增 syncTaskImages() 方法

```javascript
async syncTaskImages() {
  /**
   * 同步图片信息到任务JSON
   */
  if (!this.taskId) {
    console.warn('[WARN] 没有任务ID，跳过图片同步');
    return;
  }
  
  try {
    console.log(`[INFO] 同步任务 ${this.taskId} 的图片信息...`);
    
    // 准备图片列表
    const imagesList = [];
    
    for (const img of this.uploadedImages) {
      const filename = img.preview.split('/').pop();
      const projectPath = this.projectPath || `datasets/projects/${this.projectId}/10_Role_001`;
      
      imagesList.push({
        filename: filename,
        path: `${projectPath}\\${filename}`,
        action: 'expanded',
        added_at: new Date().toISOString(),
        labeled: img.labeled || false
      });
    }
    
    // 调用后端API更新任务
    const response = await fetch(`http://localhost:8198/api/tasks/${this.taskId}`, {
      method: 'PUT',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        updates: {
          images: imagesList,
          total_images: imagesList.length,
          status: 'labeling'
        }
      })
    });
    
    if (response.ok) {
      const result = await response.json();
      console.log(`[INFO] ✅ 任务同步成功，已记录 ${imagesList.length} 张图片`);
    }
  } catch (error) {
    console.error('[ERROR] 同步任务图片失败:', error);
  }
}
```

### 2. 后端新增 - 创建任务API

**文件**: `d:\k-trainer\api\server.py`

#### 新增 /api/tasks/create-from-expand 端点

```python
class CreateTaskFromExpandRequest(BaseModel):
    """从自动扩展创建任务请求"""
    project_id: str
    project_path: str
    images: List[Dict[str, Any]]


@app.post("/api/tasks/create-from-expand")
async def create_task_from_expand(request: CreateTaskFromExpandRequest):
    """从自动扩展创建任务"""
    try:
        # 创建任务
        task_info = task_manager.create_task(
            project_id=request.project_id,
            project_path=request.project_path,
            images=request.images,
            metadata={
                "source": "auto_expand",
                "trigger_word": "",
                "training_steps": 1500,
                "learning_rate": 0.0001,
                "batch_size": 1
            }
        )
        
        print(f"[INFO] Created task from auto-expand: {task_info['task_id']} for project: {request.project_id}")
        
        return {
            "success": True,
            "task_id": task_info["task_id"],
            "task": task_info,
            "message": "任务创建成功"
        }
    except Exception as e:
        print(f"[ERROR] Failed to create task from expand: {str(e)}")
        raise HTTPException(500, f"创建任务失败: {str(e)}")
```

## 工作流程

### 场景 1: 首次自动扩展

```
用户上传1张图片
  ↓
点击"自动扩展"
  ↓
k-trainerAgent 生成4张图片
返回 project_id 和 expanded_images
  ↓
前端收到结果
  ↓
✅ 调用 ensureTaskAndSync()
  ↓
查找项目任务 (404 未找到)
  ↓
✅ 创建新任务
POST /api/tasks/create-from-expand
{
  project_id: "proj_xxx",
  project_path: "...",
  images: [
    {filename: "original_xxx.jpg", ...},
    {filename: "pose_01_xxx.png", ...},
    {filename: "pose_02_xxx.png", ...},
    {filename: "pose_03_xxx.png", ...},
    {filename: "pose_04_xxx.png", ...}
  ]
}
  ↓
✅ 创建 datasets/tasks/task_yyy.json
  ↓
✅ 刷新任务列表
✅ 下拉框自动选中该任务
  ↓
检查打标状态
  ↓
完成 ✅
```

### 场景 2: 继续扩展已有项目

```
已有项目 proj_xxx (任务 task_yyy)
  ↓
点击"自动扩展"
  ↓
k-trainerAgent 再生成4张图片
  ↓
前端收到结果
  ↓
✅ 调用 ensureTaskAndSync()
  ↓
查找项目任务 (找到 task_yyy)
  ↓
✅ 同步图片到任务
PUT /api/tasks/task_yyy
{
  updates: {
    images: [...新增的4张图片],
    total_images: 9
  }
}
  ↓
✅ 更新 datasets/tasks/task_yyy.json
  ↓
✅ 刷新任务列表
✅ 下拉框自动选中该任务
  ↓
检查打标状态
  ↓
完成 ✅
```

### 场景 3: 从历史任务加载

```
用户从下拉框选择 proj_xxx
  ↓
调用 loadTaskById()
  ↓
✅ 加载任务JSON中的图片 (5张)
  ↓
✅ 扫描文件夹 (发现额外的图片)
  ↓
✅ 显示所有图片 (包括JSON中的和文件夹中的)
  ↓
检查打标状态
  ↓
完成 ✅
```

## 调试日志

### 首次自动扩展

```
[INFO] 查找项目 proj_abc12345 的任务...
[INFO] 任务不存在，创建新任务...
[INFO] ✅ 创建新任务: task_xyz78910
[INFO] 项目ID: proj_abc12345, 任务ID: task_xyz78910
[INFO] 加载了 6 个历史任务
[DEBUG] 检查项目 proj_abc12345 的打标状态...
```

### 继续扩展

```
[INFO] 查找项目 proj_abc12345 的任务...
[INFO] 找到现有任务: task_xyz78910
[INFO] 同步任务 task_xyz78910 的图片信息...
[INFO] ✅ 任务同步成功，已记录 9 张图片
[INFO] 加载了 6 个历史任务
[DEBUG] 检查项目 proj_abc12345 的打标状态...
```

### 选择历史任务

```
[INFO] 加载任务: task_xyz78910
[INFO] 从任务JSON加载了 9 张图片
[INFO] 从文件夹扫描到 0 张JSON中没有的图片
[INFO] 总共 9 张图片
[DEBUG] 检查项目 proj_abc12345 的打标状态...
[DEBUG] 已更新打标状态: 5/9 张已打标
```

## 关键改进

### 1. 自动任务管理
- ✅ 自动扩展后自动创建或查找任务
- ✅ 图片信息自动记录到任务JSON
- ✅ 不需要手动操作

### 2. 智能同步
- ✅ 首次扩展创建新任务
- ✅ 继续扩展更新现有任务
- ✅ 文件夹和JSON保持同步

### 3. UI 同步
- ✅ 任务列表自动刷新
- ✅ 下拉框自动选中当前任务
- ✅ 用户体验流畅

### 4. 数据完整性
- ✅ 每张图片都有记录
- ✅ 打标状态正确跟踪
- ✅ 支持从文件夹恢复

## 新增 API

### POST /api/tasks/create-from-expand

**请求**:
```json
{
  "project_id": "proj_abc12345",
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_abc12345\\10_Role_001",
  "images": [
    {
      "filename": "original_image.jpg",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_abc12345\\10_Role_001\\original_image.jpg",
      "action": "expanded",
      "added_at": "2026-01-09T12:00:00",
      "labeled": false
    },
    {
      "filename": "pose_01_abc.png",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_abc12345\\10_Role_001\\pose_01_abc.png",
      "action": "expanded",
      "added_at": "2026-01-09T12:00:00",
      "labeled": false
    }
  ]
}
```

**响应**:
```json
{
  "success": true,
  "task_id": "task_xyz78910",
  "task": {
    "task_id": "task_xyz78910",
    "project_id": "proj_abc12345",
    "project_path": "D:\\k-trainer\\datasets\\projects\\proj_abc12345\\10_Role_001",
    "created_at": "2026-01-09T12:00:00",
    "updated_at": "2026-01-09T12:00:00",
    "status": "created",
    "images": [...],
    "total_images": 5,
    "labeled_count": 0,
    "metadata": {
      "source": "auto_expand",
      "trigger_word": "",
      "training_steps": 1500,
      "learning_rate": 0.0001,
      "batch_size": 1
    }
  },
  "message": "任务创建成功"
}
```

## 测试步骤

### 测试 1: 首次自动扩展

1. 上传1张图片
2. 点击"自动扩展"
3. 等待生成完成
4. 查看 `datasets/tasks/` 目录

**预期结果**:
- ✅ 生成新的任务JSON文件
- ✅ JSON中记录了所有5张图片
- ✅ 下拉框自动选中该任务
- ✅ 图片列表显示5张图片

### 测试 2: 继续扩展

1. 在已有项目基础上再次点击"自动扩展"
2. 等待生成完成
3. 查看任务JSON文件

**预期结果**:
- ✅ JSON中图片数量增加
- ✅ 包含原来的图片和新生成的图片
- ✅ 没有重复记录
- ✅ 下拉框仍然选中该任务

### 测试 3: 从历史任务加载

1. 自动扩展完成后
2. 刷新页面或切换到其他页面
3. 回到训练配置页
4. 从历史任务下拉框选择该项目

**预期结果**:
- ✅ 显示所有扩展后的图片
- ✅ 图片数量正确
- ✅ 打标状态正确

## 相关文档

- `TASK_MANAGEMENT_SYSTEM.md` - 任务管理系统文档
- `TASK_SELECTOR_FEATURE.md` - 任务选择器功能文档
- `TASK_JSON_UPDATE_FIX.md` - 任务JSON更新修复文档

---

**总结**: 修复了自动扩展后任务同步问题，确保图片信息完整记录到任务JSON，支持从历史任务正确加载扩展后的数据集！✨
