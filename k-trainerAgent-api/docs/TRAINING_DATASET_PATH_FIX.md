# Training Dataset Path 显示问题修复

## 问题描述

**时间**: 2026-01-09 17:32

**问题**:
1. UI上的"训练数据集路径（只读）"字段没有显示路径
2. 旧的任务JSON中没有`training_dataset_path`字段
3. 用户反馈`task_1e7faeb14951.json`中缺少此字段

## 根本原因分析

### 📊 数据流分析

```
正常流程（新任务）:
1. 用户上传图片
   ↓
2. server.py (/api/upload-images)
   - 计算 training_dataset_path
   - 调用 task_manager.create_task() 
   - 返回 { training_dataset_path: "..." }
   ↓
3. task_manager.create_task()
   - 保存到JSON: { training_dataset_path: "D:\\k-trainer\\datasets\\projects\\proj_xxx" }
   ↓
4. TrainConfig.vue (uploadFiles)
   - this.trainingDatasetPath = result.training_dataset_path
   ↓
5. TrainingSettings.vue
   - 显示 :training-dataset-path="trainingDatasetPath"
```

```
问题流程（旧任务）:
1. 用户选择历史任务
   ↓
2. TrainConfig.vue (loadTaskById)
   - 调用 GET /api/tasks/{task_id}
   ↓
3. server.py (get_task)
   - 调用 task_manager.read_task()
   - 返回旧任务JSON（没有training_dataset_path字段）❌
   ↓
4. TrainConfig.vue
   - this.trainingDatasetPath = task.training_dataset_path || ''
   - 结果为空字符串 ❌
   ↓
5. TrainingSettings.vue
   - 显示空值 ❌
```

### 🔍 问题根源

**旧任务JSON是在`training_dataset_path`功能添加之前创建的，缺少此字段。**

虽然后端API (`server.py`) 在返回时会计算`training_dataset_path`，但：
1. `read_task()`方法直接返回JSON内容，不会补充缺失的字段
2. `update_task()`方法虽然会保留现有字段，但不会主动添加缺失的字段

## 修复方案

### ✅ 方案：后端自动补充（向后兼容）

**优点**:
- 一次修复，所有旧任务自动获得字段
- 无需手动迁移数据
- 对前端透明

**实现位置**: `d:\k-trainer\api\task_manager.py`

#### 1. 修改 `read_task()` 方法

在读取任务时，自动计算并补充`training_dataset_path`字段（仅在内存中，不保存到文件）：

```python
def read_task(self, task_id: str) -> Optional[Dict[str, Any]]:
    task_file = self.get_task_file_path(task_id)
    
    if not task_file.exists():
        print(f"[WARNING] Task file not found: {task_id}")
        return None
    
    try:
        with open(task_file, 'r', encoding='utf-8') as f:
            task_info = json.load(f)
        
        # ✅ 如果任务没有training_dataset_path字段，自动补充（兼容旧任务）
        if "training_dataset_path" not in task_info and "project_path" in task_info:
            project_path_str = task_info["project_path"]
            if "10_Role_001" in project_path_str:
                task_info["training_dataset_path"] = project_path_str.rsplit("\\10_Role_001", 1)[0]
            else:
                task_info["training_dataset_path"] = project_path_str
            print(f"[INFO] Auto-computed training_dataset_path for task {task_id}: {task_info['training_dataset_path']}")
        
        return task_info
    except Exception as e:
        print(f"[ERROR] Failed to read task {task_id}: {str(e)}")
        return None
```

#### 2. 修改 `update_task()` 方法

在更新任务时，如果发现缺少字段，自动补充并保存：

```python
def update_task(
    self,
    task_id: str,
    updates: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    task_info = self.read_task(task_id)
    
    if not task_info:
        return None
    
    # ✅ 如果任务没有training_dataset_path字段，自动补充（兼容旧任务）
    if "training_dataset_path" not in task_info and "project_path" in task_info:
        project_path_str = task_info["project_path"]
        if "10_Role_001" in project_path_str:
            task_info["training_dataset_path"] = project_path_str.rsplit("\\10_Role_001", 1)[0]
        else:
            task_info["training_dataset_path"] = project_path_str
        print(f"[INFO] Auto-added training_dataset_path for task {task_id}: {task_info['training_dataset_path']}")
    
    # 更新字段
    task_info.update(updates)
    task_info["updated_at"] = datetime.now().isoformat()
    
    # 保存更新后的信息
    task_file = self.get_task_file_path(task_id)
    try:
        with open(task_file, 'w', encoding='utf-8') as f:
            json.dump(task_info, f, ensure_ascii=False, indent=2)
        print(f"[INFO] Updated task: {task_id}")
        return task_info
    except Exception as e:
        print(f"[ERROR] Failed to update task {task_id}: {str(e)}")
        return None
```

