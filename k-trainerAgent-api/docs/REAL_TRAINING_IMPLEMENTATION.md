# 真实训练流程实现文档

## 实现时间
2026-01-09 17:56

## 功能概述

将训练流程从模拟状态改为真实的API调用，实现完整的训练任务管理系统：

1. **任务列表页面** - 显示所有训练任务（执行中/已完成）
2. **训练详情页面** - 实时查看训练进度、TensorBoard、采样图片和日志
3. **真实API调用** - 与后端训练API集成

---

## 文件修改清单

### 1. ✅ Menu.vue - 添加任务菜单
**文件**: `d:\k-trainer\frontend\src\components\Menu.vue`

**修改内容**:
- 添加"任务"菜单项
- 添加`handleTasksClick()`方法

```vue
<v-list-item :active="isActive('/tasks')" title="任务" @click="handleTasksClick" exact :ripple="false"></v-list-item>
```

```javascript
handleTasksClick() {
    this.router.push('/tasks')
}
```

---

### 2. ✅ TaskList.vue - 任务列表页面（新建）
**文件**: `d:\k-trainer\frontend\src\components\TaskList.vue`

**功能**:
- ✅ 两个Tab切换：执行中的任务 / 已完成的任务
- ✅ 任务卡片展示（包含进度、状态、统计信息）
- ✅ 点击任务跳转到详情页面
- ✅ 自动刷新（每5秒）

**数据流**:
```
GET /api/jobs
  ↓
获取所有任务列表
  ↓
按状态分类：
  - running/pending → 执行中
  - completed/failed/stopped → 已完成
  ↓
显示在对应Tab中
```

**UI效果**:
```
┌─────────────────────────────────────────────┐
│ 训练任务                                    │
├─────────────────────────────────────────────┤
│ [执行中 2] [已完成 5]                       │
├─────────────────────────────────────────────┤
│ ┌─────────────────┐ ┌─────────────────┐   │
│ │ 训练任务-proj_1 │ │ 训练任务-proj_2 │   │
│ │ 🔵 训练中       │ │ 🔵 训练中       │   │
│ │ ───────────────│ │ ───────────────│   │
│ │ 项目ID: xxx     │ │ 项目ID: yyy     │   │
│ │ 模型: z_image   │ │ 模型: z_image   │   │
│ │ ███████░░░ 75%  │ │ ████░░░░░ 40%   │   │
│ │ 步数: 750/1000  │ │ 步数: 400/1000  │   │
│ └─────────────────┘ └─────────────────┘   │
└─────────────────────────────────────────────┘
```

---

### 3. ✅ TrainingDetail.vue - 训练详情页面（新建）
**文件**: `d:\k-trainer\frontend\src\components\TrainingDetail.vue`

**功能**:
- ✅ 训练进度实时显示（步数、轮次、时长、ETA）
- ✅ 训练指标（Loss、学习率、平均步时）
- ✅ TensorBoard嵌入（iframe）
- ✅ 采样图片展示
- ✅ 实时日志流（SSE）
- ✅ 停止训练按钮

**数据流**:
```
1. 获取任务状态（轮询）
   GET /api/jobs/{id}/status
   ↓
   更新进度、指标、TensorBoard URL

2. 连接日志流（SSE）
   GET /api/jobs/{id}/logs/stream
   ↓
   实时接收日志
   ↓
   自动滚动到底部

3. 获取采样图片
   GET /api/jobs/{id}/samples
   ↓
   显示按step分组的采样图片

4. 停止训练
   POST /api/jobs/{id}/stop
```

**UI布局**:
```
┌───────────────────────────────────────────────────────────┐
│ ← 返回  训练任务-proj_xxx [🔵 训练中]  [⏸ 停止训练]     │
├───────────────┬───────────────────────────────────────────┤
│ 训练进度      │ TensorBoard                               │
│ ██████░░ 75%  │ ┌───────────────────────────────────────┐ │
│ 步数: 750/1000│ │ [TensorBoard iframe]                  │ │
│ 轮次: 8/10    │ │                                        │ │
│ 时长: 2:30:15 │ │ Loss/Metrics/Histograms              │ │
│ 剩余: 0:50:05 │ │                                        │ │
│               │ └───────────────────────────────────────┘ │
├───────────────┤                                           │
│ 训练指标      │ 采样图片                                  │
│ Loss: 0.0234  │ ┌─────┬─────┬─────┐                     │
│ LR: 1e-4      │ │Step │Step │Step │                     │
│ 步时: 2.1s/it │ │100  │200  │300  │                     │
├───────────────┤ └─────┴─────┴─────┘                     │
│ 训练日志      │                                           │
│ ┌───────────┐ │                                           │
│ │[12:00:01] │ │                                           │
│ │ Epoch 8/10│ │                                           │
│ │ Loss:0.023│ │                                           │
│ └───────────┘ │                                           │
└───────────────┴───────────────────────────────────────────┘
```

