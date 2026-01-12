
## 整体思路（承接你上面的设想）

在当前版本里，我们把流程调整为**更偏“角色创建向导”式**的体验：

> **用户只需要：上传一张角色图片（自带画风）**  
> 系统自动完成：画风提取 → 预处理 → 参考图推理扩增数据集（延用原图画风）→ 分角色/分姿态归档 → 文本打标 → 调用训练平台 → 产出 LoRA。

也就是说，不再要求用户上传大量数据集，而是**从一张高质量参考图出发，自动扩增出一套完整训练集**。

下面我分两块说：

- **一、推荐的 Agent 流程（从上传到训练）**
- **二、针对 z-image + LoRA 场景的一些具体建议**

---

## 一、推荐的 Agents 流程设计

你可以把整个系统想成一个“工作流编排器 + 多个专职小 Agent”，每个 Agent 只干好自己那一环。

### 1. **Orchestrator / Flow Agent（总调度）**

**职责：**

- 负责整条流水线的 **状态机 / DAG 编排**。
- 维护一次“项目”的状态（针对“单张参考图 → 自动扩增”的新流程），例如：  
  `UPLOADED → PREPROCESSED → AUGMENTED → LABELED → CONFIG_READY → TRAINING → DONE / FAILED`
- 按状态依次调度其他 Agent，并做错误重试 / 人工兜底。

**工作流编排器选型：**

明确推荐 **LangGraph** 作为主工作流编排器：
- **原因**：与LangChain生态集成最好，专为AI Agent设计
- **对比**：Temporal/Prefect更适合通用分布式任务，本项目是AI驱动的流程，LangGraph提供了更好的Agent状态管理和条件分支能力
- **优势**：内置checkpointing、人工审核节点、动态路由等特性，非常适合需要人工干预的训练流程

**建议：**

- Orchestrator 尽量少让 LLM“自由发挥”，更多是 **规则 + 状态机**，LLM 只负责“决策点”。
- 不要只靠单个 LLM 进行编排，而是结合LangGraph的状态图机制。

---

### 2. **Dataset Ingest Agent（数据接入 Agent：单张角色图）**

**触发：**

- 用户在前端上传 **一张角色图片**（图片自带画风，无需用户选择）。

**工具：**

- 文件系统 / 对象存储工具（上传、存储路径生成）
- 元数据存储（DB）工具：记录该角色的 `project_id / role_id / raw_image_path / upload_time`
- 画风分析工具（可选，也可在预处理阶段提取）：初步识别画风特征

**工作：**

- 校验上传文件是否合法图片（格式、大小、是否损坏）。
- 创建项目基础目录结构（按角色为单位），例如：  
  `project_id/role_001/raw`, `project_id/role_001/preprocessed`, `project_id/role_001/augmented`, `project_id/role_001/labeled`, `project_id/train`, `project_id/val`
- 为当前角色生成唯一 `role_id`，并将原始图片保存到 `raw/` 目录。

---

### 3. **Image QA & Preprocess Agent（图片质检 / 预处理 Agent）**

**目标：** 针对用户上传的单张角色图片，自动完成“放大 / 高清化 / 裁切”等操作，生成适合用作 **参考图（图像编辑模型输入）+ 训练底图** 的高质量版本；同时提取画风信息用于后续生成时的风格描述，配合图像编辑模型实现画风延用。

**工具：**

- 图像分析工具：分辨率检测、人脸/人体检测、构图分析
- 画风分析工具：使用 VLM / 多模态 LLM 提取风格描述，配合图像编辑模型（如 SeeDream 4.0 等）实现画风保持
- 超分辨率 / 去噪模型：如 Real-ESRGAN、SwinIR 等，用于放大+高清化
- 图像裁切工具：根据人物框自动裁切，多版本（半身像、全身像等）
- 可选：NSFW / 违规检测模型（根据业务需求）

**流程：**

1. **分析图片信息**  
   - 读取分辨率、长宽比、主体位置（人脸 / 人体框）。  
   - 判断是否过小（例如短边 < 某阈值，如 512px）。
2. **自动放大 & 高清化**（如果过小或质量不足）：  
   - 调用超分模型进行 2x / 4x 放大；  
   - 进行适度去噪、锐化，保证细节清晰。
