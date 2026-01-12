# 任务选择器功能文档

## 功能概述

在 `TrainConfig.vue` 中添加了历史任务选择器，用户可以：
1. 从下拉列表选择历史任务，加载对应的图片
2. 拖入项目图片时，自动匹配并加载对应任务的所有图片
3. 刷新任务列表

## 新增功能

### 1. 历史任务选择下拉框

**位置**: 标题"上传角色图片"的右侧

**UI 元素**:
- 下拉选择框：显示所有历史任务（格式：`项目ID (图片数量张图片)`）
- 刷新按钮：🔄 按钮用于刷新任务列表

**使用流程**:
```
用户打开页面
  ↓
自动加载历史任务列表
  ↓
下拉框显示所有任务
  ↓
用户选择一个任务
  ↓
自动加载该任务的所有图片
  ↓
下拉框自动选中对应任务ID
```

### 2. 智能图片匹配

**工作原理**:
```
用户拖入图片
  ↓
提取第一张图片的文件名
  ↓
遍历所有历史任务的图片列表
  ↓
┌──────────────────┬──────────────────┐
│ 找到匹配         │ 未找到匹配       │
│ ↓                │ ↓                │
│ 加载该任务       │ 按原逻辑上传     │
│ 显示所有图片     │ 创建新项目       │
│ 下拉框自动选中   │                  │
└──────────────────┴──────────────────┘
```

## 实现细节

### 1. 新增数据字段

```javascript
data() {
  return {
    historicalTasks: [],    // 历史任务列表
    selectedTaskId: '',     // 选中的任务ID
    // ... 其他字段
  }
}
```

### 2. 核心方法

#### loadHistoricalTasks()
```javascript
async loadHistoricalTasks() {
  // 从 API 获取所有任务
  const response = await fetch('http://localhost:8198/api/tasks');
  const result = await response.json();
  
  if (result.success) {
    this.historicalTasks = result.tasks || [];
    console.log(`[INFO] 加载了 ${this.historicalTasks.length} 个历史任务`);
  }
}
```

**调用时机**: `mounted()` 钩子