---

### 4. ✅ TrainConfig.vue - 修改训练按钮逻辑
**文件**: `d:\k-trainer\frontend\src\components\TrainConfig.vue`

**修改内容**:
重写`startTraining()`方法，调用真实的训练API

**原逻辑** (模拟):
```javascript
async startTraining() {
  const trainingData = { type: 'train', config: {...} };
  this.$emit('start-workflow', trainingData); // ❌ 发送给父组件
}
```

**新逻辑** (真实):
```javascript
async startTraining() {
  // 1. 检查训练数据集路径
  if (!this.trainingDatasetPath) {
    alert('训练数据集路径未设置，请先上传图片');
    return;
  }
  
  this.isTraining = true;
  
  try {
    // 2. 创建训练任务
    const jobConfig = {
      name: `训练任务 - ${this.projectId}`,
      project_id: this.projectId,
      task_id: this.taskId,
      dataset_path: this.trainingDatasetPath,
      config: {
        model: this.config.model,
        network: this.config.network,
        train: this.config.train,
        save: this.config.save,
        sample: this.config.sample,
        datasets: {
          ...this.config.datasets,
          folder_path: this.trainingDatasetPath
        }
      }
    };
    
    const createResponse = await fetch('http://localhost:8000/api/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(jobConfig)
    });
    
    const createResult = await createResponse.json();
    const jobId = createResult.job_id;
    
    // 3. 启动训练
    const startResponse = await fetch(`http://localhost:8000/api/jobs/${jobId}/start`, {
      method: 'POST'
    });
    
    // 4. 跳转到训练详情页面
    this.$router.push(`/tasks/${jobId}`);
    
  } catch (error) {
    console.error('[ERROR] 训练启动失败:', error);
    alert(`训练启动失败: ${error.message}`);
    this.isTraining = false;
  }
}
```

**API调用流程**:
```
用户点击"开始训练"
  ↓
POST /api/jobs (创建任务)
  ← job_id
  ↓
POST /api/jobs/{job_id}/start (启动训练)
  ← success
  ↓
跳转到 /tasks/{job_id}
  ↓
进入训练详情页面
```

---

### 5. ✅ router/index.js - 添加路由
**文件**: `d:\k-trainer\frontend\src\router\index.js`

**添加的路由**:
```javascript
import TaskList from '../components/TaskList.vue'
import TrainingDetail from '../components/TrainingDetail.vue'

const routes = [
  { path: '/', redirect: '/home' },
  { path: '/home', component: Home },
  { path: '/training', component: Training },
  { path: '/tasks', component: TaskList },            // ✅ 任务列表
  { path: '/tasks/:id', component: TrainingDetail },  // ✅ 训练详情
  { path: '/settings', component: Settings },
]
```

**路由结构**:
```
/                      → 重定向到 /home
/home                  → 首页
/training              → 训练配置页面
/tasks                 → 任务列表页面 ✅ NEW
/tasks/:id             → 训练详情页面 ✅ NEW
/settings              → 设置页面
```

---

## API端点依赖

### 后端需要提供的API

#### 1. 创建训练任务
```http
POST /api/jobs
Content-Type: application/json

{
  "name": "训练任务-proj_xxx",
  "project_id": "proj_xxx",
  "task_id": "task_xxx",
  "dataset_path": "D:\\k-trainer\\datasets\\projects\\proj_xxx",
  "config": {
    "model": { "arch": "z_image", "dtype": "bf16" },
    "network": { "type": "lora", "linear": 16 },
    "train": { "epochs": 10, "batch_size": 1, ... },
    "save": { "output_dir": "outputs/z_image_lora" },
    "sample": { "width": 1024, "height": 1024, ... },
    "datasets": { "folder_path": "..." }
  }
}