3. **自动裁切多版本**：  
   - 基于人脸/人体检测结果，生成若干裁切版本：脸部特写、半身、全身；  
   - 裁切后再统一缩放到 z-image 推荐训练分辨率（例如 768×1152 / 1024×1024 等）。
4. **画风描述提取**：  
   - 调用 VLM 生成结构化风格描述（例如 `{"style_type": "anime", "shading": "soft", "details": "detailed eyes, clean lines"}`），保存为 `style_metadata.json`；  
   - 这部分用于配合图像编辑模型（如 SeeDream 4.0）进行推理：**图片参考（原图） + 风格描述文本 → 生成保持画风的新图片**。
5. **输出**：  
   - 将预处理后的图片保存到 `role_001/preprocessed/`；  
   - 可选地保存画风元数据：`role_001/style_metadata.json`；  
   - 记录每个版本的用途标记（例如：`portrait`, `half_body`, `full_body`），作为后续 **imageEdit 参考图推理** 的输入。

> 这一层的目标：从“用户随手上传的一张图”，稳健地得到一套**干净、清晰、结构多样**的参考图和风格描述，为后续使用图像编辑模型（如 SeeDream 4.0）进行数据扩增做准备。

---

### 4. **Reference Inference & Dataset Augmentation Agent（参考图推理 / 数据扩增 Agent）**

在新的流程中，这是“自动造数据集”的核心 Agent。

**目标：**

- 使用预处理后的角色图片作为**参考图**，按照一套预先设计好的“推理预设”（prompts + 姿态/场景模板），批量生成训练所需的图片数据集：
  - 预计支持 **约 10 个角色配置**（不同角色的设定，通过提示词模版进行推理），
  - 每个角色下包含 **多种姿态 / 场景** 的生成图。

**工具：**

- 图像编辑模型推理服务：封装 SeeDream 4.0 或类似的图像编辑模型，支持 **"参考图 + 风格描述 + 角色/姿态 prompt"** 的调用方式.

**流程：**

1. **生成角色配置清单**  
   - 由系统预置或通过 LLM 根据**从原图提取的画风信息**生成约 10 个角色配置（故事中需要的不同角色设定，但整体画风与参考图保持一致）。  
   - 对每个角色配置生成唯一 `role_k` 标识（例如 `role_001` ~ `role_010`）。
2. **为每个角色配置姿态/场景预设**  
   - 每个 `role_k` 下包含多个姿态/场景组合模板（如 5–10 个）：  
     - 站立、坐姿、跑步、近景、远景、室内、室外等。
3. **执行参考图推理扩增数据**  
   - 输入构成：
     - **参考图**：预处理后的原图作为视觉参考
     - **风格描述**：从 `style_metadata.json` 读取的文本描述
     - **角色配置**：当前 `role_k` 的角色设定（外观特征）
     - **姿态/场景模板**：当前要生成的姿态和场景描述
   - 调用图像编辑模型（如 SeeDream 4.0）：通过 **图片参考 + 风格描述 + 角色姿态prompt** 三者结合，生成保持原图画风的新图片；  
   - 将同一 `role_k` 的图片保存到对应目录：  
     - `project_id/role_001/augmented/pose_01_xxx.png`  
     - `project_id/role_002/augmented/pose_03_xxx.png` 等.
4. **按角色分文件夹管理**  
   - 不同 `role_k` 严格用不同文件夹区分，目录命名规范为：`10_Role_001/`, `10_Role_002/` ...  
     - 其中前缀 `10` 表示当前角色对应的 **Repeat 次数**（目前暂时写死为 10，后续可改为可配置）；  
   - 这样的命名有利于在训练配置中直接解析出角色 ID 和 Repeat 值，也方便后续选择“单一角色 LoRA”或“多角色联合训练”。

> 这一层的关键：用一套**可配置的“推理预设体系”**，把“单张角色图 + 自动提取的画风”自动扩展成一个结构良好的、多姿态、多场景的训练集。**通过图像编辑模型的双输入机制（图片参考 + 风格描述），确保所有生成的扩增图片都保持原图的画风特征。**

---

### 5. **Auto Labeling & Caption Agent（自动打标 / 文本描述 Agent）**

这一步在新流程里，主要面对的是 **自动生成的扩增图片**，仍然是决定 LoRA 角色“可控且稳定”的关键环节。