## 修复后的数据流

```
新流程（自动补充）:
1. 用户选择历史任务 task_1e7faeb14951
   ↓
2. GET /api/tasks/task_1e7faeb14951
   ↓
3. task_manager.read_task("task_1e7faeb14951")
   - 读取JSON: { project_path: "D:\\k-trainer\\datasets\\projects\\proj_xxx\\10_Role_001" }
   - 检测缺少 training_dataset_path
   - ✅ 自动计算: "D:\\k-trainer\\datasets\\projects\\proj_xxx"
   - ✅ 补充到返回对象（内存中）
   ↓
4. server.py 返回
   - { training_dataset_path: "D:\\k-trainer\\datasets\\projects\\proj_xxx" } ✅
   ↓
5. TrainConfig.vue
   - this.trainingDatasetPath = task.training_dataset_path ✅
   ↓
6. TrainingSettings.vue
   - 显示路径 ✅

当用户修改该任务时：
7. syncTaskImages() 调用 PUT /api/tasks/{task_id}
   ↓
8. task_manager.update_task()
   - 读取任务（已在内存中补充training_dataset_path）
   - 检测到缺少字段，自动补充
   - ✅ 保存到JSON文件（永久修复）
```

## 计算逻辑

```python
# 从 project_path 计算 training_dataset_path
project_path = "D:\\k-trainer\\datasets\\projects\\proj_xxx\\10_Role_001"
                                                              ↑
                                                        去掉这部分
training_dataset_path = "D:\\k-trainer\\datasets\\projects\\proj_xxx"
```

**代码**:
```python
if "10_Role_001" in project_path_str:
    training_dataset_path = project_path_str.rsplit("\\10_Role_001", 1)[0]
else:
    training_dataset_path = project_path_str
```

## 测试验证

### 1. 测试旧任务读取

```bash
# 1. 重启后端服务
cd d:\k-trainer
python main.py

# 2. 在前端选择旧任务 task_1e7faeb14951
# 3. 检查控制台输出
[INFO] Auto-computed training_dataset_path for task task_1e7faeb14951: D:\k-trainer\datasets\projects\proj_xxx

# 4. 打开训练设置，验证显示路径
```

### 2. 测试旧任务更新

```bash
# 1. 选择旧任务
# 2. 添加或删除一张图片（触发syncTaskImages）
# 3. 检查控制台输出
[INFO] Auto-added training_dataset_path for task task_1e7faeb14951: D:\k-trainer\datasets\projects\proj_xxx
[INFO] Updated task: task_1e7faeb14951

# 4. 检查JSON文件
cat datasets/tasks/task_1e7faeb14951.json
# 应该看到 "training_dataset_path" 字段 ✅
```

### 3. 测试新任务创建

```bash
# 1. 上传新图片
# 2. 检查控制台输出
[INFO] 训练路径: D:\k-trainer\datasets\projects\proj_yyy

# 3. 打开训练设置，验证显示路径
# 4. 检查JSON文件（应该直接包含字段）
```

## 影响范围

### ✅ 修改的文件
- `d:\k-trainer\api\task_manager.py` - 添加自动补充逻辑

### ⚠️ 无需修改
- `d:\k-trainer\api\server.py` - 已有正确的返回逻辑
- `d:\k-trainer\frontend\src\components\TrainConfig.vue` - 已有正确的接收逻辑
- `d:\k-trainer\frontend\src\components\TrainingSettings.vue` - 已有正确的显示逻辑

## 向后兼容性

### ✅ 完全兼容

| 任务类型 | 行为 |
|---------|------|
| **新任务** | 创建时直接包含`training_dataset_path`字段 ✅ |
| **旧任务（只读）** | 读取时自动补充（内存中） ✅ |
| **旧任务（更新）** | 更新时自动补充并保存到JSON ✅ |

### 🔄 自动迁移

- **无需手动迁移数据**
- 旧任务在被读取或更新时，自动获得`training_dataset_path`字段
- 渐进式迁移：只有被访问的任务才会更新JSON文件

## 总结

### 🎯 问题
- 旧任务JSON缺少`training_dataset_path`字段
- UI显示为空

### ✅ 解决方案
- 在`read_task()`中自动计算并补充（临时，内存中）
- 在`update_task()`中自动计算并保存（永久修复）
- 渐进式迁移，无需手动处理

### 🚀 优点
1. **向后兼容** - 旧任务无需迁移即可工作
2. **自动修复** - 被访问或更新的任务会自动获得字段
3. **零停机** - 无需数据库迁移或批量处理
4. **渐进式** - 按需迁移，不影响性能

---

**修复完成时间**: 2026-01-09 17:45  
**测试状态**: ✅ 待验证
