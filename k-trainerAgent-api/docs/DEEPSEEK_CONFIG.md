# DeepSeek API 配置指南

## 🎯 为什么需要配置 DeepSeek API？

当前系统使用**模拟响应模式**，无法真正进行：
- ✗ 图片内容分析
- ✗ 智能对话理解
- ✗ 上下文记忆
- ✗ 专业建议生成

配置 DeepSeek API 后，将获得：
- ✅ 真实的 AI 图片识别能力
- ✅ 深度对话理解
- ✅ 智能训练建议
- ✅ 专业数据分析

## 🚀 快速配置（3 步）

### 步骤 1: 获取 API Key

访问 [DeepSeek 官网](https://platform.deepseek.com/) 注册并获取 API Key。

### 步骤 2: 配置环境变量

**在 Windows 上：**

```bash
cd d:\k-trainerAgent
copy .env.example .env
notepad .env
```

**在 .env 文件中修改：**

```ini
# 将下面这行的 your-deepseek-api-key-here 替换为你的真实 API Key
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# 其他配置保持默认即可
DEEPSEEK_API_URL=https://api.deepseek.com/v1/chat/completions
DEEPSEEK_MODEL=deepseek-chat
```

### 步骤 3: 重启服务

**停止当前运行的服务：**
- 在运行 `python main.py` 的终端按 `Ctrl+C`

**重新启动：**
```bash
cd d:\k-trainerAgent
python main.py
```

**查看启动信息：**
```
🚀 Starting K-Trainer Agent System v1.0.0
📡 API Server: http://localhost:8000
📚 API Docs: http://localhost:8000/docs
✅ DeepSeek API: Configured (Real AI responses enabled)  ← 看到这个就成功了！
```

## ✅ 验证配置

### 方法 1: 查看启动日志

启动服务时，如果看到：
```
✅ DeepSeek API: Configured (Real AI responses enabled)
```
说明配置成功。

### 方法 2: 访问状态接口

在浏览器打开：`http://localhost:8000/api/v1/chat/status`

应该看到：
```json
{
  "status": "running",
  "service": "K-Trainer Agent Chat",
  "version": "1.0.0",
  "deepseek_configured": true,  ← 这里应该是 true
  "api_url": "https://api.deepseek.com/v1/chat/completions",
  "model": "deepseek-chat"
}
```

### 方法 3: 测试对话

在前端界面：
1. 上传一张图片（比如猫的照片）
2. 输入：`这张图片里有什么？`
3. 如果得到详细的图片分析，说明配置成功！

## 🔍 配置前后对比

### 未配置（模拟模式）

**用户输入：** "这只黄猫在干嘛？" + 图片

**AI 回复：**
```
⚠️ 注意：当前使用模拟响应模式，无法实际分析图片内容。

我注意到您在询问图片中的动物。在模拟模式下，我无法真正识别图片内容。

如果配置了 DeepSeek API，我可以：
- 识别动物的种类和特征
- 描述动物的行为和姿态
- 分析图片的质量和构图
- 给出训练数据标注建议
```

### 已配置（真实 AI）

**用户输入：** "这只黄猫在干嘛？" + 图片

**AI 回复：**
```
[已接收 1 张图片]

这是一只黄色的橘猫，它正在：
- 趴在柔软的垫子上休息
- 眼睛半闭，看起来很放松
- 前爪自然地伸展着
- 整体呈现出慵懒舒适的状态

从图片质量来看：
- 光线充足，色彩饱和
- 焦点清晰，适合作为训练数据
- 建议标注：cat, orange_cat, resting, indoor
```

## 💰 费用说明

DeepSeek API 采用按使用量计费：
- 文本对话：非常便宜
- 图片分析：略贵但价格合理
- 新用户通常有免费额度

具体价格请访问 [DeepSeek 定价页面](https://platform.deepseek.com/pricing)。

## 🔒 安全提示

1. **不要泄露 API Key**
   - `.env` 文件已在 `.gitignore` 中
   - 不要将 API Key 提交到版本控制

2. **定期更换 API Key**
   - 如果怀疑泄露，立即在 DeepSeek 平台重新生成

3. **监控使用量**
   - 在 DeepSeek 平台查看 API 调用次数
   - 设置使用限额避免意外费用

## 🛠️ 故障排除

### 问题 1: 配置后仍显示模拟模式

**解决方案：**
1. 检查 `.env` 文件是否在正确位置（`d:\k-trainerAgent\.env`）
2. 确认 API Key 格式正确（通常以 `sk-` 开头）
3. 重启服务

### 问题 2: API 调用失败

**解决方案：**
1. 检查网络连接
2. 确认 API Key 有效且有余额
3. 查看终端日志中的错误信息

### 问题 3: 响应很慢

**原因：** DeepSeek API 需要时间处理，特别是图片分析

**正常情况：**
- 文本对话：1-3 秒
- 图片分析：3-10 秒

## 📞 获取帮助

遇到问题？
1. 查看后端终端日志
2. 访问 `http://localhost:8000/docs` 测试 API
3. 参考 `AGENT_CHAT_README.md` 完整文档
4. 访问 DeepSeek 官方文档

---

**配置完成后，享受真正的 AI 助手体验！** 🎉