**目标：** 为每张生成图自动生成：

- **角色 ID / tag**：区分不同 `role_k`；  
- **单图描述（caption）**：包括外观、动作、表情、环境、画风等；  
- 可选：**负面提示词（negative prompts）** 模板，供训练/推理使用。

**工具：**

- 图像→文本模型：如 BLIP、GIT、MiniGPT4、InternVL、Qwen-VL 等（可以是你已有的推理服务）。
- 多模态 LLM Agent（LangChain + VLM）：接收图片和角色设定，输出结构化 JSON.
- 文本清洗工具：正则、规则、tag 归一化（如 hair_color, eye_color 等统一命名）。

**流程：**

1. **带上下文地调用 VLM**  
   - 对每张扩增图片调用 VLM，但同时输入该图片所属的 `role_k` 及对应的“角色设定文档”（例如发色、发型、气质等），避免跑偏。  
2. **用 LLM 对描述进行规范化**：
   - 统一格式：`<触发词>, <外观>, <姿态>, <场景>, <画风>`，例如：  
     - `zimg_char_alice, 1girl, short brown hair, blue eyes, standing, office, soft lighting, anime style`  
   - 强制加入角色触发词：如 `zimg_char_alice_role_001`；  
   - 控制长度和 token 数（适配 z-image / SD 等的限制）。
3. **写入标注文件**：
   - 单图 caption：与图片同名的 `.txt` 文件，例如：  
     - `project_id/role_001/augmented/pose_01_xxx.png`  
     - `project_id/role_001/augmented/pose_01_xxx.txt`  
   - 或集中式 JSON：`captions_role_001.json`，包含 `image_path / caption / tags`.

**建议：**

- 同一角色在所有图片中必须使用**统一且唯一的触发词**（可带 role_k 后缀）：  
  - 例如：`zimg_char_alice_role_001` ~ `zimg_char_alice_role_010`；  
  - 或用一个总触发词 + 子标签（看你后续生成端的需求）。
- 可以在项目开始阶段生成一个 `character_manifest.json`，记录：  
  - 角色名、触发词、role_k 列表、每个角色的关键特征，供打标 Agent 调用。

---

### 6. **Dataset Curation & Split Agent（数据整理 / 划分 Agent）**

**目标：** 决定哪些图进训练 / 验证，标签分布是否合理。

**工具：**

- 简单统计分析：计算每个 tag / 角色的出现次数。
- 数据划分工具：按比例划分 train/val（如 9:1）。

**工作：**

- 过滤掉样本过少（如某角色只出现 1~2 张，不适合单独训练）的 tag.
- 保证 train / val 在角色 / 场景上的分布不要偏得太离谱.
- 产生：
  - `train/` 目录 + 清单
  - `val/` 目录 + 清单
  - 可选：一个总的 `dataset_meta.json`（汇总统计）。

---

### 7. **Training Config Generator Agent（训练配置生成 Agent）**

**目标：** 根据数据统计 + 用户要求（迭代数、显存、分辨率等）自动生成一套 **LoRA 训练配置**，符合 z-image 训练平台的接口规范。

**工具：**

- 你的训练平台 API Schema（yaml / json）
- LLM：根据“需求 + 模板”生成 config，并做 self-check

**输入：**

- 数据集统计：图片数量、平均分辨率、角色数量.
- 用户参数（可选）：训练时长、预算、显卡型号 / 显存、目标质量优先 or 速度优先.
- 固定模板：z-image LoRA 训练需要的字段（如学习率、rank、network_dim、network_alpha、batch_size、resolution 等）。

**输出：**

- 标准化的 config JSON/YAML，直接可给训练平台调用.
- 例：`training_config.json`，包括：
  - 数据路径
  - LoRA 参数
  - 训练超参
  - 输出模型保存路径等.

**建议：**

- 用 LLM 先生成，再用 Rule-based 校验一遍（字段是否齐全、数值合法）。

---

### 8. **Training Launcher Agent（训练启动 Agent）**

**目标：** 自动调你现有的“训练工具平台 API”，发起训练任务.

**工具：**

- HTTP / gRPC / CLI 调用工具：封装成一个 `start_training(config)` 工具.
- 元数据 DB：记录 `job_id / status / logs_path / model_output_path`.

**流程：**

