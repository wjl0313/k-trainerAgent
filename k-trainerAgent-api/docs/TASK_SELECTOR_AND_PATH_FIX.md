# 任务选择器和路径修复文档

## 修复的问题

### 问题 1: 拖入图片后任务选择器未自动切换

**症状**:
- 拖入图片创建项目后，历史任务下拉框没有自动选中新创建的任务
- 但自动扩展完成后，下拉框会自动选中任务
- 用户体验不一致

**根本原因**:
- `uploadFiles()` 方法在创建任务后，没有刷新任务列表
- 没有将 `selectedTaskId` 设置为新创建的任务ID

### 问题 2: 图片路径缺少 10_Role_001 文件夹

**症状**:
- 自动扩展后写入JSON的图片路径错误
- 实际路径：`D:\k-trainer\datasets\projects\proj_e117e853\img_001_9cd58fce.jpg`
- 正确路径：`D:\k-trainer\datasets\projects\proj_e117e853\10_Role_001\img_001_9cd58fce.jpg`
- 缺少了中间的 `10_Role_001` 文件夹

**根本原因**:
1. k-trainerAgent 的 auto-expand API 返回的 `project_path` 是项目根目录，不包含 `10_Role_001`
2. 前端在构建图片路径时直接使用了这个路径，没有检查是否包含 `10_Role_001`

## 修复方案

### 修复 1: 拖入图片后自动选中任务

**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

**修改位置**: `uploadFiles()` 方法

**修复前**:
```javascript
console.log('图片已保存到 k-trainer/datasets，不同步到 k-trainerAgent');

// ❌ 没有刷新任务列表和选中任务
await this.checkLabelStatus();
```

**修复后**:
```javascript
console.log('图片已保存到 k-trainer/datasets，不同步到 k-trainerAgent');

// ✅ 刷新任务列表并自动选中当前任务
if (this.taskId) {
  await this.loadHistoricalTasks();
  this.selectedTaskId = this.taskId;
  console.log(`[INFO] ✅ 已选中任务: ${this.taskId}`);
}

await this.checkLabelStatus();
```

### 修复 2: 图片路径包含完整层级

**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

#### 修改 syncTaskImages() 方法

**修复前**:
```javascript
for (const img of this.uploadedImages) {
  const filename = img.preview.split('/').pop();
  const projectPath = this.projectPath || `datasets/projects/${this.projectId}/10_Role_001`;
  
  imagesList.push({
    filename: filename,
    path: `${projectPath}\\${filename}`,  // ❌ projectPath 可能不包含 10_Role_001
    ...
  });
}
```

**修复后**:
```javascript
for (const img of this.uploadedImages) {
  const filename = img.preview.split('/').pop();
  
  // ✅ 构建完整的图片路径，确保包含 10_Role_001 文件夹
  let imagePath;
  if (this.projectPath) {
    // 如果 projectPath 已经包含 10_Role_001，直接使用
    if (this.projectPath.includes('10_Role_001')) {
      imagePath = `${this.projectPath}\\${filename}`;
    } else {
      // 否则添加 10_Role_001
      imagePath = `${this.projectPath}\\10_Role_001\\${filename}`;
    }
  } else {
    // 使用默认路径（绝对路径）
    imagePath = `D:\\k-trainer\\datasets\\projects\\${this.projectId}\\10_Role_001\\${filename}`;
  }
  
  imagesList.push({
    filename: filename,
    path: imagePath,  // ✅ 路径包含完整层级
    ...
  });
}
```

#### 修改 ensureTaskAndSync() 方法

**同样的修复逻辑应用到创建任务时的图片路径构建**:

```javascript
// 准备图片列表
const imagesList = [];
for (const img of this.uploadedImages) {
  const filename = img.preview.split('/').pop();
  
  // ✅ 构建完整的图片路径，确保包含 10_Role_001 文件夹
  let imagePath;
  if (this.projectPath) {
    if (this.projectPath.includes('10_Role_001')) {
      imagePath = `${this.projectPath}\\${filename}`;
    } else {
      imagePath = `${this.projectPath}\\10_Role_001\\${filename}`;
    }
  } else {
    imagePath = `D:\\k-trainer\\datasets\\projects\\${this.projectId}\\10_Role_001\\${filename}`;
  }
  
  imagesList.push({
    filename: filename,
    path: imagePath,
    ...
  });
}
```

## 工作流程

### 场景 1: 拖入图片创建项目

**修复前** ❌:
```
拖入图片
  ↓
创建项目 proj_xxx
创建任务 task_yyy
  ↓
图片显示在列表
  ↓
❌ 历史任务下拉框显示 "-- 选择任务 --"
❌ 没有自动选中 task_yyy
```

**修复后** ✅:
```
拖入图片
  ↓
创建项目 proj_xxx
创建任务 task_yyy
  ↓
图片显示在列表
  ↓
✅ 刷新任务列表
✅ 下拉框自动选中 task_yyy
✅ 显示 "proj_xxx (5张图片)"
```

### 场景 2: 自动扩展后的图片路径

