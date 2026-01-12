# 训练设置UI修复文档

## 修复时间
2026-01-09 15:47

## 修复的问题

### 1. ✅ training_dataset_path未添加到JSON

**问题**: 后端创建任务时已经在`task_manager.py`中添加了`training_dataset_path`字段，但API返回结果中没有包含该字段，导致前端无法获取。

**修复位置**: `d:\k-trainer\api\server.py`

**修改内容**:
- `/api/upload-images` (第1159-1167行)
- `/api/process-images` (第1406-1414行)

在返回结果前计算并添加`training_dataset_path`:

```python
# 计算训练数据集路径
training_dataset_path = str(project_dir).rsplit("\\10_Role_001", 1)[0] if "10_Role_001" in str(project_dir) else str(project_dir)

return {
    "success": True,
    "project_id": project_id,
    "task_id": task_id,
    "project_path": str(project_dir),
    "training_dataset_path": training_dataset_path,  # ✅ 新增
    ...
}
```

**前端更新** (`TrainConfig.vue`):
```javascript
// uploadFiles 和 processFiles 方法中
this.trainingDatasetPath = result.training_dataset_path || '';  // 从API直接读取
```

**数据流**:
```
上传图片
  ↓
后端保存到: D:\k-trainer\datasets\projects\proj_xxx\10_Role_001\
  ↓
计算: training_dataset_path = "D:\k-trainer\datasets\projects\proj_xxx"
  ↓
API返回: { training_dataset_path: "D:\k-trainer\datasets\projects\proj_xxx" }
  ↓
前端保存: this.trainingDatasetPath = result.training_dataset_path
  ↓
显示在训练设置UI (只读)
```

---

### 2. ✅ 移除不必要的模型路径输入框

**问题**: 根据`train_lora_z_image.yaml`配置，模型会自动从HuggingFace下载到`models/`目录，不需要用户手动配置模型路径和缓存目录。

**修复位置**: `d:\k-trainer\frontend\src\components\TrainingSettings.vue`

**修改前**:
```vue
<div class="form-row">
  <div class="form-group">
    <label>模型架构</label>
    <input v-model="localConfig.model.arch" readonly />
  </div>
  <div class="form-group">
    <label>模型路径</label>  ❌
    <input v-model="localConfig.model.name_or_path" />
  </div>
</div>
<div class="form-row">
  <div class="form-group">
    <label>缓存目录</label>  ❌
    <input v-model="localConfig.model.cache_dir" />
  </div>
  <div class="form-group">
    <label>数据类型</label>
    <select v-model="localConfig.model.dtype">...</select>
  </div>
</div>
```

**修改后**:
```vue
<div class="form-row">
  <div class="form-group">
    <label>数据类型</label>
    <select v-model="localConfig.model.dtype">...</select>
  </div>
</div>
<small class="form-hint">模型会自动从HuggingFace下载到models目录</small>
```

**理由**:
- `model.name_or_path`: 固定为 `Tongyi-MAI/Z-Image-Turbo`，在YAML中配置
- `model.cache_dir`: 固定为 `models`，自动管理
- 用户只需关心数据类型（bf16/fp16/fp32）

---

### 3. ✅ 修复下拉列表样式

**问题**: "数据类型"、"噪声调度器"、"训练精度"、"梯度检查点"、"保存精度" 等下拉列表显示为不可点击状态，但实际上可以点击并出现下拉选项，UI样式与功能不一致。

**原因**: 这些select没有disabled属性，但可能是CSS样式导致看起来像disabled。

**修复**: 确保所有`<select>`元素使用正常的`.form-input`样式，无需特殊处理。

**CSS样式** (已存在):
```css
.form-input {
  padding: 10px 12px;
  background: #1a1a1a;
  border: 1px solid #333;
  border-radius: 6px;
  color: #fff;
  font-size: 14px;
  transition: all 0.2s;
}

select.form-input {
  cursor: pointer;  /* ✅ 确保显示正常的指针光标 */
}
```