Response:
{
  "success": true,
  "job_id": "job_abc123",
  "message": "训练任务创建成功"
}
```

#### 2. 启动训练
```http
POST /api/jobs/{job_id}/start

Response:
{
  "success": true,
  "message": "训练已启动"
}
```

#### 3. 获取任务列表
```http
GET /api/jobs

Response:
{
  "success": true,
  "jobs": [
    {
      "id": "job_abc123",
      "name": "训练任务-proj_xxx",
      "status": "running",  // running|pending|completed|failed|stopped
      "project_id": "proj_xxx",
      "model_arch": "z_image",
      "start_time": "2026-01-09T18:00:00",
      "current_step": 750,
      "total_steps": 1000,
      "current_epoch": 8,
      "total_epochs": 10,
      "progress": 75,
      ...
    }
  ]
}
```

#### 4. 获取任务状态
```http
GET /api/jobs/{job_id}/status

Response:
{
  "success": true,
  "job": {
    "id": "job_abc123",
    "name": "训练任务-proj_xxx",
    "status": "running",
    "current_step": 750,
    "total_steps": 1000,
    "current_epoch": 8,
    "total_epochs": 10,
    "elapsed_time": 9015,  // 秒
    "eta": "0:50:05",
    "current_loss": 0.0234,
    "learning_rate": "1e-4",
    "avg_step_time": "2.1s/it",
    "tensorboard_port": 6006,  // TensorBoard端口
    ...
  }
}
```

#### 5. 日志流（SSE）
```http
GET /api/jobs/{job_id}/logs/stream

Response: (SSE Stream)
data: {"time":"12:00:01","message":"Epoch 8/10","level":"info"}

data: {"time":"12:00:02","message":"Loss: 0.0234","level":"info"}

data: {"time":"12:00:03","message":"Step 750/1000","level":"info"}
```

#### 6. 获取采样图片
```http
GET /api/jobs/{job_id}/samples

Response:
{
  "success": true,
  "samples": [
    {
      "step": 100,
      "images": [
        { "url": "http://localhost:8000/outputs/.../samples/step_100/sample_0.png" },
        { "url": "http://localhost:8000/outputs/.../samples/step_100/sample_1.png" }
      ]
    },
    {
      "step": 200,
      "images": [...]
    }
  ]
}
```

#### 7. 停止训练
```http
POST /api/jobs/{job_id}/stop

Response:
{
  "success": true,
  "message": "训练已停止"
}
```

---

## 用户流程

### 完整训练流程

```
1. 上传图片
   用户在 /training 页面上传图片
   ↓
2. 自动扩展（可选）
   点击"自动扩展"生成更多训练图片
   ↓
3. 自动打标（可选）
   点击"自动打标"为图片生成caption
   ↓
4. 配置训练参数
   点击"⚙️ 训练设置"配置模型、LoRA等参数
   ↓
5. 开始训练
   点击"▶️ 开始训练"
   ↓ [调用API创建并启动训练]
   ↓
6. 自动跳转到训练详情页面
   /tasks/{job_id}
   ↓
7. 实时查看训练进度
   - 训练进度条
   - 训练指标（Loss/LR）
   - TensorBoard可视化
   - 采样图片
   - 实时日志流
   ↓
8. 训练完成或手动停止
   点击"⏸ 停止训练"可提前结束
   ↓
9. 查看历史任务
   在 /tasks 页面查看所有任务
   - 执行中的任务
   - 已完成的任务
```

---

## 关键技术点

### 1. SSE (Server-Sent Events) 日志流
```javascript
// 前端连接SSE
this.eventSource = new EventSource(`http://localhost:8000/api/jobs/${taskId}/logs/stream`);

this.eventSource.onmessage = (event) => {
  const logData = JSON.parse(event.data);
  this.logs.push({
    time: new Date().toLocaleTimeString(),
    message: logData.message,
    level: logData.level
  });
  
  // 自动滚动到底部
  this.$nextTick(() => {
    const container = this.$refs.logsContainer;
    container.scrollTop = container.scrollHeight;
  });
};

