# 豆包视觉模型激活指南

## 问题说明

如果看到以下错误：
```
ModelNotOpen: Your account has not activated the model xxx. 
Please activate the model service in the Ark Console.
```

这说明你的豆包账号**没有激活**该模型。

## 快速解决方案

### 方案1: 使用已激活的通用模型（推荐）

我已将默认模型改为 `doubao-vision-pro-32k`，这是一个通用模型，通常默认激活。

**操作步骤**:
1. **重启 k-trainerAgent 服务**（必须！）
   ```bash
   # 停止服务（Ctrl+C）
   # 重新启动
   python main.py
   ```

2. 重新尝试打标

3. 如果还是失败，尝试方案2

### 方案2: 测试其他可用模型

如果 `doubao-vision-pro-32k` 也未激活，按以下顺序测试：

#### 步骤1: 创建 `.env` 文件

在 `d:\k-trainerAgent\` 目录下创建 `.env` 文件（如果不存在）。

#### 步骤2: 依次测试以下模型

**测试模型1**: `doubao-vision-lite-32k`（轻量级，通常已激活）
```bash
# .env 文件内容
DOUBAO_VISION_MODEL=doubao-vision-lite-32k
```

**测试模型2**: `doubao-1-5-vision-pro-250328`
```bash
DOUBAO_VISION_MODEL=doubao-1-5-vision-pro-250328
```

**测试模型3**: `doubao-seed-1-6-vision-250815`（需要激活）
```bash
DOUBAO_VISION_MODEL=doubao-seed-1-6-vision-250815
```

#### 步骤3: 每次修改后重启服务并测试

```bash
1. 停止服务（Ctrl+C）
2. 重新启动: python main.py
3. 上传图片并点击"自动打标"
4. 查看日志，如果成功则停止，否则继续下一个模型
```

### 方案3: 在豆包控制台激活模型（推荐使用最新模型）

如果你想使用最新的 `doubao-seed-1-6-vision-250815` 模型：

#### 步骤1: 访问火山引擎 Ark 控制台

打开浏览器访问：
- 火山引擎控制台: https://console.volcengine.com/
- 或直接访问 Ark 平台: https://www.volcengine.com/product/ark

#### 步骤2: 激活模型服务

1. 登录你的火山引擎账号
2. 进入 **Ark 模型广场** 或 **模型服务**
3. 搜索 `doubao-seed-1-6-vision` 或 `Doubao Vision`
4. 点击 **开通** 或 **激活** 按钮
5. 根据提示完成激活流程（可能需要实名认证）

#### 步骤3: 更新配置

激活后，在 `.env` 文件中设置：
```bash
DOUBAO_VISION_MODEL=doubao-seed-1-6-vision-250815
```

#### 步骤4: 重启服务并测试

```bash
python main.py
```

## 推荐配置

### 场景1: 快速开始（不想配置）

使用默认配置即可（已改为 `doubao-vision-pro-32k`）：
- ✅ 无需创建 `.env` 文件
- ✅ 重启服务即可使用

### 场景2: 追求速度

```bash
# .env
DOUBAO_VISION_MODEL=doubao-vision-lite-32k
```

### 场景3: 追求质量

激活并使用最新模型：
```bash
# .env
DOUBAO_VISION_MODEL=doubao-seed-1-6-vision-250815
```

### 场景4: 平衡性能和质量

```bash
# .env
DOUBAO_VISION_MODEL=doubao-vision-pro-32k
```

## 验证配置

启动服务后，在日志中查看使用的模型：

```bash
[INFO] Using vision model: doubao-vision-pro-32k
```

或者在打标时查看请求日志。

## 常见问题

### Q1: 如何知道哪些模型已激活？

访问豆包控制台 → 我的服务 → 已开通服务

### Q2: 激活模型需要付费吗？

大多数豆包视觉模型提供免费额度，超出后按量计费。具体价格查看火山引擎官网。

### Q3: 可以在运行时切换模型吗？

不可以，需要：
1. 停止服务
2. 修改 `.env` 文件
3. 重启服务

### Q4: 如何查看 API 调用日志？

启动服务时会在控制台输出详细日志，包括：
- 使用的模型名称
- API 请求和响应
- 错误信息

## 联系支持

如果所有模型都无法使用，建议：
1. 检查 API Key 是否正确（`.env` 中的 `SEEDDREAM_API_KEY`）
2. 访问豆包官方文档: https://www.volcengine.com/docs/82379
3. 联系火山引擎技术支持
