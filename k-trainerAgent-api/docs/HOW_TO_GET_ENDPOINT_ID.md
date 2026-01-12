# 如何获取豆包推理接入点 ID

## 问题说明

错误信息：
```
ModelNotOpen: Your account has not activated the model doubao-seed-1-8-251228
```

**原因**: `doubao-seed-1-8-251228` 是官方示例中的推理接入点 ID，不是你账号的。每个用户需要在火山引擎控制台创建自己的推理接入点。

## 📋 步骤指南

### 1. 登录火山引擎控制台

访问: https://console.volcengine.com/

### 2. 进入 Ark 平台

- 在左侧菜单找到 **Ark** 或 **模型推理**
- 点击进入 Ark 控制台

### 3. 创建推理接入点

#### 方法 A: 通过模型广场

1. 进入 **模型广场** 或 **模型中心**
2. 搜索 **Doubao** 多模态视觉模型
3. 选择以下模型之一：
   - **Doubao Vision Pro** (通用视觉理解)
   - **Doubao Vision Lite** (轻量级)
   - **Doubao Seed 系列** (图像生成+理解)

4. 点击 **创建推理接入点** 或 **在线推理**
5. 填写接入点信息：
   - 接入点名称: 自定义（如 `my-vision-endpoint`）
   - 选择规格和计费方式
6. 点击 **创建**

#### 方法 B: 通过推理接入点列表

1. 进入 **推理接入点管理**
2. 点击 **创建推理接入点**
3. 选择模型类型: **多模态**
4. 选择具体模型（Doubao Vision 系列）
5. 配置并创建

### 4. 获取接入点 ID

创建成功后，在推理接入点列表中：
- 找到你刚创建的接入点
- 查看 **接入点 ID** 或 **Endpoint ID**
- 格式通常是：
  - `ep-20240108-xxxxxx`（Endpoint ID 格式）
  - 或类似 `doubao-seed-1-8-251228` 的格式

**复制这个 ID** ← 这就是你需要的！

### 5. 配置到项目中

#### 方式 1: 使用 .env 文件（推荐）

在 `d:\k-trainerAgent\` 目录创建或编辑 `.env` 文件：

```bash
# .env
SEEDDREAM_API_KEY=01620405-9067-4141-a7ff-d569df09b03e
DOUBAO_VISION_MODEL=你的推理接入点ID
```

例如：
```bash
DOUBAO_VISION_MODEL=ep-20240108-abc123
```

#### 方式 2: 直接修改 config.py

编辑 `d:\k-trainerAgent\app\core\config.py`:

```python
DOUBAO_VISION_MODEL: str = "你的推理接入点ID"
```

### 6. 重启服务测试

```bash
cd d:\k-trainerAgent
# 停止服务 (Ctrl+C)
python main.py
```

然后：
1. 上传图片
2. 点击"自动打标"
3. 查看日志

## 🎯 完整示例流程

```bash
# 1. 在控制台创建推理接入点
#    → 获得接入点 ID: ep-20240108-abc123

# 2. 创建 .env 文件
cd d:\k-trainerAgent
notepad .env

# 3. 填入配置
SEEDDREAM_API_KEY=01620405-9067-4141-a7ff-d569df09b03e
DOUBAO_VISION_MODEL=ep-20240108-abc123

# 4. 保存并重启服务
python main.py
```

## 📸 控制台截图位置（参考）

### 在哪里找到接入点 ID？

1. **推理接入点列表页面**:
   ```
   名称                | 接入点 ID              | 模型          | 状态
   my-vision-endpoint | ep-20240108-abc123    | Doubao Vision | 运行中
                         ↑ 复制这个
   ```

2. **接入点详情页面**:
   ```
   基本信息
   ├─ 接入点名称: my-vision-endpoint
   ├─ 接入点 ID: ep-20240108-abc123  ← 复制这个
   ├─ 模型: Doubao Vision Pro
   └─ 状态: 运行中
   ```

## ❓ 常见问题

### Q1: 找不到推理接入点选项？

确保：
- 账号已实名认证
- 已开通 Ark 服务
- 账号有足够的余额或配额

### Q2: 创建接入点需要付费吗？

根据计费方式不同：
- **按量付费**: 按实际使用量计费
- **包年包月**: 需要预付费

通常有免费试用额度，具体查看控制台说明。

### Q3: 可以使用多个接入点吗？

可以。你可以创建多个接入点，并在 `.env` 中切换使用。

### Q4: 接入点 ID 和模型名称的区别？

- **模型名称**: `Doubao Vision Pro`（产品名称）
- **接入点 ID**: `ep-20240108-abc123`（你创建的实例唯一标识）

调用 API 时使用的是**接入点 ID**，不是模型名称。

### Q5: 还是报 ModelNotOpen 错误？

可能原因：
1. 接入点 ID 复制错误（注意空格、大小写）
2. 接入点状态不是"运行中"
3. API Key 权限不足

解决：
- 在控制台检查接入点状态
- 重新复制接入点 ID
- 确认 API Key 有访问该接入点的权限

## 📞 需要帮助？

如果遇到问题：
1. 检查火山引擎控制台的帮助文档
2. 联系火山引擎客服
3. 查看 Ark 平台的快速入门指南

## 🔗 相关链接

- 火山引擎控制台: https://console.volcengine.com/
- Ark 平台文档: https://www.volcengine.com/docs/82379
- 技术支持: 控制台右上角"工单"

---

**重要提示**: 官方示例代码中的接入点 ID 只是示例，你必须使用自己账号创建的接入点 ID。