#### loadTaskById()
```javascript
async loadTaskById() {
  // 根据选中的任务ID加载任务
  const response = await fetch(`http://localhost:8198/api/tasks/${this.selectedTaskId}`);
  const result = await response.json();
  
  if (result.success && result.task) {
    const task = result.task;
    
    // 更新项目信息
    this.projectId = task.project_id;
    this.taskId = task.task_id;
    this.projectPath = task.project_path;
    
    // 清空并重新加载图片列表
    this.uploadedImages = [];
    task.images.forEach((img, index) => {
      const previewUrl = `http://localhost:8198/datasets/projects/${task.project_id}/10_Role_001/${img.filename}`;
      this.uploadedImages.push({
        file: null,
        preview: previewUrl,
        uploaded: true,
        index: index + 1,
        labeled: img.labeled || false,
        localPath: img.path
      });
    });
    
    // 检查打标状态
    await this.checkLabelStatus();
  }
}
```

**调用时机**: 下拉框 `@change` 事件

#### findTaskByImageName(filename)
```javascript
async findTaskByImageName(filename) {
  // 确保任务列表已加载
  if (this.historicalTasks.length === 0) {
    await this.loadHistoricalTasks();
  }
  
  // 遍历所有任务
  for (const task of this.historicalTasks) {
    if (task.images && task.images.length > 0) {
      // 检查是否有匹配的图片
      const foundImage = task.images.find(img => img.filename === filename);
      if (foundImage) {
        console.log(`[INFO] 在任务 ${task.task_id} 中找到图片: ${filename}`);
        return task;
      }
    }
  }
  
  console.log(`[INFO] 未在任何任务中找到图片: ${filename}`);
  return null;
}
```

**调用时机**: `handleDrop()` 拖入图片时

#### refreshTasks()
```javascript
async refreshTasks() {
  console.log('[INFO] 刷新任务列表...');
  await this.loadHistoricalTasks();
}
```

**调用时机**: 点击刷新按钮

### 3. 修改的方法

#### handleDrop()
```javascript
async handleDrop(event) {
  this.isDragging = false;
  const files = Array.from(event.dataTransfer.files);
  const imageFiles = files.filter(file => file.type.startsWith('image/'));
  
  // 尝试从任务列表中匹配第一张图片
  if (imageFiles.length > 0) {
    const firstFilename = imageFiles[0].name;
    console.log(`[INFO] 检查图片是否在历史任务中: ${firstFilename}`);
    
    const matchedTask = await this.findTaskByImageName(firstFilename);
    
    if (matchedTask) {
      // 找到匹配的任务，加载该任务的所有图片
      console.log(`[INFO] 找到匹配任务: ${matchedTask.task_id}，加载该任务的所有图片`);
      this.selectedTaskId = matchedTask.task_id;
      await this.loadTaskById();
      return;
    }
  }
  
  // 没有找到匹配的任务，按原逻辑上传
  console.log('[INFO] 未找到匹配任务，创建新项目');
  await this.uploadFiles(imageFiles);
}
```

**关键变化**:
- 在上传前先尝试匹配任务
- 匹配成功则加载任务，不再上传
- 匹配失败则按原逻辑创建新项目

### 4. UI 结构

```vue
<div class="section-header">
  <h4 class="section-title">
    <!-- 图标 -->
    上传角色图片
  </h4>
  
  <!-- 历史任务选择下拉框 -->
  <div class="task-selector">
    <label for="taskSelect">历史任务：</label>
    <select 
      id="taskSelect" 
      v-model="selectedTaskId" 
      @change="loadTaskById"
      class="task-select"
    >
      <option value="">-- 选择任务 --</option>
      <option 
        v-for="task in historicalTasks" 
        :key="task.task_id" 
        :value="task.task_id"
      >
        {{ task.project_id }} ({{ task.total_images }}张图片)
      </option>
    </select>
    <button @click="refreshTasks" class="refresh-btn" title="刷新任务列表">
      🔄
    </button>
  </div>
</div>
```

### 5. CSS 样式

```css
/* 区域头部（包含标题和任务选择器） */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  gap: 16px;
}

/* 任务选择器 */
.task-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.task-select {
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid #333;
  background: #2a2a2a;
  color: #fff;
  font-size: 13px;
  cursor: pointer;
  min-width: 200px;
}

.refresh-btn {
  padding: 6px 10px;
  border-radius: 6px;
  border: 1px solid #333;
  background: #2a2a2a;
  color: #fff;
  font-size: 16px;
  cursor: pointer;
  transition: all 0.2s;
}
```

## 使用场景

### 场景 1: 选择历史任务

```
用户操作:
1. 打开训练配置页面
2. 在"历史任务"下拉框中选择一个任务
3. 页面自动加载该任务的所有图片

结果:
- 图片列表显示该任务的所有图片
- 下拉框显示选中的任务
- projectId、taskId、projectPath 都已正确设置
- 可以继续进行打标或训练
```

### 场景 2: 拖入项目图片自动匹配

```
用户操作:
1. 从文件管理器打开 datasets/projects/proj_xxx/10_Role_001/
2. 拖动其中一张图片到上传区域

系统行为:
1. 提取图片文件名（如 img_001_abc.jpg）
2. 遍历所有历史任务
3. 在任务 task_yyy 中找到匹配的图片
4. 自动加载该任务的所有图片
5. 下拉框自动选中 task_yyy

结果:
- 显示该项目的所有图片
- 下拉框正确指向该任务
- 不会创建新项目
- 不会重复上传图片
```

### 场景 3: 拖入新图片创建新项目

```
用户操作:
1. 从桌面拖动一张新图片到上传区域

