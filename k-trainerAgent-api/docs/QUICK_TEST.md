# 快速测试指南

## 测试自动扩展功能

### 1. 启动服务

**Terminal 1: k-trainerAgent**
```bash
cd d:\k-trainerAgent
python main.py
```

**Terminal 2: k-trainer Frontend**
```bash
cd d:\k-trainer\frontend
npm run serve
```

### 2. 测试步骤

1. 浏览器访问 `http://localhost:8188`
2. 上传 1 张角色图片（任意风格）
3. 点击 "🚀 自动扩展数据集"
4. 观察终端日志输出

### 3. 预期日志输出

**正常情况**：
```
[INFO] Using SeeDream API: https://ark.cn-beijing.volces.com/api/v3
[INFO] Model: doubao-seedream-4-5-251128
[INFO] Converting reference image to base64...
[INFO] Generating image 1/4 with prompt: 保持角色外观和画风不变，改为站立姿态...
[INFO] Downloading image from https://ark-content-generation...
[SUCCESS] Generated and saved image 1/4
[INFO] Generating image 2/4 with prompt: 保持角色外观和画风不变，改为坐姿...
[INFO] Downloading image from https://ark-content-generation...
[SUCCESS] Generated and saved image 2/4
...
```

**部分图片被过滤**：
```
[INFO] Generating image 2/4 with prompt: 保持角色外观和画风不变，改为坐姿...
[ERROR] SeeDream API error for image 2 (Status 400): {"error":{"code":"OutputImageSensitiveContentDetected"...
[WARNING] Image 2 filtered by content safety - skipping
[INFO] Generating image 3/4 with prompt: 保持角色外观和画风不变，改为特写肖像...
[SUCCESS] Generated and saved image 3/4
...
[WARNING] Only generated 3/4 images (some were filtered)
```

### 4. 验证结果

**前端提示**：
- 如果全部成功：`🎉 成功生成 4 张训练图片！`
- 如果部分被过滤：`⚠️ 成功生成 3 张训练图片（有 1 张因内容审核被跳过）`

**图片显示**：
- 页面应该显示生成的图片（3-4 张）
- 图片应该保持与上传图片相同的角色外观
- 姿态和场景应该与提示词一致

**文件位置**：
- Windows: `C:\Users\用户名\AppData\Local\Temp\k-trainer\expanded_images\`
- 文件名格式: `expanded_1_xxxxxxxx.png`

### 5. 测试不同场景

#### 场景 1: 动漫角色
- 上传动漫风格图片
- 应该生成同样风格的图片

#### 场景 2: 写实人像
- 上传照片
- 应该生成同样写实风格的图片

#### 场景 3: 简笔画/卡通
- 上传简化风格图片
- 应该保持相同的简化风格

### 6. 常见问题

**Q: 所有图片都被过滤了？**
A: 参考图片可能包含敏感内容，尝试其他图片

**Q: 生成的图片与参考图不一致？**
A: 检查提示词是否包含"保持角色外观和画风不变"

**Q: 生成很慢？**
A: 正常现象，每张图片需要 10-20 秒，4 张总共约 40-80 秒

**Q: 图片无法显示？**
A: 检查 k-trainerAgent 是否在运行，URL 应该是 `http://localhost:8000/temp/expanded_images/xxx.png`

### 7. 调试技巧

**查看详细日志**：
- 终端会显示每一步的详细信息
- 包括 API 调用、下载进度、错误信息

**检查生成的图片**：
- 手动访问图片 URL 确认是否成功下载
- 检查本地文件夹确认文件是否存在

**修改提示词测试**：
- 编辑 `training.py` 修改 `prompt_templates`
- 重启 k-trainerAgent
- 再次测试

### 8. 性能指标

- **单张图片生成时间**: 10-20 秒
- **4 张图片总时间**: 40-80 秒
- **成功率**: 通常 75-100%（取决于内容审核）
- **图片质量**: 2K (约 1024x1536)
- **图片大小**: 约 1-3 MB/张

### 9. 后续测试

生成图片后可以测试：
- 添加更多手动上传的图片
- 达到至少 5 张后开始训练
- 验证训练结果