1. 将 config 发送给训练平台（POST / CLI）。
2. 解析返回的 `job_id`.
3. 更新项目状态为 `TRAINING`.
4. 将训练日志 / 中间 checkpoint 的路径记录下来.



### 9. **Model Registry & Inference Agent（模型登记 / 推理 Agent）**

**目标：** 把训练好的 LoRA 纳入平台可用资源，并做简单验证.

**工具：**

- 模型仓库管理工具：登记模型 ID、版本、路径、关联项目.
- 推理服务调用工具：用新 LoRA 生成几张验证图.
- 可选：自动打评分（CLIPScore、图像质量评分）+ 人工审核入口.

**工作：**

- 把模型元信息注册到“模型库”.
- 自动触发一次“Smoke Test”：
  - 用预设 prompt（使用该角色触发词）生成图，检查是否“像本人”.
- 给用户返回：
  - LoRA 标识（如 `lora:zimage_char_001_v1`)
  - 示例 Prompt
  - 验证效果图链接.

---

## 二、结合 z-image + LoRA 的具体建议

### 1. **关于“角色”的一致性**

- **统一触发词**：为每个角色指定一个唯一 ID，如 `zimg_char_alice`.
- 打标 Agent 必须保证：
  - 所有属于此角色的图，caption 中都包含该 ID.
  - 其他角色不能误用这个 ID.
- 可以在项目开始阶段生成一个 `character_manifest.json`：  
  - 角色名、触发词、核心特征（发色、发型、服装、气质）。

### 2. **画风延用机制**

- **技术实现**：通过图像编辑模型（如 **SeeDream 4.0** 等）的双输入机制实现
- **输入组合**：
  1. **图片参考**：预处理后的原图作为视觉参考
  2. **风格描述**：从 `style_metadata.json` 读取的文本描述
  3. **生成指令**：角色配置 + 姿态/场景模板
- **工作原理**：
  - 图像编辑模型同时接收图片和文本两路信息
  - 图片参考提供视觉层面的画风特征（色调、笔触、质感等）
  - 风格描述提供语义层面的风格约束（如"anime style, soft shading")
  - 两者结合确保生成图片在新姿态/场景下仍保持原图画风
- **关键点**：
  - 不是纯文本生成（Text-to-Image），而是基于参考图的编辑生成（Image+Text-to-Image）
  - 风格描述文本起辅助作用，主要画风来自图片参考本身

### 3. **图片预处理建议**

- 分辨率统一到 z-image 推荐尺寸（比如 1536x1536等，视模型而定）。
- 不要过度裁剪导致人物残缺；可以用 Agent 做“人脸 / 人体检测”后再裁剪.
- 尽量剔除：
  - 严重遮挡、背影、极端角度（如果你 LoRA 不是专门训练这些）。

### 4. **打标 / caption 的细节**

- 尽量控制为：**“触发词 + 外观 + 场景 + 画风（从原图提取）”** 的格式，比如：
  - `zimg_char_alice, 1girl, short brown hair, blue eyes, white shirt, office, soft lighting, anime style`（画风部分来自原图提取）
- 可用 LLM 对原始 VLM 输出做二次整理：
  - 映射到固定 tag 词表；
  - **确保画风标签与从原图提取的画风信息一致**；
  - 控制长度（例如 <= 77 token）。

### 5. **自动训练配置的经验规则**

可以在 Config Generator Agent 里内置一些 heuristics，例如：

- 图片数量 N：
  - `N < 20`：提醒用户数据不足（可以仍然训练，但标记为“风险高”）。
  - `20 <= N <= 100`：LoRA rank 低一些，epoch 多一点。
  - `N > 100`：适当减 epoch，防止过拟合。
- 根据分辨率 / 显存估算 batch size；
- 根据任务是“纯角色”还是“风格 + 场景”调整 learning rate / clip skip。

### 6. **工作流落地建议**

- **不要把整个流程写成一个“大 Agent”**，而是：
  - 工作流框架（LangGraph / 自己实现状态机） + 多个小 Agent / 工具。
  - 每个 Agent 做一件清晰的事，失败可以单步重试。
- 对关键阶段提供“可选人工插入点”：
  - 例如：打标结果可以让用户抽检 10 张，有问题再整体调整策略。

### 7. **安全 & 可靠性**