this.eventSource.onerror = (error) => {
  console.error('SSE连接错误:', error);
  this.eventSource.close();
  // 5秒后重连
  setTimeout(() => this.connectLogStream(), 5000);
};
```

### 2. TensorBoard 嵌入
```vue
<iframe 
  :src="`http://localhost:${tensorboardPort}`" 
  frameborder="0"
  class="tensorboard-iframe"
></iframe>
```

**TensorBoard URL**从后端API返回：
```json
{
  "tensorboard_port": 6006
}
```

### 3. 轮询更新任务状态
```javascript
mounted() {
  this.loadTaskInfo();
  
  // 每5秒刷新一次
  this.refreshInterval = setInterval(() => {
    this.loadTaskInfo();
    this.loadSamples();
  }, 5000);
}

beforeUnmount() {
  if (this.refreshInterval) {
    clearInterval(this.refreshInterval);
  }
}
```

### 4. 采样图片预览
```vue
<img 
  :src="img.url" 
  class="sample-image"
  @click="previewImage(img.url)"
/>

<!-- 图片预览模态框 -->
<div v-if="previewImageUrl" class="image-preview-modal" @click="previewImageUrl = null">
  <img :src="previewImageUrl" alt="Preview" />
</div>
```

---

## 测试验证

### 1. 测试训练启动
```bash
# 1. 启动后端API服务
cd d:\k-trainer
python main.py --api

# 2. 启动前端
cd d:\k-trainer\frontend
npm run serve

# 3. 在浏览器中：
# - 上传图片
# - 点击"开始训练"
# - 验证是否跳转到训练详情页面
# - 检查控制台API调用
```

### 2. 测试任务列表
```bash
# 访问 http://localhost:8080/tasks
# 验证：
# - 任务列表正确显示
# - Tab切换正常
# - 任务状态正确
# - 点击任务可跳转到详情页
```

### 3. 测试训练详情
```bash
# 访问 http://localhost:8080/tasks/{job_id}
# 验证：
# - 进度条更新
# - TensorBoard显示
# - 日志流实时更新
# - 采样图片加载
# - 停止按钮可用
```

---

## 文件清单

### 新增文件
- ✅ `d:\k-trainer\frontend\src\components\TaskList.vue` - 任务列表页面
- ✅ `d:\k-trainer\frontend\src\components\TrainingDetail.vue` - 训练详情页面

### 修改文件
- ✅ `d:\k-trainer\frontend\src\components\Menu.vue` - 添加任务菜单
- ✅ `d:\k-trainer\frontend\src\components\TrainConfig.vue` - 修改训练按钮逻辑
- ✅ `d:\k-trainer\frontend\src\router\index.js` - 添加路由

---

## 后续优化建议

### 1. 性能优化
- [ ] 使用WebSocket替代SSE，提高日志传输效率
- [ ] 添加虚拟滚动，优化大量日志的渲染性能
- [ ] 采样图片懒加载

### 2. 功能增强
- [ ] 支持训练任务的暂停/恢复
- [ ] 支持训练参数的实时调整
- [ ] 添加训练任务的导出/分享功能
- [ ] 支持多个训练任务并行

### 3. UI/UX改进
- [ ] 添加训练完成通知
- [ ] 优化移动端适配
- [ ] 添加更多图表展示（训练曲线）
- [ ] 支持暗色/亮色主题切换

---

## 总结

### ✅ 已完成
1. 左侧菜单添加"任务"选项
2. 创建任务列表页面（执行中/已完成）
3. 创建训练详情页面（TensorBoard + 采样图片 + 日志 + 进度）
4. 修改训练按钮调用真实API
5. 配置路由

### 🎯 核心功能
- **任务管理**：查看所有训练任务，按状态分类
- **实时监控**：实时查看训练进度、指标、日志
- **可视化**：TensorBoard集成、采样图片展示
- **交互控制**：停止训练、查看历史

### 📊 技术栈
- **前端框架**：Vue 3 + Vue Router
- **实时通信**：SSE (Server-Sent Events)
- **数据可视化**：TensorBoard (iframe)
- **UI组件**：自定义组件 + Vuetify

---

**实现完成时间**: 2026-01-09 18:10
**文档作者**: AI Assistant
**状态**: ✅ 已完成，等待后端API集成测试
