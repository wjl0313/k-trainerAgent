# 触发词 (Trigger Word) 使用说明

## ✅ 已修复：触发词不再写入标注文件

### 问题说明

之前的实现中，触发词被错误地添加到了每个图片的标注文件（.txt）中：
```
❌ 错误的标注文件内容：
zimg_char_role_001, A character wearing white outfit standing in a room...
```

这是不正确的做法，因为：
1. 触发词会污染训练数据
2. 每个标注都重复相同的触发词没有意义
3. 触发词应该在训练配置中统一设置

### 正确的做法

**标注文件（.txt）**：
```
✅ 正确的标注文件内容：
A character wearing white outfit standing in a room...
```

**训练配置中使用触发词**：
在训练配置文件或训练参数中指定触发词，训练器会自动在所有样本前添加触发词。

## 🔧 已修改的代码

### training.py - auto_label_images 函数

**之前（错误）**:
```python
if caption:
    # 添加触发词前缀
    full_caption = f"{trigger_word}, {caption}"
    
    # 保存 caption 到 .txt 文件
    caption_path = img_path.with_suffix('.txt')
    async with aiofiles.open(caption_path, 'w', encoding='utf-8') as f:
        await f.write(full_caption)  # ❌ 包含触发词
```

**现在（正确）**:
```python
if caption:
    # 保存纯粹的图片描述到 .txt 文件（不包含触发词）
    # 触发词应该在训练配置中设置，不应写入标注文件
    caption_path = img_path.with_suffix('.txt')
    async with aiofiles.open(caption_path, 'w', encoding='utf-8') as f:
        await f.write(caption)  # ✅ 只保存描述
```

## 📋 触发词的正确使用方式

### 1. 在前端配置

触发词仍然在前端配置中保留：
```javascript
// TrainConfig.vue
config: {
  triggerWord: 'zimg_char_role_001'  // 用于训练配置
}
```

### 2. 在训练配置文件中使用

训练配置 YAML 文件应该包含触发词设置：
```yaml
# train_lora_qwen_image.yaml
train:
  trigger_word: "zimg_char_role_001"
  # 或者在数据集配置中
datasets:
  prepend_token: "zimg_char_role_001"
```

### 3. 训练时自动添加

训练器在加载数据时，会自动将触发词添加到每个样本的开头：
```
输入到模型: "zimg_char_role_001, A character wearing white outfit..."
```

这样的好处：
- ✅ 标注文件保持纯净
- ✅ 触发词统一管理
- ✅ 可以轻松修改或移除触发词
- ✅ 标注可以复用于不同的触发词

## 🎯 标注文件示例

### 正确的文件结构

```
projects/
└── proj_8bb0144f/
    └── 10_Role_001/
        ├── pose_01_be418e68.png
        ├── pose_01_be418e68.txt  ← 只包含图片描述
        ├── pose_02_0e450492.png
        └── pose_02_0e450492.txt  ← 只包含图片描述
```

### pose_01_be418e68.txt 内容示例

```
A character wearing a white traditional outfit with intricate patterns, standing in a well-lit room with wooden floors and decorative elements in the background.
```

**注意**：没有 `zimg_char_role_001,` 前缀！

## 🔄 如何清理已有的标注

如果你已经生成了包含触发词的标注文件，可以：

### 方法 1: 使用清空标注功能

在前端点击 **"🔄 重新打标"** 按钮：
1. 清空所有 .txt 文件
2. 重新生成纯净的标注

### 方法 2: 手动批量清理（Python 脚本）

创建清理脚本 `clean_trigger_words.py`：
```python
"""
清理标注文件中的触发词前缀
"""
from pathlib import Path

def clean_trigger_word(txt_file: Path, trigger_word: str = "zimg_char_role_001"):
    """从标注文件中移除触发词前缀"""
    content = txt_file.read_text(encoding='utf-8').strip()
    
    # 检查是否以触发词开头
    prefix = f"{trigger_word}, "
    if content.startswith(prefix):
        # 移除触发词前缀
        clean_content = content[len(prefix):]
        txt_file.write_text(clean_content, encoding='utf-8')
        print(f"✅ 清理: {txt_file.name}")
        return True
    return False

def main():
    # 修改为你的项目路径
    project_dir = Path("d:/k-trainer/datasets/projects/proj_8bb0144f/10_Role_001")
    
    cleaned = 0
    for txt_file in project_dir.glob("*.txt"):
        if clean_trigger_word(txt_file):
            cleaned += 1
    
    print(f"\n🎉 完成！清理了 {cleaned} 个文件")

if __name__ == "__main__":
    main()
```

运行脚本：
```bash
python clean_trigger_words.py
```

## 🧪 验证标注文件

检查标注文件是否正确：
```bash
# Windows
type "d:\k-trainer\datasets\projects\proj_xxx\10_Role_001\pose_01.txt"

# 应该只看到图片描述，没有触发词前缀
```

## 📝 训练配置参考

### 在 YAML 配置中使用触发词

```yaml
# configs/train_lora_qwen_image.yaml

datasets:
  - path: "datasets/projects/proj_8bb0144f/10_Role_001"
    caption_ext: "txt"
    # 训练时在每个 caption 前自动添加触发词
    prepend_text: "zimg_char_role_001"
    # 或者使用
    trigger_word: "zimg_char_role_001"

train:
  # 训练参数
  epochs: 10
  batch_size: 1
  # ...
```

### 训练器中的实现

训练器会在数据加载时处理：
```python
# 伪代码示例
def load_sample(image_path, caption_path, trigger_word):
    caption = read_text(caption_path)  # "A character wearing..."
    
    if trigger_word:
        # 在训练时添加触发词
        full_prompt = f"{trigger_word}, {caption}"
    else:
        full_prompt = caption
    
    return image, full_prompt
```

## ❓ 常见问题

### Q1: 为什么要把触发词从标注文件中移除？

**答**: 
1. **数据纯净性**: 标注文件应该只包含对图片的描述
2. **灵活性**: 可以在训练时随时修改触发词，而不需要重新生成标注
3. **复用性**: 同一套标注可以用于不同的触发词
4. **最佳实践**: 大多数训练框架都在配置文件中设置触发词

### Q2: 训练时还会用到触发词吗？

**答**: 会的！触发词在训练时仍然很重要，但应该通过训练配置传入，而不是写在标注文件里。

### Q3: 如果我想让不同的图片使用不同的触发词怎么办？

**答**: 这种情况确实需要在标注文件中包含触发词。但对于 LoRA 训练，通常所有图片使用同一个触发词，所以在配置中设置更合理。

### Q4: 我已经生成了包含触发词的标注，需要重新打标吗？

**答**: 建议重新打标，或者使用上面提供的清理脚本批量移除触发词前缀。

### Q5: trigger_word 参数还有用吗？

**答**: 在 auto-label 接口中，目前 trigger_word 参数已经不使用了。但在训练接口或配置文件中，它仍然是必需的。

## 🔗 相关文档

- 训练配置文件: `configs/train_lora_qwen_image.yaml`
- 数据集处理: `src/data/dataset.py`
- 前端配置: `frontend/src/components/TrainConfig.vue`

---

**总结**: 标注文件只保存图片描述，触发词在训练配置中统一管理。这是更清晰、更灵活的做法。✅