- 工具层面要限制：
  - `eval` 之类的危险操作（如果有计算工具，务必沙箱）。
- 对每一步的输出做“结构化校验”：
  - JSON Schema 校验；
  - 文件存在性、路径合法性校验。

---

## 三、技术实现建议

### 1. **技术栈推荐**

**后端框架：**

- **FastAPI**：构建 API 服务，提供 RESTful 接口
- **LangChain**：Agent 框架，用于构建智能代理系统
- **Celery**：异步任务队列（用于长时间运行的任务，如图片处理、模型训练等）

**数据处理：**

- **Pillow/OpenCV**：图片处理（裁剪、缩放、格式转换等）
- **pandas**：数据处理和统计分析
- **numpy**：数值计算

**存储：**

- **MinIO/S3**：对象存储（图片、模型文件、训练数据）
- **PostgreSQL**：元数据存储（项目信息、任务状态、配置等）
- **Redis**：缓存和任务队列（Celery broker、临时数据缓存）

### 2. **数据格式设计**

**数据集结构：**

```
dataset/
├── images/
│   ├── image_001.jpg
│   ├── image_001.txt          # 对应的 caption 文件
│   ├── image_002.jpg
│   ├── image_002.txt
│   └── ...
└── metadata.json              # 数据集元数据
```

**metadata.json 示例：**

```json
{
  "project_id": "proj_001",
  "total_images": 100,
  "characters": [
    {
      "role_id": "10_Role_001",
      "trigger_word": "zimg_char_alice_role_001",
      "image_count": 10,
      "repeat": 10
    },
    {
      "role_id": "10_Role_002",
      "trigger_word": "zimg_char_bob_role_002",
      "image_count": 10,
      "repeat": 10
    }
  ],
  "style_metadata": {
    "style_type": "anime",
    "shading_style": "soft",
    "color_palette": "vibrant"
  },
  "created_at": "2024-01-01T00:00:00Z"
}
```

**项目目录结构（完整版）：**

```
project_id/
├── raw/                        # 原始上传图片
│   └── original_image.jpg
├── preprocessed/               # 预处理后的图片
│   ├── portrait.jpg
│   ├── half_body.jpg
│   └── full_body.jpg
├── style_metadata.json         # 画风元数据
├── 10_Role_001/               # 角色 1（Repeat=10）
│   └── augmented/
│       ├── pose_01_xxx.jpg
│       ├── pose_01_xxx.txt
│       └── ...
├── 10_Role_002/               # 角色 2（Repeat=10）
│   └── augmented/
│       └── ...
├── train/                     # 训练集
│   ├── images/
│   │   ├── img_001.jpg
│   │   ├── img_001.txt
│   │   └── ...
│   └── metadata.json
├── val/                       # 验证集
│   ├── images/
│   │   └── ...
│   └── metadata.json
└── training_config.json       # 训练配置
```

---

## 简短小结（方便你落地）

- **新流程建议（面向“单张角色图 → 自动造数据集”）：**  
  上传单张角色图（自带画风）→ 数据接入 Agent → 质检 & 预处理 Agent（**画风提取** + 放大/高清化/裁切） → 参考图推理/数据扩增 Agent（**延用原图画风**，10 个角色 × 多姿态，多文件夹分角色） → 自动打标 Agent → 数据整理/划分 Agent → 配置生成 Agent → 训练启动 Agent → 监控 & 重试 Agent → 模型登记 & 验证 Agent。
- **实现建议：**  
  用 **状态机/工作流** 管理整体，用 LangChain/LangGraph 做 Agent + 工具封装，尽量把“文件操作 / 推理调用 / 训练平台调用”这些做成**明确的工具函数**，让 LLM 只负责：**决策 + 文本生成（caption、config 等）**。
- **z-image + LoRA 关键点：**  
  从单图稳健预处理开始，**自动提取并延用原图画风**，借助参考图推理体系批量扩增（10 角色 × 多姿态，保持原图风格）、按角色分文件夹管理、统一角色触发词、规范化 caption（包含画风标签）、自动生成符合你训练平台规范的配置。

如果你愿意，我可以下一步帮你：  
- 画一份“状态机 / 流程图”的文字版；或者  
- 直接用 LangChain/LangGraph 写出一个雏形的流程定义（Python 代码骨架）。