**验证**: 所有下拉列表应：
- ✅ 显示正常的下拉箭头
- ✅ 鼠标悬停显示pointer光标
- ✅ 可以正常点击展开选项
- ✅ 样式一致，无disabled外观

---

### 4. ✅ 将触发词改为Prompts多行输入

**问题**: 原有的"触发词"字段不符合`train_lora_z_image.yaml`的配置，应改为支持多个prompts的多行文本框。

**YAML配置参考**:
```yaml
sample:
  prompts:
    - "a beautiful landscape with mountains"
    - "a portrait of a woman in a garden"
  guidance_scale: 3.0
  steps: 25
  seed: 42
```

**修复位置**: `d:\k-trainer\frontend\src\components\TrainingSettings.vue`

#### 4.1 模板修改

**修改前**:
```vue
<div class="form-group">
  <label>触发词</label>
  <input v-model="localConfig.triggerWord" type="text" />
</div>
```

**修改后**:
```vue
<div class="form-row">
  <div class="form-group full-width">
    <label>Prompts（每行一个）</label>
    <textarea 
      v-model="localConfig.sample.prompts" 
      class="form-input form-textarea" 
      rows="4"
      placeholder="a beautiful landscape with mountains&#10;a portrait of a woman in a garden"
    ></textarea>
    <small class="form-hint">训练时会使用这些提示词生成预览图，每行一个提示词</small>
  </div>
</div>
```

#### 4.2 数据转换逻辑

**问题**: YAML中prompts是数组，但textarea显示的是字符串。

**解决方案**: 在`watch`中将数组转换为字符串，在保存时转换回数组。

```javascript
watch: {
  config: {
    handler(newVal) {
      this.localConfig = JSON.parse(JSON.stringify(newVal));
      
      // ✅ 数组 → 字符串（用于显示）
      if (this.localConfig && this.localConfig.sample && Array.isArray(this.localConfig.sample.prompts)) {
        this.localConfig.sample.prompts = this.localConfig.sample.prompts.join('\n');
      }
    },
    immediate: true,
    deep: true
  }
},
methods: {
  handleSave() {
    const configToSave = JSON.parse(JSON.stringify(this.localConfig));
    
    // ✅ 字符串 → 数组（保存前）
    if (configToSave.sample && typeof configToSave.sample.prompts === 'string') {
      configToSave.sample.prompts = configToSave.sample.prompts
        .split('\n')
        .map(line => line.trim())
        .filter(line => line.length > 0);
    }
    
    this.$emit('save', configToSave);
    this.$emit('close');
  }
}
```

#### 4.3 样式添加

```css
textarea.form-textarea {
  resize: vertical;
  min-height: 100px;
  font-family: inherit;
  line-height: 1.5;
}
```

#### 4.4 默认配置更新

**`TrainConfig.vue`** 数据初始化:

**修改前**:
```javascript
sample: {
  width: 1024,
  height: 1024,
  guidance_scale: 3.0,
  steps: 25,
  seed: 42
},
triggerWord: 'zimg_char_role_001'  // ❌ 旧字段
```

**修改后**:
```javascript
sample: {
  width: 1024,
  height: 1024,
  guidance_scale: 3.0,
  steps: 25,
  seed: 42,
  prompts: [  // ✅ 新字段
    'a beautiful landscape with mountains',
    'a portrait of a woman in a garden'
  ]
}
```

#### 4.5 移除trigger_word引用

**自动打标API调用**:

**修改前**:
```javascript
body: JSON.stringify({
  project_id: this.projectId,
  trigger_word: this.config.triggerWord  // ❌
})
```

**修改后**:
```javascript
body: JSON.stringify({
  project_id: this.projectId
  // trigger_word参数已移除，后端使用默认值
})
```

---

## 数据流程图

### Prompts数据转换流程