系统行为:
1. 提取图片文件名
2. 遍历所有历史任务
3. 没有找到匹配
4. 按原逻辑创建新项目

结果:
- 创建新的 project_id
- 创建新的 task_id
- 上传图片到新项目
- 下拉框不选中任何任务（等待任务列表刷新）
```

## 调试日志

### 加载历史任务

```
[INFO] 加载了 5 个历史任务
```

### 选择任务

```
[INFO] 加载任务: task_abc123def456
[INFO] 已加载 10 张图片
[DEBUG] 检查项目 proj_xxx 的打标状态...
[DEBUG] 已更新打标状态: 10/10 张已打标
[INFO] 所有图片都已打标，自动进入训练步骤
```

### 拖入图片匹配成功

```
[INFO] 检查图片是否在历史任务中: img_001_abc.jpg
[INFO] 在任务 task_abc123def456 中找到图片: img_001_abc.jpg
[INFO] 找到匹配任务: task_abc123def456，加载该任务的所有图片
[INFO] 加载任务: task_abc123def456
[INFO] 已加载 10 张图片
```

### 拖入图片匹配失败

```
[INFO] 检查图片是否在历史任务中: new_photo.jpg
[INFO] 未在任何任务中找到图片: new_photo.jpg
[INFO] 未找到匹配任务，创建新项目
[INFO] Created new project: proj_9c4d3bc2
[INFO] Created task: task_05ad5889841c
```

## API 依赖

### GET /api/tasks
```javascript
// 响应格式
{
  "success": true,
  "tasks": [
    {
      "task_id": "task_abc123def456",
      "project_id": "proj_12345678",
      "total_images": 10,
      "images": [
        {
          "filename": "img_001_abc.jpg",
          "path": "...",
          "labeled": true
        }
      ]
    }
  ],
  "total": 5
}
```

### GET /api/tasks/{task_id}
```javascript
// 响应格式
{
  "success": true,
  "task": {
    "task_id": "task_abc123def456",
    "project_id": "proj_12345678",
    "project_path": "D:\\k-trainer\\datasets\\projects\\proj_12345678\\10_Role_001",
    "images": [
      {
        "filename": "img_001_abc.jpg",
        "path": "...",
        "labeled": true
      }
    ],
    "total_images": 10,
    "labeled_count": 8
  }
}
```

## 优势

### 1. 便捷的任务管理
- ✅ 一键切换不同的训练任务
- ✅ 清晰显示每个任务的图片数量
- ✅ 随时刷新任务列表

### 2. 智能的图片匹配
- ✅ 拖入项目图片自动识别任务
- ✅ 避免重复上传已有图片
- ✅ 自动加载完整的图片集

### 3. 改进的用户体验
- ✅ 不需要手动查找项目文件夹
- ✅ 下拉框自动同步选中状态
- ✅ 图片加载后自动检测打标状态

## 注意事项

1. **任务列表缓存**
   - 任务列表在页面加载时获取
   - 新创建任务后需要点击刷新按钮

2. **图片匹配逻辑**
   - 只匹配第一张图片的文件名
   - 匹配成功后加载整个任务
   - 不会部分加载

3. **性能考虑**
   - 遍历所有任务的图片列表
   - 任务数量较多时可能稍慢
   - 建议定期清理旧任务

## 未来改进

1. **搜索功能**
   - 添加任务搜索框
   - 支持按项目ID搜索
   - 支持按图片数量筛选

2. **任务排序**
   - 按创建时间排序
   - 按最后更新时间排序
   - 按图片数量排序

3. **任务详情**
   - 显示任务状态
   - 显示打标进度
   - 显示创建时间

4. **批量操作**
   - 批量删除任务
   - 批量导出任务
   - 任务复制/克隆

---

**总结**: 任务选择器提供了便捷的历史任务管理和智能图片匹配功能，大幅提升了用户体验！✨
