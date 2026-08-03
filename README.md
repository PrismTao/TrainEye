# TrainEye — YOLO 视觉模型训练平台

基于 Web 的 YOLO 视觉模型全流程管理平台，覆盖数据标注、数据集管理、模型训练、推理测试、图像/视频处理的一站式工作流。支持目标检测、实例分割、OBB 旋转框、Pose 关键点四类视觉任务，兼容 NVIDIA GPU、华为昇腾 NPU 与 CPU 三种算力后端。

> 本项目由 [Myolotrain](https://gitee.com/rock_kim/Myolotrain) 演进，训练与推理引擎基于 [Ultralytics](https://github.com/ultralytics/ultralytics)（AGPL-3.0）。随后进行了系统性重构，包括但不限于：
> - 训练流程与断点续训机制优化
> - 在线标注与数据集管理能力增强
> - 推理模块重构，支持对比与后处理算法
> - UI/UX 重新设计，更名为 YOLOTrainer
> 
> 感谢原作者的开源贡献。



## 目录

- [核心特性](#核心特性)
- [功能介绍](#功能介绍)
- [架构设计](#架构设计)
- [目录结构](#目录结构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [部署方式](#部署方式)
- [常见问题](#常见问题)
- [许可证](#许可证)

---

## 核心特性

- **四类视觉任务**：目标检测（detect）、实例分割（segment）、OBB 旋转框（obb）、Pose 关键点（pose）
- **全流程覆盖**：在线标注 → 数据集管理 → 模型训练 → 推理测试 → 模型剪枝/导出
- **AI 辅助标注**：SAM3 分割（点选/框选/文本提示）+ 现有模型自动标注
- **多算力后端**：NVIDIA GPU（CUDA 12.6）、华为昇腾 NPU（torch_npu）、CPU
- **实时监控**：TensorBoard 训练可视化 + 系统资源监控（GPU/CPU/内存/进程）
- **流媒体推理**：RTSP/RTMP/HTTP/摄像头实时检测，含报警区域、轨迹追踪、轨迹预测
- **多用户支持**：JWT 认证 + 用户权限管理
- **跨平台部署**：Windows、Linux、Docker（CPU/GPU 镜像）

---

## 功能介绍

平台以左侧边栏导航组织为 11 个一级功能模块，各模块通过单页应用（SPA）方式在前端切换，后端提供 RESTful API 支撑。

### 1. 在线标注

面向四类视觉任务的浏览器端标注工具，支持从系统数据集、本地 ZIP 上传、服务器目录三种方式导入图片。

| 能力 | 说明 |
|---|---|
| 标注类型 | 检测框、实例分割多边形、OBB 旋转框、Pose 关键点 |
| SAM3 AI 分割 | 配置 SAM3 权重后，支持点选、框选、文本提示进行实例分割，大幅提升标注效率 |
| AI 自动标注 | 调用系统中已上传的模型对图片批量推理，预填标注结果后人工修正 |
| 导入原标注 | 新建项目时勾选"导入原标注"，自动解析 ZIP 中的 images/labels 目录与 classes.txt |
| 项目合并 | 将相同类型、相同类别数量的标注项目合并，支持重名自动处理（改名/覆盖/跳过）|
| 导出 | 导出为系统数据集（含图片，可直接训练）或仅导出标签文件 |
| 快捷操作 | W/S、A/D 快捷键切换图片，鼠标滚轮缩放，辅助线、标注框 ID 显示 |

### 2. 数据集管理

YOLO 格式数据集的导入、验证、分割与管理。

| 能力 | 说明 |
|---|---|
| ZIP 上传 | 上传 YOLO 格式 ZIP，自动解压并验证目录结构，自动识别类别数量与图片数量 |
| 目录导入 | 从 `datasets_import/` 目录直接导入（非压缩），自动列出可选目录 |
| 结构验证 | 校验 classes.txt / yaml、images/labels 配对、类别一致性 |
| 比例分割 | 按训练集/验证集/测试集比例自动分割，支持两种分割模式 |
| 引用保护 | 删除数据集前校验是否被训练任务引用，被引用则禁止删除 |

数据集标准目录结构：
```
dataset/
├── classes.txt           # 类别名称（一行一个）
├── data.yaml             # 可选，无则由 classes.txt 自动生成
├── train/
│   ├── images/
│   └── labels/
├── val/
│   ├── images/
│   └── labels/
└── test/                 # 可选
    ├── images/
    └── labels/
```

### 3. 模型管理

预训练模型与训练产出模型的统一管理。

| 能力 | 说明 |
|---|---|
| 模型上传 | 上传 `.pt` 预训练模型或训练产出的模型 |
| 模型列表 | 查看所有模型，含类型、任务类型、来源（预训练/训练产出）|
| 模型剪枝 | 支持非结构化剪枝与自定义结构化剪枝（依赖 torch-pruning）|
| 模型导出 | 导出为 ONNX 等格式（依赖 onnx/onnxslim）|
| 引用保护 | 删除模型前校验是否被训练任务引用 |

### 4. 训练管理

基于 Ultralytics 的 YOLO 模型训练任务管理。

| 能力 | 说明 |
|---|---|
| 训练配置 | 选择数据集、预训练模型，配置批次大小、学习率、训练轮数、图像尺寸 |
| 硬件资源 | GPU 多卡选择、自动 GPU 分配、GPU 显存限制、矩形训练模式 |
| 算力后端 | NVIDIA GPU（CUDA）、华为昇腾 NPU（torch_npu）、CPU |
| 训练监控 | TensorBoard 实时可视化损失曲线与指标（端口 6006）|
| 任务管理 | 查看、暂停、取消训练任务，支持继续训练（断点恢复）|
| 训练日志 | 训练日志在线查看与下载 |
| 模型版本 | 支持 YOLOv8 / YOLO11 / YOLO26 训练（Ultralytics >= 8.3.237）|

### 5. 模型测试

模型推理与效果验证。

| 能力 | 说明 |
|---|---|
| 图像检测 | 上传图像，选择模型进行目标检测 |
| 视频检测 | 上传视频，选择模型进行逐帧检测 |
| 检测参数 | 置信度阈值、IoU 阈值、类别过滤 |
| 对比测试 | 选择两个同类型模型对同一数据检测并对比结果 |
| 结果下载 | 下载检测结果图像或视频 |

### 6. 图像处理

图像预处理、质量分析与数据增强。

| 能力 | 说明 |
|---|---|
| 图像预处理 | 调整大小、去噪、亮度/对比度调整、锐化 |
| 质量分析 | 上传图像进行质量评估 |
| 数据增强 | 倍数扩展数据集图片：水平/垂直翻转、旋转、添加噪声、亮度对比度变化、透视变换 |

### 7. 视频处理

视频分析与实时检测。

| 能力 | 说明 |
|---|---|
| 提取帧 | 按指定间隔从视频中提取帧，支持下载/预览/删除缓存 |
| 场景检测 | 视频场景变化检测 |
| 运动检测 | 视频运动目标检测 |
| 实时检测 | 流媒体实时目标检测，支持 RTSP/RTMP/HTTP/摄像头 |
| 报警功能 | 自定义报警区域绘制、报警项目配置、报警历史记录 |
| 轨迹功能 | 运动轨迹追踪、轨迹预测 |

### 8. 目标追踪

基于 Transformer + CBAM 注意力机制的多目标追踪算法。

> 注：此模块自 20250827 起暂时关闭，算法实现保留在 `app/nn/modules/`。

技术流程：
1. **输入处理** — 从视频帧中用 YOLO 模型检测目标
2. **特征提取** — 裁剪目标区域，经 CBAM 增强的 Transformer 编码器提取特征
3. **目标匹配** — 预测轨迹下一位置，交叉注意力计算检测与轨迹相似度，结合 IOU 与特征相似度匹配
4. **轨迹更新** — 更新匹配轨迹、创建新轨迹、管理未匹配轨迹
5. **结果可视化** — 绘制检测框/追踪框、显示目标 ID 与类别、绘制运动轨迹

### 9. 用户管理

多用户与权限管理（仅管理员可见）。

| 能力 | 说明 |
|---|---|
| 用户 CRUD | 创建、查看、编辑、删除用户 |
| 权限控制 | 管理员/普通用户角色区分 |
| 默认账号 | admin / admin@123（首次登录后请修改密码）|

### 10. 设置

系统配置管理，含 SAM3 模型权重配置、训练默认参数等。

### 11. 系统监控

实时监控服务器资源状态。

| 能力 | 说明 |
|---|---|
| GPU 监控 | NVIDIA GPU 利用率/显存/温度（依赖 nvitop）|
| CPU/内存 | 系统资源使用率（依赖 psutil）|
| 进程监控 | 训练/检测进程状态追踪 |
| 磁盘 | 存储空间使用情况 |

---

## 架构设计

平台采用前后端分离的分层架构，后端按 FastAPI 惯例分为路由层、业务层、数据层，前端为静态 HTML + jQuery 的 SPA 结构。

### 分层架构

```
┌─────────────────────────────────────────────────────────┐
│                     浏览器（前端 SPA）                      │
│  Tabler 1.4 UI + jQuery + Bootstrap Icons + Chart.js    │
│  index.html 单页入口 · 21 个 <template> 模板 · 29 个 JS 模块  │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP / RESTful API (JSON)
┌────────────────────────┴────────────────────────────────┐
│                      FastAPI 后端                         │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  API 路由层  │→ │   业务服务层   │→ │    数据访问层    │  │
│  │  endpoints/  │  │   services/    │  │    crud/        │  │
│  │  17 个路由   │  │  13 个服务     │  │   7 个 CRUD     │  │
│  └─────────────┘  └──────────────┘  └────────┬───────┘  │
│                                              │           │
│  core/config.py · patches/ · utils/ · nn/    │           │
└──────────────────────────────────────────────┼───────────┘
                                               │ SQLAlchemy 2.0
┌──────────────────────────────────────────────┼───────────┐
│                    数据存储                    │           │
│  PostgreSQL (7 表) · 文件系统 (datasets/models/ │           │
│  uploads/results/logs)                         │           │
└───────────────────────────────────────────────────────────┘
```

### 请求处理流程

```
浏览器点击菜单
  → main.js loadPage() 从 <template> 加载页面片段
  → 用户操作触发 JS 模块 (如 training-manager.js)
  → fetch() 调用 /api/xxx 接口
  → endpoints/xxx.py 路由处理（认证中间件 deps.py）
  → services/xxx_service.py 业务逻辑
  → crud/xxx.py 数据库操作
  → models/xxx.py ORM 模型 → PostgreSQL
  → 返回 JSON → JS 模块渲染 UI
```

### 关键设计

- **SPA 模板切换**：`index.html` 内嵌 21 个 `<template>` 标签，`main.js` 的 `loadPage()` 按 `data-page` 属性将模板内容注入 `#page-content`，无需后端模板引擎
- **异步任务处理**：训练与检测为长时间任务，通过 `process_monitor` 后台线程追踪进程状态，前端 `polling_manager.js` 轮询更新
- **TensorBoard 集成**：`tensorboard_service.py` 以子进程方式启动 TensorBoard（端口 6006），通过反向代理嵌入前端 iframe
- **多算力抽象**：`training_service.py` 根据设备类型选择 CUDA / NPU / CPU 后端，`ascend_service.py` 封装昇腾 NPU 交互
- **安全认证**：JWT 令牌（`python-jose`）+ bcrypt 密码哈希（`passlib`），`deps.py` 提供 `get_current_user` 依赖注入
- **PyTorch 兼容补丁**：`patches/torch_load_patch.py` 强制 `weights_only=False` 加载模型，兼容不同 torch 版本的 safe globals 差异

---

## 目录结构

```
TrainEye/
├── app/                            # 应用主代码
│   ├── api/                        # API 层
│   │   ├── api.py                  # 路由注册（聚合所有 endpoint）
│   │   ├── deps.py                 # 依赖注入（认证、数据库会话）
│   │   └── endpoints/              # 路由处理函数（17 个）
│   │       ├── annotation.py       #   在线标注
│   │       ├── auth.py             #   认证登录
│   │       ├── comparison.py       #   模型对比测试
│   │       ├── datasets.py         #   数据集管理
│   │       ├── detection.py        #   模型检测
│   │       ├── models.py           #   模型管理
│   │       ├── monitoring.py       #   系统监控
│   │       ├── opencv.py           #   图像处理
│   │       ├── sam3.py             #   SAM3 分割
│   │       ├── settings.py         #   系统设置
│   │       ├── streaming.py        #   流媒体
│   │       ├── sync_detection.py   #   同步检测
│   │       ├── tools.py            #   工具接口
│   │       ├── tracking.py         #   目标追踪
│   │       ├── training.py         #   训练管理
│   │       └── video.py            #   视频处理
│   ├── core/                       # 核心配置
│   │   └── config.py               #   应用配置（Pydantic Settings + .env）
│   ├── crud/                       # 数据库 CRUD 操作
│   │   ├── base.py                 #   基础 CRUD 泛型
│   │   ├── crud_annotation.py      #   标注项目 CRUD
│   │   ├── crud_dataset.py         #   数据集 CRUD
│   │   ├── crud_detection_task.py  #   检测任务 CRUD
│   │   ├── crud_model.py           #   模型 CRUD
│   │   ├── crud_training_task.py   #   训练任务 CRUD
│   │   └── user.py                 #   用户 CRUD
│   ├── db/                         # 数据库连接
│   │   ├── init_db.py              #   建表与初始化（含 admin 用户）
│   │   └── session.py              #   SQLAlchemy 引擎与会话
│   ├── models/                     # 数据库模型（SQLAlchemy ORM）
│   │   ├── annotation.py           #   标注项目
│   │   ├── dataset.py              #   数据集
│   │   ├── detection_task.py       #   检测任务
│   │   ├── model.py                #   模型
│   │   ├── training_task.py        #   训练任务
│   │   └── user.py                 #   用户
│   ├── nn/                         # 神经网络模块
│   │   └── modules/                #   追踪算法（Transformer + CBAM）
│   ├── patches/                    # 环境兼容补丁
│   │   └── torch_load_patch.py     #   torch 加载补丁（weights_only=False）
│   ├── schemas/                    # Pydantic 请求/响应模式
│   │   ├── annotation.py
│   │   ├── dataset.py
│   │   ├── detection_task.py
│   │   ├── model.py
│   │   ├── training_task.py
│   │   └── user.py
│   ├── services/                   # 业务逻辑层（13 个服务）
│   │   ├── annotation_service.py   #   标注服务
│   │   ├── ascend_service.py       #   华为昇腾 NPU 服务
│   │   ├── dataset_service.py      #   数据集服务
│   │   ├── detection_service.py    #   检测服务
│   │   ├── model_service.py        #   模型服务（含剪枝、导出）
│   │   ├── monitoring_service.py   #   系统监控服务
│   │   ├── opencv_service.py       #   图像处理服务
│   │   ├── process_monitor.py      #   进程监控服务
│   │   ├── stream_service.py       #   流媒体服务
│   │   ├── tensorboard_service.py  #   TensorBoard 服务
│   │   ├── tracking_service.py     #   目标追踪服务
│   │   ├── training_service.py     #   训练服务（核心）
│   │   └── upload_service.py       #   上传与清理服务
│   ├── static/                     # 前端静态文件
│   │   ├── css/                    #   样式（style/monitoring/annotation/alert）
│   │   ├── js/                     #   JS 模块（29 个）
│   │   ├── libs/                   #   第三方库（tabler/jquery/chart/bootstrap-icons）
│   │   ├── uploads/                #   上传临时存储
│   │   ├── datasets/               #   数据集存储
│   │   ├── models/                 #   模型与训练产物存储
│   │   └── results/                #   检测结果存储
│   ├── templates/                  # 页面模板片段
│   ├── utils/                      # 通用工具函数
│   └── main.py                     # FastAPI 应用入口
├── logs/                           # 运行日志
│   └── tensorboard/                #   TensorBoard 训练日志
├── datasets_import/                # 数据集导入目录（目录导入方式的数据源）
├── models/                         # 预训练模型（yolov8n.pt / yolo11n.pt）
├── tools/                          # 运维脚本（26 个，密码重置/数据修复/模型注册等）
├── tests/                          # 测试
├── .env                            # 环境变量配置
├── config.yaml                     # 配置文件
├── docker-compose.yml              # Docker Compose（CPU）
├── docker-compose-gpu.yml          # Docker Compose（GPU）
├── Dockerfile                      # Docker 镜像（CPU）
├── Dockerfile.gpu                  # Docker 镜像（GPU）
├── requirements.txt                # Python 依赖
├── run.py                          # 启动脚本（常规启动，保留数据）
├── start.py                        # 启动脚本（初始化启动，会重置数据库）
├── setup_venv.py                   # 虚拟环境创建脚本
├── setup_venv.sh                   # Linux/macOS 激活脚本
├── 启动.bat                         # Windows 一键启动
└── README.md                       # 项目说明
```

---

## 技术栈

### 后端

| 分类 | 技术 | 说明 |
|---|---|---|
| Web 框架 | FastAPI + Uvicorn | 高性能异步 Web 框架 |
| ORM | SQLAlchemy 2.0 | 数据库 ORM |
| 数据库 | PostgreSQL 12+ | 关系型数据存储 |
| 数据验证 | Pydantic 2.0 + pydantic-settings | 请求/响应模式与配置管理 |
| 认证 | python-jose (JWT) + passlib (bcrypt) | 令牌认证与密码哈希 |
| AI 引擎 | Ultralytics >= 8.3.237 | YOLOv8/11/26 + SAM3 |
| 深度学习 | PyTorch 2.6.0 (CUDA 12.6) | GPU 训练后端 |
| 模型剪枝 | torch-pruning >= 1.6.1 | 结构化/非结构化剪枝 |
| 模型导出 | onnx + onnxslim | ONNX 格式导出与优化 |
| 训练监控 | TensorBoard >= 2.20.0 | 训练指标可视化 |
| GPU 监控 | nvitop + nvidia-ml-py | NVIDIA GPU 状态监控 |
| 系统监控 | psutil | CPU/内存/磁盘监控 |
| 昇腾 NPU | torch_npu + acl | 华为昇腾算力支持（仅 Linux）|
| 图像处理 | OpenCV (opencv-python) | 图像预处理与增强 |
| SAM3 依赖 | timm >= 1.0.24 | SAM3 模型依赖 |

### 前端

| 分类 | 技术 | 说明 |
|---|---|---|
| UI 框架 | Tabler 1.4（基于 Bootstrap 5.3.7）| 管理后台 UI 设计系统 |
| DOM 操作 | jQuery | AJAX 与 DOM 交互 |
| 图标 | Bootstrap Icons | 矢量图标库 |
| 图表 | Chart.js | 数据可视化 |
| 架构 | 静态 HTML + `<template>` SPA | 无构建工具，无前端框架 |

---

## 快速开始

### 环境要求

- **Python** 3.12
- **PostgreSQL** 12+
- **PyTorch** 2.6.0 + CUDA 12.6（GPU 环境）或 CPU 版本
- **操作系统**：Windows 10/11、Linux（Ubuntu 18.04+）、macOS

### 三步启动（手动）

1. **准备数据库** — 启动 PostgreSQL，创建数据库 `yolov8_platform`，用户 `postgres`，密码 `postgres`

2. **安装依赖** —
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate        # Linux/macOS
   # venv\Scripts\activate         # Windows
   pip install -r requirements.txt
   # GPU 环境单独安装 torch（参考 PyTorch 官网）
   # pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126
   ```

3. **启动服务** —
   ```bash
   python run.py
   ```
   浏览器访问 http://localhost:8000 ，使用 `admin / admin@123` 登录。

> `run.py` 为常规启动（保留数据）；`start.py` 为初始化启动（**会重置数据库**，谨慎使用）。

### 配置文件

数据库等配置通过 `.env` 文件管理：

```env
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=yolov8_platform
```

---

## 部署方式

### Docker 部署

```bash
# CPU 版本
docker-compose up -d

# GPU 版本（需先安装 NVIDIA Container Toolkit）
docker-compose -f docker-compose-gpu.yml up -d
```

部署后访问：
- Web 界面：http://localhost:8000
- TensorBoard：http://localhost:6006

### Windows 一键启动

管理员权限运行 `启动.bat`，脚本自动创建虚拟环境、安装依赖、启动服务。

详细 Docker 部署参见 `DOCKER_DEPLOYMENT.md`，GPU 配置参见 `GPU_SETUP.md`。

---

## 常见问题

<details>
<summary>已安装 CUDA 但新建训练任务无法识别 GPU</summary>

检查是否使用项目的虚拟环境，Python / CUDA / torch 版本是否适配。建议按 CUDA 版本找适配的 torch 版本，再按 torch 版本选择 Python。
</details>

<details>
<summary>有其他平台标注了一半的数据，想继续标注</summary>

标注格式仅支持 txt 格式，须严格遵循最新标准（如 OBB 旋转框仅支持 4 点 8 数值）。新建 `images`、`labels` 目录和 `classes.txt`（一行一个类别，顺序与已标注一致），压缩成 ZIP 上传在线标注，勾选【导入原标注】。导入后检查类别顺序是否正确。
</details>

<details>
<summary>torch 相关依赖安装失败</summary>

访问 [PyTorch 官网](https://pytorch.org/get-started/locally/) 选择对应 CUDA 版本的安装命令。手动下载地址：https://download.pytorch.org/whl/cu126 （cu126 代表 CUDA 12.6）。whl 文件名中 cp312 代表 Python 3.12。CPU 环境无需 CUDA 相关安装。
</details>

<details>
<summary>TensorBoard 无法生成训练日志文件</summary>

确保 Ultralytics 版本 >= 8.3.191，并手动启用 TensorBoard：`yolo settings tensorboard=True`。
</details>

---

## 许可证

本项目采用 **AGPL-3.0** 协议，详情见 [LICENSE](LICENSE)。

训练与推理功能依赖 [Ultralytics](https://github.com/ultralytics/ultralytics)（AGPL-3.0），使用本项目产生的商业纠纷或侵权行为与本项目开发者无关，请自行承担法律风险，并遵循 Ultralytics 的开源协议。