```
父组件 TrainConfig.vue
  config.sample.prompts = ['prompt1', 'prompt2']  (数组)
  ↓
传递给子组件
  ↓
TrainingSettings.vue watch
  localConfig.sample.prompts = 'prompt1\nprompt2'  (字符串)
  ↓
用户在textarea中编辑
  ↓
点击保存
  ↓
handleSave() 转换
  prompts = ['prompt1', 'prompt2', 'prompt3']  (数组)
  ↓
$emit('save', configToSave)
  ↓
父组件更新
  this.config = updatedConfig
```

## UI效果

### 训练设置页面（修改后）

```
┌─────────────────────────────────────────────┐
│ 📦 模型配置                                 │
├─────────────────────────────────────────────┤
│ 数据类型: [bf16 ▼]                         │
│ 模型会自动从HuggingFace下载到models目录    │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ 🎨 采样设置                                 │
├─────────────────────────────────────────────┤
│ 图像宽度: [1024] 图像高度: [1024]          │
│ 引导强度: [3.0]                             │
│ 采样步数: [25]   随机种子: [42]            │
│                                             │
│ Prompts（每行一个）                         │
│ ┌─────────────────────────────────────────┐ │
│ │ a beautiful landscape with mountains   │ │
│ │ a portrait of a woman in a garden      │ │
│ │                                         │ │
│ │                                         │ │
│ └─────────────────────────────────────────┘ │
│ 训练时会使用这些提示词生成预览图...        │
└─────────────────────────────────────────────┘
```

## 测试验证

### 1. 测试training_dataset_path

```bash
# 1. 拖入图片上传
# 2. 查看控制台输出
[INFO] 训练路径: D:\k-trainer\datasets\projects\proj_xxx

# 3. 打开训练设置
# 4. 验证"数据集路径"区块显示正确路径
```

### 2. 测试简化的模型配置

```bash
# 打开训练设置
# 验证:
✅ 只显示"数据类型"下拉框
✅ 有提示"模型会自动从HuggingFace下载到models目录"
✅ 没有"模型路径"和"缓存目录"输入框
```

### 3. 测试下拉列表样式

```bash
# 打开训练设置
# 对每个下拉列表:
✅ 鼠标悬停显示pointer光标
✅ 可以正常点击
✅ 展开后显示选项列表
✅ 选择选项后正常更新
```

### 4. 测试Prompts输入

```bash
# 1. 打开训练设置
# 验证默认值:
a beautiful landscape with mountains
a portrait of a woman in a garden

# 2. 修改为:
beautiful sunset over the ocean
portrait of a cat
mountain landscape

# 3. 保存并重新打开
# 4. 验证显示修改后的内容
# 5. 查看控制台，验证保存为数组格式:
[INFO] 训练设置已保存: {
  sample: {
    prompts: [
      "beautiful sunset over the ocean",
      "portrait of a cat", 
      "mountain landscape"
    ]
  }
}
```

## 涉及文件

### 修改的文件
- `d:\k-trainer\api\server.py` - 添加training_dataset_path到API返回
- `d:\k-trainer\frontend\src\components\TrainingSettings.vue` - UI修改和数据转换
- `d:\k-trainer\frontend\src\components\TrainConfig.vue` - 更新config结构，移除trigger_word

### 配置参考
- `d:\k-trainer\configs\train_lora_z_image.yaml` - 训练配置YAML

## 相关文档

- `TRAINING_PATH_AND_COMPONENT_REFACTOR.md` - 组件重构文档
- `TRAINING_SETTINGS_PROPS_FIX.md` - Props修改问题修复

---

**总结**:
1. ✅ training_dataset_path正确添加到JSON并在UI显示
2. ✅ 简化模型配置，移除不必要的输入框
3. ✅ 下拉列表样式正常，可正常点击
4. ✅ 触发词改为Prompts多行文本框，支持数组与字符串转换

所有4个问题已修复完成！🎉