**修复前** ❌:
```
自动扩展生成图片
  ↓
projectPath = "D:\\k-trainer\\datasets\\projects\\proj_xxx"
(k-trainerAgent 返回的项目根目录)
  ↓
构建图片路径:
path = `${projectPath}\\${filename}`
     = "D:\\k-trainer\\datasets\\projects\\proj_xxx\\img_001.jpg"
  ↓
❌ 路径错误，缺少 10_Role_001 文件夹
```

**修复后** ✅:
```
自动扩展生成图片
  ↓
projectPath = "D:\\k-trainer\\datasets\\projects\\proj_xxx"
  ↓
检查路径是否包含 10_Role_001
  ↓
if (!projectPath.includes('10_Role_001')) {
  ✅ 添加 10_Role_001
  imagePath = `${projectPath}\\10_Role_001\\${filename}`
           = "D:\\k-trainer\\datasets\\projects\\proj_xxx\\10_Role_001\\img_001.jpg"
}
  ↓
✅ 路径正确，包含完整层级
```

## 调试日志

### 拖入图片后的日志

**修复前**:
```
[INFO] 项目ID: proj_abc12345, 任务ID: task_xyz78910
✅ 成功处理 5 张图片！
图片已保存到 k-trainer/datasets，不同步到 k-trainerAgent
(没有选中任务的日志)
```

**修复后**:
```
[INFO] 项目ID: proj_abc12345, 任务ID: task_xyz78910
✅ 成功处理 5 张图片！
图片已保存到 k-trainer/datasets，不同步到 k-trainerAgent
[INFO] 加载了 6 个历史任务
[INFO] ✅ 已选中任务: task_xyz78910
```

### 自动扩展后的路径

**修复前的JSON**:
```json
{
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_e117e853\\10_Role_001",
  "images": [
    {
      "filename": "img_001_9cd58fce.jpg",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_e117e853\\img_001_9cd58fce.jpg",
      ❌ 缺少 10_Role_001
    }
  ]
}
```

**修复后的JSON**:
```json
{
  "project_path": "D:\\k-trainer\\datasets\\projects\\proj_e117e853\\10_Role_001",
  "images": [
    {
      "filename": "img_001_9cd58fce.jpg",
      "path": "D:\\k-trainer\\datasets\\projects\\proj_e117e853\\10_Role_001\\img_001_9cd58fce.jpg",
      ✅ 包含完整路径
    }
  ]
}
```

## 关键改进

### 1. 用户体验一致性
- ✅ 拖入图片和自动扩展后都自动选中任务
- ✅ 下拉框始终显示当前正在操作的任务
- ✅ 用户无需手动选择任务

### 2. 路径健壮性
- ✅ 智能检测路径是否包含 `10_Role_001`
- ✅ 自动补充缺失的文件夹层级
- ✅ 支持不同来源的 `projectPath`（带或不带 10_Role_001）

### 3. 数据完整性
- ✅ 图片路径正确，指向实际文件位置
- ✅ 任务JSON记录准确
- ✅ 支持从历史任务正确加载图片

## 测试步骤

### 测试 1: 拖入图片自动选中任务

1. 打开训练配置页面
2. 拖入5张图片到上传区域
3. 等待上传完成
4. 查看历史任务下拉框

**预期结果**:
- ✅ 下拉框自动选中新创建的任务
- ✅ 显示项目ID和图片数量
- ✅ 无需手动选择

### 测试 2: 自动扩展图片路径正确

1. 上传1张图片
2. 点击"自动扩展"
3. 等待生成完成
4. 查看 `datasets/tasks/task_xxx.json`

**预期结果**:
- ✅ 所有图片路径包含 `10_Role_001` 文件夹
- ✅ 路径格式：`D:\k-trainer\datasets\projects\proj_xxx\10_Role_001\img_xxx.jpg`
- ✅ 从历史任务加载时图片正常显示

### 测试 3: 继续添加图片

1. 在已有项目基础上继续拖入图片
2. 查看下拉框状态
3. 查看任务JSON

**预期结果**:
- ✅ 下拉框保持选中当前任务
- ✅ JSON中新增图片路径正确
- ✅ 所有路径包含完整层级

## 兼容性

### 向后兼容
- ✅ 兼容已有的任务JSON（路径已包含 10_Role_001）
- ✅ 兼容新的任务JSON（路径可能不包含 10_Role_001）
- ✅ 智能检测和补充缺失的路径部分

### 不同来源的 projectPath
- ✅ k-trainer 上传返回：包含 `10_Role_001`
- ✅ k-trainerAgent 扩展返回：不包含 `10_Role_001`
- ✅ 两种情况都正确处理

## 相关文档

- `AUTO_EXPAND_TASK_SYNC_FIX.md` - 自动扩展任务同步修复
- `TASK_JSON_UPDATE_FIX.md` - 任务JSON更新修复
- `TASK_SELECTOR_FEATURE.md` - 任务选择器功能文档

---

**总结**: 修复了拖入图片后任务选择器未自动切换的问题，以及自动扩展后图片路径缺少文件夹层级的问题。确保用户体验一致性和数据完整性！✨
