# 豆包配置验证指南

## ✅ 正确的配置结构

### 重要说明

**图像生成** 和 **视觉理解** 是两个独立的服务，使用不同的配置！

```
┌─────────────────────────────────────────────────────────────┐
│                     豆包服务配置                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. 图像生成 (SeedDream)                                     │
│     ├─ SEEDDREAM_API_KEY     (图像生成专用 API Key)         │
│     ├─ SEEDDREAM_API_URL                                    │
│     └─ SEEDDREAM_MODEL                                      │
│                                                             │
│  2. 视觉理解 (Vision)                                        │
│     ├─ DOUBAO_VISION_API_KEY  (视觉理解专用 API Key)        │
│     ├─ DOUBAO_VISION_API_URL                                │
│     └─ DOUBAO_VISION_MODEL    (推理接入点 ID)               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## 📋 .env 配置模板

请确保你的 `.env` 文件包含以下配置：

```bash
# ============================================
# 豆包 SeedDream (图像生成服务)
# ============================================
SEEDDREAM_API_KEY=你的图像生成API_Key
SEEDDREAM_API_URL=https://ark.cn-beijing.volces.com/api/v3
SEEDDREAM_MODEL=doubao-seedream-4-5-251128

# ============================================
# 豆包视觉理解 (图像打标/描述生成服务)
# ============================================
DOUBAO_VISION_API_KEY=你的视觉理解API_Key
DOUBAO_VISION_API_URL=https://ark.cn-beijing.volces.com/api/v3
DOUBAO_VISION_MODEL=doubao-seed-1-8-251228
```

## 🔍 配置检查清单

### 1. API Key 检查

- [ ] `SEEDDREAM_API_KEY` 已设置（用于图像生成）
- [ ] `DOUBAO_VISION_API_KEY` 已设置（用于视觉理解）
- [ ] 两个 API Key 可以相同，也可以不同（取决于你的账号配置）
- [ ] API Key 没有多余的空格或引号
- [ ] API Key 格式正确（通常是 32-36 位字符）

### 2. 推理接入点 ID 检查

- [ ] `DOUBAO_VISION_MODEL` 是你在火山引擎控制台创建的推理接入点 ID
- [ ] 官方示例中的 `doubao-seed-1-8-251228` 就是推理接入点 ID 的格式
- [ ] 在控制台确认该接入点状态为"运行中"

### 3. Base URL 检查

- [ ] 两个服务使用相同的 Base URL: `https://ark.cn-beijing.volces.com/api/v3`
- [ ] URL 没有多余的 `/` 结尾

## 🧪 验证步骤

### 步骤 1: 检查 .env 文件

```bash
# 在项目根目录
cd d:\k-trainerAgent

# 打开 .env 文件查看
notepad .env
```

确认包含所有必需的配置项。

### 步骤 2: 运行测试脚本

```bash
python test_doubao_endpoint.py
```

### 步骤 3: 解读测试结果

**✅ 成功的输出**:
```
📋 配置信息:
   API Key: 01620405-9067-4141...
   接入点 ID: doubao-seed-1-8-251228
   Base URL: https://ark.cn-beijing.volces.com/api/v3

🔄 测试接入点连接...
✅ 接入点连接成功！
📝 响应内容: 你好！我是豆包...
🎉 配置正确，可以正常使用！
```

**❌ 失败的输出 - ModelNotOpen**:
```
❌ 接入点测试失败
错误信息: ModelNotOpen...

🔍 问题诊断:
   1. 接入点 ID 可能不正确
   2. 或者 API Key 对应的账号没有权限访问此接入点
```

**解决方法**:
1. 登录火山引擎控制台
2. 检查推理接入点是否存在
3. 确认 API Key 和接入点在同一账号下

**❌ 失败的输出 - InvalidAPIKey**:
```
❌ 接入点测试失败
错误信息: InvalidAPIKey...

🔍 问题诊断: API Key 无效
```

**解决方法**:
1. 检查 `DOUBAO_VISION_API_KEY` 是否正确复制
2. 在控制台重新生成 API Key
3. 确认没有多余的空格或换行

### 步骤 4: 重启服务并测试

```bash
# 重启 k-trainerAgent 服务
cd d:\k-trainerAgent
python main.py
```

然后：
1. 上传图片
2. 点击"自动打标"
3. 查看日志输出

## 📊 配置对比表

| 配置项 | 用途 | 示例值 | 是否必需 |
|--------|------|--------|---------|
| `SEEDDREAM_API_KEY` | 图像生成 | `01620405-9067...` | 如果使用图像生成功能 |
| `DOUBAO_VISION_API_KEY` | 视觉理解/打标 | `01620405-9067...` | ✅ 必需（用于自动打标） |
| `DOUBAO_VISION_MODEL` | 推理接入点 ID | `doubao-seed-1-8-251228` | ✅ 必需 |

## ❓ 常见问题

### Q1: 视觉理解和图像生成可以使用同一个 API Key 吗？

**可以**，如果你的账号同时有两个服务的权限。但建议在 `.env` 中都设置：
```bash
SEEDDREAM_API_KEY=your-key-here
DOUBAO_VISION_API_KEY=your-key-here  # 可以是同一个
```

### Q2: 我只在 .env.example 中看到 SEEDDREAM_API_KEY，没有 DOUBAO_VISION_API_KEY？

这是之前的配置错误。请：
1. 参考本文档的模板
2. 在 `.env` 文件中添加 `DOUBAO_VISION_API_KEY`
3. 重启服务

### Q3: 为什么官方示例中没有 DOUBAO_VISION_API_KEY？

官方示例使用的是环境变量 `ARK_API_KEY`。我们的项目为了区分不同服务，使用了更明确的命名：
- `SEEDDREAM_API_KEY` - 图像生成
- `DOUBAO_VISION_API_KEY` - 视觉理解

### Q4: 我的配置文件中有 SEEDDREAM_API_KEY，但代码用的是 DOUBAO_VISION_API_KEY？

这是正确的！最新的代码已经修复了这个混淆：
- `training.py` 现在正确使用 `settings.DOUBAO_VISION_API_KEY`
- 不再错误地使用 `SEEDDREAM_API_KEY` 进行视觉理解

### Q5: 测试脚本通过了，但自动打标还是失败？

可能原因：
1. 服务没有重启（配置未生效）
2. 推理接入点支持文本但不支持多模态（图片+文本）
3. 图片格式或大小问题

解决：
1. 确保重启了服务
2. 在控制台确认接入点支持多模态输入
3. 尝试不同的图片

## 🔗 相关文档

- `HOW_TO_GET_ENDPOINT_ID.md` - 如何获取推理接入点 ID
- `MODEL_ACTIVATION_GUIDE.md` - 模型激活指南
- `DOUBAO_VISION_FINAL.md` - 完整实现说明
- `test_doubao_endpoint.py` - 配置测试脚本

## 💡 最佳实践

1. **分离配置**: 图像生成和视觉理解使用独立的配置项
2. **清晰命名**: 使用明确的环境变量名称
3. **验证测试**: 每次修改配置后运行测试脚本
4. **重启服务**: 修改 `.env` 后必须重启服务
5. **文档记录**: 在 `.env` 中添加注释说明每个配置的用途
