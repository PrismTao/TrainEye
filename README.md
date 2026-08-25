# TrainEye — YOLO 视觉模型训练平台

基于 Web 的 YOLO 视觉模型全流程管理平台，覆盖**在线标注 → 数据集管理 → 负样本合成 → 模型训练 → 迭代优化 → 推理测试 → 模型剪枝/导出/分析**的一站式闭环。支持目标检测、实例分割、OBB 旋转框、Pose 关键点四类视觉任务，兼容 NVIDIA GPU、华为昇腾 NPU 与 CPU 三种算力后端。

> 本项目由 [Myolotrain](https://gitee.com/rock_kim/Myolotrain)（AGPL-3.0）演进，训练与推理引擎基于 [Ultralytics](https://github.com/ultralytics/ultralytics)（AGPL-3.0）。感谢 Myolotrain 原作者与 Ultralytics 团队的开源贡献。

### ⚠️ AGPL-3.0 合规提示

本项目为 AGPL-3.0 衍生作品。如您通过网络（含 Web 服务、API 接口）部署和访问本平台，根据 AGPL-3.0 第 13 条，您必须向通过网络与本项目交互的用户提供完整的对应源代码。源代码可通过本仓库获取。

**修改声明**：本仓库中标注有 `Modified by 刘涛 on 2026-xx-xx` 的文件为本次演进中修改或新增的文件，其余文件版权归各自上游项目作者所有。

---

## 目录

- [核心特性](#核心特性)
- [功能模块](#功能模块)
- [数据目录与配置](#数据目录与配置)
- [架构设计](#架构设计)
- [API 速查](#api-速查)
- [目录结构](#目录结构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [部署方式](#部署方式)
- [前端状态说明](#前端状态说明)
- [常见问题](#常见问题)
- [许可证](#许可证)

---

## 核心特性

- **四类视觉任务**：目标检测（detect）、实例分割（segment）、OBB 旋转框（obb）、Pose 关键点（pose）
- **AI 辅助标注**：SAM3 点选/框选/文本提示分割 + 已有模型自动标注 + **SAM3 文本批量预标注**（零训练模型即可冷启动）
- **负样本合成**：以人工修正的分割 polygon 为掩膜，用 **LaMa 图像修复**抹除目标，合成同分布背景图，按 Ultralytics 建议的 0–10% 比例掺入训练集降低误检；支持预览、生成、掺入、精确撤销全链路
- **迭代训练**：基于已完成任务一键迭代，加载父任务 `best.pt` 重训（参数可自由调整），子任务经 `parent_task_id` 形成迭代链
- **训练可视化**：实时 mAP/Loss/precision/recall 曲线、训练产物图、**多代曲线叠加对比**、迭代谱系、训练解读建议
- **多算力后端**：NVIDIA GPU（CUDA）、华为昇腾 NPU（torch_npu）、CPU
- **可搬迁数据目录**：所有用户数据落在 `.env` 单个 `base_dir` 决定的 `output/` 根下，数据库只存相对路径，换机换盘改一行
- **模型缓存**：LRU 缓存管理器，模型只加载一次，淘汰时自动释放 GPU 显存
- **SSE 流式检测**：RTSP/RTMP/HTTP/摄像头实时检测，长连接零重复加载模型
- **算法插件化**：`AlgorithmBase` + `AlgorithmRegistry` 注册表，追踪/计数算法在推理界面可选可扩展
- **模型工程化**：剪枝（结构化/非结构化）、ONNX 导出 + onnxslim 压缩、参数量/FLOPs/瓶颈层分析
- **多用户与审计**：JWT 认证（含滑动续期）+ RBAC 角色控制 + 操作审计日志
- **跨平台部署**：Windows、Linux、Docker（CPU/GPU 镜像）

---

## 功能模块

平台以左侧边栏组织为 11 个一级模块，前端 SPA 切换，后端提供 RESTful API + SSE。

### 1. 在线标注

面向四类视觉任务的浏览器端标注工具，支持从系统数据集、本地 ZIP 上传、本地文件夹上传、服务器目录四种方式导入图片。

| 能力 | 说明 |
|---|---|
| 标注类型 | 检测框、实例分割多边形、OBB 旋转框（4 点 8 数值）、Pose 关键点（按类别配置关键点） |
| 选取模式 | 独立的"选取"模式，可点选已有标注、拖动整体、拖动单个顶点微调，与绘制模式互不干扰 |
| SAM3 AI 分割 | 配置 SAM3 权重后，支持点选、框选、文本提示三种交互方式的实例分割 |
| AI 自动标注 | 调用系统已有模型对单张图片推理预填标注（可设置置信度/IoU/是否覆盖），人工修正 |
| 批量预标注 | 对分割项目批量跑 SAM3 文本提示（如 `helmet, hard hat → class 0`），支持 `imgsz` 与 **FP16 半精度**、设备选择；后台异步执行 + 进度轮询，重复启动返回 409 |
| 导入原标注 | 新建项目时勾选，自动解析 ZIP 中的 `images`/`labels` 目录与 `classes.txt` |
| 数据扩充 | 向已有项目追加上传新图片（expand-data） |
| 项目合并 | 合并相同类型、相同类别的标注项目，重名处理支持改名/覆盖/跳过 |
| 负样本生成 | 项目内直接生成负样本数据集（详见下节） |
| 导出 | 导出为系统数据集（可直接训练）或 ZIP（可选是否含图片、是否按比例分割、是否包含空标注负样本） |
| 快捷操作 | 快捷键切图、滚轮缩放、辅助线、标注 ID 显示、批量标记完成 |

> **数据飞轮**：SAM3 文本批量让"零模型"冷启动 —— 用 1 行文本提示批量预标注 500–1000 张 → 训练 v1 → 用 v1 自动标注更多新图 → 飞轮转起来。

### 2. 负样本数据集

Ultralytics 官方建议训练集包含 0–10% 的**背景图**（无目标对象、标签为空）以降低误检（FP）。本模块不要求你另外去拍背景图，而是从**已标注的正样本**中合成：把人工修正过的分割 polygon 当作掩膜，用 LaMa 图像修复把目标"擦掉"，得到与训练分布完全同源（同相机、同场景、同光照）的硬负样本。

> 掩膜来源是**人工确认的 polygon**，不调用 SAM3 —— SAM3 只在上游标注阶段帮你产出 polygon。

| 能力 | 说明 |
|---|---|
| LaMa 配置 | 设置页配置 `big-lama.pt` 权重路径、默认膨胀核、默认设备；提供可用性自检接口，未配置时前端入口置灰 |
| 单图预览 | 生成前先对单张图预览掩膜 + 修复结果（base64 返回，全程内存不落盘），作为质量闸门 |
| 批量生成 | 选择要抹除的类别、命名输出数据集，后台异步生成；支持 `limit` 小批量试跑（建议先跑 5–20 张）、重名 409 后确认覆盖 |
| 抹除模式 | `full`（完全抹除 → 纯负样本，标签为空文件）/ `partial`（仅抹除选中类别 → 保留其余类别标注及坐标） |
| 掩膜膨胀 | `dilate_kernel_size`（默认 15，范围 1–99），`≤1` 表示不膨胀 |
| 设备选择 | `auto` / `cpu` / `cuda:N`，白名单校验，不可用时自动降级而非报错 |
| 进度追踪 | `status/total/done/failed/skipped/current_image/device/elapsed_seconds` + 服务端计算 `eta_seconds` |
| 掺入训练集 | 将负样本数据集掺入目标数据集的 **train** 分割（原地追加，不复制整份数据集）；可指定数量，按文件名顺序保证可复现 |
| 比例护栏 | 前端实时比例条 + 建议上限提示，服务端超过 10% 给出警告（仅警告不阻断）；被训练任务引用时额外提示可比性风险 |
| 掺入台账 | `negative_blends` 表记录每次掺入的精确文件清单，源数据集删除后仍可溯源 |
| 精确撤销 | 两步式撤销：`dry_run` 返回删除计划（tracked / stray / missing 三类），确认后真正删除并重算分割计数，台账保留审计痕迹 |
| 安全约束 | 负样本数据集禁止参与"比例分割"；已掺入的数据集再做分割时给出警告；同名文件只跳过不覆盖；外部引用型数据集禁止掺入 |

生成的负样本文件统一带 `_neg` 后缀（`a.png` → `a_neg.png` + `a_neg.txt`），便于识别与回收。

> `full` 模式产出的 `dataset.yaml` 只写 `train:`，不写 `val:` —— 纯空标签验证集会让 mAP 恒为 0，因此该数据集**不可单独训练**，只能掺入正样本数据集。

### 3. 数据集管理

| 能力 | 说明 |
|---|---|
| ZIP 上传 | 上传 YOLO 格式 ZIP，自动解压校验目录结构，识别类别数与图片数 |
| 目录导入 | 从 `output/datasets_import/` 直接引用导入（不复制文件），自动列出可选目录 |
| 结构验证 | 校验 `classes.txt` / `yaml`、`images`/`labels` 配对、类别一致性 |
| 比例分割 | 按 train/val/test 比例自动分割（负样本数据集除外） |
| 负样本标记 | `is_negative` 字段区分负样本素材数据集，列表可辨识，行为受限 |
| 引用保护 | 删除前校验是否被训练任务引用，被引用则禁止删除 |

数据集标准目录结构：

```
dataset/
├── classes.txt           # 类别名称（一行一个）
├── dataset.yaml          # 可选，无则由 classes.txt 自动生成
├── train/{images,labels}/
├── val/{images,labels}/
└── test/{images,labels}/   # 可选
```

### 4. 模型管理

| 能力 | 说明 |
|---|---|
| 模型上传 | 上传 `.pt` 预训练模型或训练产出模型 |
| 模型列表 | 类型、任务类型、来源（预训练 / 训练产出）统一视图 |
| 模型剪枝 | 非结构化剪枝（L1 / 随机 / 幅度）与结构化剪枝（torch-pruning） |
| 模型导出 | 导出 ONNX，集成 onnxslim 自动压缩并返回压缩率 |
| 模型分析 | 参数量、FLOPs（thop）、瓶颈层 Top-3、参数分布、内存预估、模型结构树可视化 |
| 引用保护 | 删除前校验是否被训练/检测任务引用 |

### 5. 训练管理

| 能力 | 说明 |
|---|---|
| 训练配置 | 数据集、预训练模型、批次大小、学习率、训练轮数、图像尺寸、矩形训练 |
| 硬件资源 | GPU 多卡选择 / 自动分配 / 显存限制、昇腾 NPU 卡与显存、CPU 核数 |
| 算力后端 | NVIDIA GPU（CUDA）、华为昇腾 NPU（torch_npu）、CPU |
| 权重解析优先级 | `base_weights`（迭代训练）> `model_id`（指定模型）> 按 `model_type` 回落到 `models/` 目录，缺失时自动下载并置 `downloading_model` 状态 |
| 迭代训练 | 已完成任务一键迭代：加载父任务 `best.pt` **重训**（非 resume，参数可改），`parent_task_id` + `iteration` 形成迭代链 |
| 指标可视化 | mAP50 / mAP50-95 / precision / recall / box_loss / cls_loss / dfl_loss 实时曲线，表头驱动解析 `results.csv`，自动识别分割任务 `(M)` 列与检测任务 `(B)` 列 |
| 训练产物图 | `results.png`、`confusion_matrix.png`、`val_batch{0,1,2}_pred.jpg`、`results.csv`（白名单 + 路径穿越防护） |
| 多代对比 | 总页面叠加多轮迭代的 mAP/Loss 曲线，轮次列表含训练耗时/单轮耗时，点击进入单轮详情 |
| 迭代谱系 | 各代 mAP 柱状图 + 参数差异表 + 最优轮次高亮 |
| 训练解读 | 自动分析 Loss 下降幅度、mAP 提升幅度、收敛趋势并给出优化建议；指标含义悬浮提示 |
| 并发控制 | 全局同一时间仅允许一个训练任务运行，冲突时提示运行中任务名与开始时间 |
| 任务管理 | 启动 / 停止 / 继续训练（断点恢复）/ 删除（运行中禁止删除） |
| 日志与监控 | 训练日志在线查看与下载、打开日志目录、TensorBoard 嵌入（端口 6006，可重启） |
| 产物交付 | 下载 `best.pt` / `last.pt`，或一键上传至模型管理成为可复用模型 |
| 模型版本 | 支持 YOLOv8 / YOLO11 / YOLO26（Ultralytics >= 8.3.237） |

### 6. 模型测试

| 能力 | 说明 |
|---|---|
| 图像检测 | 上传单图/多图，选择模型推理 |
| 视频检测 | 上传视频后台逐帧检测，支持算法后处理 |
| SSE 流式检测 | RTSP/RTMP/HTTP/摄像头实时检测，Server-Sent Events 长连接，模型只加载一次，内存直接编码 base64 零临时文件 |
| 检测参数 | 置信度阈值、IoU 阈值、类别过滤 |
| 算法选择 | 可选追踪/计数算法，算法参数动态传参 |
| 对比测试 | 两个同类型模型并行检测并对比（IoU 重叠率、耗时差异、批量文件） |
| 结果下载 | 下载检测结果图像或视频 |

### 7. 图像处理

| 能力 | 说明 |
|---|---|
| 图像预处理 | 调整大小、去噪、亮度/对比度、锐化 |
| 质量分析 | 模糊检测、过曝/欠曝检测 |
| 数据增强 | 倍数扩展：水平/垂直翻转、旋转、噪声、亮度对比度、透视变换 |
| 高级增强 | CutMix（裁剪混合）、MixUp（图像叠加）、Mosaic（四图拼接），标签自动合并 |

### 8. 视频处理

| 能力 | 说明 |
|---|---|
| 提取帧 | 按间隔抽帧，支持下载/预览/清理缓存 |
| 场景检测 | 视频场景变化检测 |
| 运动检测 | 运动目标检测 |
| 实时检测 | SSE 流式实时检测（RTSP/RTMP/HTTP/摄像头） |
| 报警功能 | 自定义报警区域绘制、报警项目配置、报警历史 |
| 轨迹功能 | 运动轨迹追踪与轨迹预测 |

### 9. 目标追踪

基于 Transformer + CBAM 注意力机制的多目标追踪算法，通过算法注册表集成到推理流程：

1. **输入处理** — YOLO 模型检测视频帧中的目标
2. **特征提取** — 裁剪目标区域，经 CBAM 增强的 Transformer 编码器提取特征
3. **目标匹配** — 预测轨迹下一位置，交叉注意力计算检测与轨迹相似度，结合 IoU 与特征相似度匹配
4. **轨迹更新** — 更新匹配轨迹、创建新轨迹、管理未匹配轨迹
5. **结果可视化** — 绘制检测框/追踪框、目标 ID 与类别、运动轨迹

### 10. 用户管理与设置

| 能力 | 说明 |
|---|---|
| 用户 CRUD | 创建、查看、编辑、删除用户（仅管理员） |
| 权限控制 | 管理员 / 普通用户角色区分（RBAC） |
| 操作审计 | 审计中间件记录操作行为，审计日志查询（仅管理员） |
| 密码安全 | pbkdf2_sha256 哈希存储，首次登录强制改密 |
| 会话续期 | JWT 令牌 30 分钟有效期，剩余不足 5 分钟自动滑动续期，续期后吊销旧 token 防复用（过期 24h 内仍可续期） |
| 系统设置 | SAM3 权重与推理参数（`imgsz` / 半精度）、LaMa 权重与默认参数、训练默认参数 |
| 默认账号 | `admin / admin@123`（首次登录后请立即修改） |

### 11. 系统监控

| 能力 | 说明 |
|---|---|
| GPU 监控 | NVIDIA GPU 利用率 / 显存 / 温度（nvitop） |
| CPU / 内存 | 系统资源使用率（psutil） |
| 进程监控 | 训练 / 检测进程状态追踪 |
| 磁盘 | 存储空间使用情况 |

---

## 数据目录与配置

平台将**源码静态资源**与**用户数据**彻底分离：

- `app/static/` — 只放随代码走的 css / js / html / 字体，通过 `/static` 挂载
- `output/` — 所有用户数据（数据集、模型权重、标注图、检测结果、日志…），位置由 `.env` 的 **`base_dir`** 决定

路径公式：**`完整路径 = base_dir + "output" + 相对路径`**

`base_dir` 指向数据宿主目录，**不含 `output` 这一层**（`output` 由代码固定拼接）。未设置时回落到项目根，数据落在 `<项目根>/output/`。数据库中**只存相对路径**，因此换机器、换盘符、换容器挂载点，只需改 `.env` 一行，无需改任何数据。

```
output/                          # 根 = <base_dir>/output
├── datasets/                    # 系统数据集
├── models/                      # 模型与训练产物（权重）
├── results/                     # 检测结果图/视频
├── uploads/                     # 上传临时存储
├── annotations/                 # 在线标注项目图片
├── export/                      # 导出包
├── datasets_import/             # 数据集目录导入源
├── logs/tensorboard/            # TensorBoard 训练日志
├── temp/                        # 临时文件
├── advanced_augmentations/      # 高级增强产物
├── augmented_datasets/          # 数据增强后的数据集
├── processed_images/            # 图像处理产物
├── processed_videos/            # 视频处理产物
├── video_datasets/              # 视频数据集
└── video_frames/                # 视频抽帧产物
```

### `.env` 配置

```env
# PostgreSQL
SECRET_KEY=<your-jwt-secret>
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<your-password>
POSTGRES_DB=train_eye_dev

# 数据宿主目录（不含 output 这一层，output 由代码固定拼接）
# 不设置时回退到项目根，数据落在 <项目根>/output/
base_dir=D:\PythonProjects\TrainEye     # Windows -> ...\TrainEye\output\
# base_dir=/var/lib/traineye            # Linux   -> /var/lib/traineye/output/
# base_dir=/data                        # 容器卷   -> /data/output/
```

### 静态资源暴露边界（安全）

`/output` 前缀下**只挂载浏览器确实需要直读的 6 个子目录**：`datasets`、`annotations`、`results`、`processed_images`、`processed_videos`、`video_frames`。

**绝不挂载 `output` 根**，且 `models`、`logs`、`temp`、`export`、`uploads`、`datasets_import` 一律不暴露 —— 该挂载不经过 JWT 校验，而其余 API 全部要求 JWT；挂根等于凭空开一个无鉴权文件服务器，会让 `models/*.pt` 权重、`logs/tensorboard/*/train_script.py` 生成脚本、`export/*.zip` 导出包全部可被匿名下载。这些内容确需下载时走带鉴权的 API 路由。

### 老版本数据迁移

历史版本把用户数据放在 `app/static/{datasets,models,uploads,results,...}` 与项目根的 `logs/`、`datasets_import/`。升级后用 `tools/migrate_to_output_dir.py` 迁移：

```bash
python tools/migrate_to_output_dir.py                         # 默认 dry-run，只打印清单
python tools/migrate_to_output_dir.py --phase preflight       # 仅环境自检
python tools/migrate_to_output_dir.py --execute --report migrate_report.json
```

脚本分 5 个阶段：`preflight`（端口探测确认应用已停 / 同盘判断 / 文件量清点）→ `backup`（`pg_dump` 到 `backups/`）→ `move`（15 个数据目录搬迁，同名目录递归合并，同名文件绝不覆盖）→ `db`（9 个标量路径列 + 3 个 JSON 列绝对路径改写为相对，绕过 ORM 直接 SQL）→ `verify`（旧位置零残留 + 全库无绝对路径 + 抽样验证文件真实存在）。

迁移**幂等**（判定条件为"值是否绝对路径"），中断可直接重跑；先搬文件后改库；**必须在应用停止时执行**（Windows 无法重命名占用中的文件，且 move 与 db 之间存在应用不可用窗口）。回滚：用 `backup` 阶段的 `pg_dump` 恢复数据库，文件按报告中记录的 `src -> dst` 对搬回。

---

## 架构设计

前后端分离的分层架构，后端按 FastAPI 惯例分为路由层、业务层、数据层。

```
┌─────────────────────────────────────────────────────────────┐
│                       浏览器（前端 SPA）                       │
│   Tabler UI + Bootstrap 5 + Chart.js + 原生 JavaScript        │
│   index.html 单页入口 · 23 个 <template> 模板 · 35 个 JS 模块    │
└──────────────────────────┬──────────────────────────────────┘
                           │ RESTful API (JSON) + SSE
┌──────────────────────────┴──────────────────────────────────┐
│                        FastAPI 后端                           │
│   ┌────────────┐   ┌─────────────┐   ┌──────────────┐       │
│   │  API 路由层  │──▶│   业务服务层   │──▶│   数据访问层   │       │
│   │ endpoints/  │   │  services/   │   │    crud/     │       │
│   │  20 个路由   │   │  21 个服务    │   │   8 个 CRUD   │       │
│   └────────────┘   └─────────────┘   └──────┬───────┘       │
│   core/config.py · core/paths.py · audit_middleware.py       │
│   patches/ · utils/ · nn/ · model_cache · algorithm_registry │
└──────────────────────────────────────────────┼──────────────┘
                                               │ SQLAlchemy 2.0
┌──────────────────────────────────────────────┼──────────────┐
│                        数据存储                 │             │
│   PostgreSQL（11 表，路径列存相对路径）           │             │
│   文件系统：<base_dir>/output/（15 个数据目录）    │             │
└──────────────────────────────────────────────────────────────┘
```

### 请求处理流程

```
浏览器点击菜单
  → main.js loadPage() 从 <template> 加载页面片段
  → JS 模块（如 training-manager.js）触发操作
  → authenticatedFetch() 调 /api/xxx（自动携带 JWT，必要时滑动续期）
  → endpoints/xxx.py 路由（全局认证依赖 + 审计中间件）
  → services/xxx_service.py 业务逻辑
  → crud/xxx.py 数据库操作
  → models/xxx.py ORM（RelPathType 自动做相对↔绝对路径转换）→ PostgreSQL
  → 返回 JSON → JS 模块渲染 UI
```

### 关键设计

- **路径单一真相源**：`app/core/paths.py` 集中维护 16 个 `REL_*` 相对目录常量（属于**数据契约**，改名需配套数据迁移）、`base_dir` 解析、`ensure_dirs()` 启动建目录、`to_url()` 生成 `/output/...` URL。它刻意不 import `app.core.config` 以避免循环依赖（config 依赖 paths）。
- **路径存储非对称**：`app/db/types.py` 的 `RelPathType(TypeDecorator)` 在 SQL 边界统一转换 —— 写入走 `relativize()` 存相对 POSIX 路径（幂等，重复写不会二次截断），读出走 `join_fast()` 纯字符串拼接返回绝对路径 `str`（刻意不用 `resolve()`，避免每行一次系统调用）。因此 `psql` 里看到的是相对路径，应用日志里是绝对路径，60+ 处 `Path(obj.path)` 读取点零改动。
  - 注意：这些列**不可做 LIKE / 前缀匹配**（绑定参数会被相对化）；JSON 列内嵌的路径不在覆盖范围，需显式解析。
  - `image_annotations.image_path` 刻意保持普通 `String` —— 它存的是裸文件名，与 `base_dir` 无关。
- **异步任务**：训练/检测/批量预标注/负样本生成均为长任务。训练走子进程 + `process_monitor` 后台线程追踪；批量预标注与负样本生成走 `BackgroundTasks` + 模块级内存进度字典（按 project_id 键控，重启即清），前端轮询进度。
- **迭代训练**：`iterate_training` 基于父任务 `best.pt` 创建子任务重训（`base_weights` 列注入起始权重），`get_lineage` 构建线性迭代链，`/compare` 返回各代完整指标数组供多代曲线叠加。
- **指标解析**：`get_training_metrics` 表头驱动解析 `results.csv`，分割任务优先 `(M)` 列、检测任务用 `(B)` 列；`get_training_artifact_path` 白名单 + 路径穿越防护提供产物图访问。
- **模型缓存**：`model_cache.py` 线程安全 LRU 缓存（最多 3 个模型），淘汰时 `del model` + `torch.cuda.empty_cache()` 释放显存，只读推理路径统一走缓存。LaMa 模型另有独立缓存（键为 `model_path|device`），避免每张图重载约 200MB 权重。
- **SSE 流式检测**：`/stream-detect` 使用 Server-Sent Events，模型从缓存加载一次，内存直接 base64 编码返回，零临时文件。
- **算法注册表**：`algorithm_registry.py` 的 `AlgorithmBase` 抽象基类 + `AlgorithmRegistry` 单例，算法注册后在推理界面可选，支持 `**kwargs` 传算法特定参数。
- **负样本掺入台账**：`negative_blends` 表存每次掺入的**精确文件清单**（`file_list` JSON），撤销时按清单删除而非靠 `_neg` 后缀猜测；同 (target, negative) 对存在 active 记录时返回 409 保证幂等。
- **安全认证**：JWT（python-jose）+ pbkdf2_sha256（passlib），全局认证依赖注入（除 `/auth` 外全部路由强制认证），审计中间件记录操作；`/auth/refresh` 实现滑动续期并吊销旧 token。
- **多算力抽象**：`training_service.py` 按设备类型选择 CUDA / NPU / CPU 后端，`ascend_service.py` 封装昇腾 NPU 交互。
- **PyTorch 兼容补丁**：`patches/torch_load_patch.py` 强制 `weights_only=False` 加载模型，兼容不同 torch 版本的 safe globals 差异（含 torch < 2.4 无 `add_safe_globals` 的降级处理）。

---

## API 速查

全部业务接口以 `/api` 为前缀，除 `/api/auth/*` 外均要求 JWT。审计日志路由额外要求管理员。

### 在线标注（`/api/annotation`）

| 接口 | 说明 |
|---|---|
| `POST /projects/` · `POST /projects/from-directory` · `POST /projects/upload` · `POST /projects/upload-folder` | 四种建项方式：参数建项 / 服务器目录 / ZIP 上传 / 本地文件夹 |
| `GET /projects/` · `GET|PUT|DELETE /projects/{id}` | 项目 CRUD |
| `GET /projects/{id}/stats` · `POST /projects/{id}/scan` | 项目统计 / 扫描目录图片 |
| `GET /projects/{id}/images` · `GET|PUT|DELETE /images/{image_id}` | 图片列表与单图标注读写 |
| `GET /projects/{id}/images/{image_id}/file` | 图片文件流 |
| `POST /images/{image_id}/auto-annotate` | AI 自动标注（model_id / confidence / iou / overwrite） |
| `POST /projects/{id}/batch-pre-annotate` | 启动批量预标注（`mode`、`sam3_text_mapping`、`sam3_imgsz`、`sam3_half_precision`、`device`），重复启动 409 |
| `GET /projects/{id}/batch-pre-annotate-progress` | 查询批量进度（status/total/done/failed/current_image/device/failed_reasons） |
| `POST /projects/{id}/mark-all-completed` · `POST /projects/{id}/expand-data` · `POST /merge-projects` | 批量标记完成 / 追加数据 / 项目合并 |
| `POST /projects/{id}/export` · `POST /projects/{id}/export-to-dataset` | 导出 ZIP（含 `include_negatives`）/ 导出为系统数据集 |
| `GET /browse-directories` · `GET /scan-directory-images` | 服务器目录浏览与图片扫描 |

### 负样本（`/api/negative-sample`）

| 接口 | 说明 |
|---|---|
| `GET|POST /config` · `GET /check` | LaMa 配置读写（`model_path` / `dilate_kernel_size` / `device`）与可用性自检 |
| `POST /preview` | 单图预览（`image_id` / `class_ids` / `dilate_kernel_size` / `device`），返回 base64 掩膜与结果，不落盘 |
| `POST /projects/{id}/generate-negatives` | 启动批量生成（`class_ids` / `dataset_name` / `erase_mode` / `dilate_kernel_size` / `device` / `limit` / `overwrite`） |
| `GET /projects/{id}/generate-negatives-progress` | 生成进度（含 `eta_seconds`） |
| `POST /blend` | 掺入目标数据集 train 分割（`target_dataset_id` / `negative_dataset_id` / `count`） |
| `GET /blends?target_dataset_id=` | 掺入台账列表 |
| `POST /blend/{blend_id}/revert` | 撤销掺入（`dry_run=true` 返回计划，`false` 真实删除） |

### 训练（`/api/training`）

| 接口 | 说明 |
|---|---|
| `POST /` · `POST /{id}/start` · `POST /{id}/resume` · `POST /{id}/stop` · `DELETE /{id}` | 任务生命周期 |
| `GET /` · `GET /{id}` | 任务列表 / 详情 |
| `GET /{id}/metrics` | 指标时间序列（表头驱动解析 results.csv） |
| `GET /{id}/artifact/{name}` | 训练产物文件（白名单 + 防路径穿越） |
| `POST /{id}/iterate` | 基于父任务 `best.pt` 创建并启动迭代训练 |
| `GET /{id}/lineage` · `GET /{id}/compare` | 迭代谱系（各代末值）/ 多代完整指标数组 |
| `GET /{id}/logs` · `GET /{id}/logs/download` · `GET /{id}/logs-folder` | 日志查看 / 下载 / 打开目录 |
| `GET /{id}/results` · `GET /{id}/tensorboard` · `POST /restart-tensorboard` | 结果汇总 / TensorBoard URL / 重启 TensorBoard |
| `GET /{id}/download-model/{best\|last}` · `POST /{id}/upload-model/{best\|last}` | 下载权重 / 上传至模型管理 |
| `GET /all-gpus-info` · `GET /gpu-memory-info` · `GET /device-info` · `GET /ascend-info` | 算力信息查询 |
| `POST /validate-gpu-memory` · `POST /validate-ascend-memory` | 显存设置校验 |

### SAM3（`/api/sam3`）

| 接口 | 说明 |
|---|---|
| `GET /available` · `POST /validate` | 可用性检查 / 权重路径校验（含 dummy 推理） |
| `POST /segment` | 分割推理（`prompt_type` = point / box / text，返回归一化多边形） |
| `GET /models` · `GET /check_config` · `POST /save_config` | 模型列表 / 配置检查 / 保存配置（`model_path` / `imgsz` / `half_precision`） |

### 其他

`/api/auth`（登录、当前用户、改密、`POST /refresh` 滑动续期）、`/api/datasets`、`/api/models`、`/api/detection`（含 `/stream-detect` SSE）、`/api/sync-detection`、`/api/comparison`、`/api/opencv`、`/api/video`、`/api/tracking`、`/api/counting`、`/api/algorithms`、`/api/streaming`、`/api/monitoring`、`/api/settings`、`/api/tools`、`/api/audit-logs`（仅管理员）。

启动后可访问自动生成的交互式文档：`http://localhost:9000/docs`。

---

## 目录结构

```
TrainEye/
├── app/
│   ├── api/
│   │   ├── api.py                      # 路由注册（20 个路由 + 全局认证依赖）
│   │   ├── deps.py                     # 依赖注入（认证、DB 会话）
│   │   └── endpoints/                  # 路由处理（20 个）
│   │       ├── algorithms.py           #   算法注册表查询
│   │       ├── annotation.py           #   在线标注（含批量预标注）
│   │       ├── audit.py                #   审计日志（仅管理员）
│   │       ├── auth.py                 #   认证登录 + 滑动续期
│   │       ├── comparison.py           #   模型对比测试
│   │       ├── counting.py             #   计数算法
│   │       ├── datasets.py             #   数据集管理
│   │       ├── detection.py            #   模型检测（含 SSE 流式）
│   │       ├── models.py               #   模型管理（剪枝/导出/分析）
│   │       ├── monitoring.py           #   系统监控
│   │       ├── negative_sample.py      #   负样本生成与掺入
│   │       ├── opencv.py               #   图像处理
│   │       ├── sam3.py                 #   SAM3 分割
│   │       ├── settings.py             #   系统设置
│   │       ├── streaming.py            #   流媒体
│   │       ├── sync_detection.py       #   同步检测
│   │       ├── tools.py                #   工具接口
│   │       ├── tracking.py             #   目标追踪
│   │       ├── training.py             #   训练管理（含迭代/谱系/对比）
│   │       └── video.py                #   视频处理
│   ├── core/
│   │   ├── config.py                   # 应用配置（Pydantic Settings + .env）
│   │   ├── paths.py                    # 数据目录单一真相源（base_dir / REL_* 契约）
│   │   └── audit_middleware.py         # 审计中间件
│   ├── crud/                           # 数据访问（8 个）
│   │   ├── base.py                     #   泛型基类
│   │   ├── crud_annotation.py · crud_dataset.py · crud_model.py
│   │   ├── crud_detection_task.py · crud_training_task.py
│   │   ├── crud_negative_blend.py      #   负样本掺入台账
│   │   └── user.py
│   ├── db/
│   │   ├── init_db.py                  # 建表、自动迁移、admin 初始化
│   │   ├── session.py                  # SQLAlchemy 引擎与会话
│   │   └── types.py                    # RelPathType（相对↔绝对路径转换）
│   ├── models/                         # ORM（11 表）
│   │   ├── annotation.py               #   annotation_projects + image_annotations
│   │   ├── audit_log.py · dataset.py · detection_task.py · model.py
│   │   ├── negative_blend.py           #   negative_blends 掺入台账
│   │   ├── revoked_token.py · role_permission.py
│   │   ├── training_task.py            #   含 parent_task_id / iteration / base_weights
│   │   └── user.py
│   ├── nn/modules/                     # 追踪算法（Transformer + CBAM + 交叉注意力）
│   ├── patches/torch_load_patch.py     # torch 加载补丁（weights_only=False）
│   ├── schemas/                        # Pydantic 请求/响应模式（6 个）
│   ├── services/                       # 业务逻辑（21 个）
│   │   ├── algorithm_registry.py       #   算法注册表
│   │   ├── annotation_service.py       #   标注服务（含 SAM3 批量预标注）
│   │   ├── ascend_service.py           #   华为昇腾 NPU
│   │   ├── counting_service.py         #   越线/区域计数
│   │   ├── dataset_service.py          #   数据集服务
│   │   ├── detection_service.py        #   检测服务（视频推理、算法集成）
│   │   ├── model_cache.py              #   LRU 模型缓存 + 显存释放
│   │   ├── model_service.py            #   模型服务（剪枝/导出/分析）
│   │   ├── monitoring_service.py       #   系统监控
│   │   ├── negative_sample_service.py  #   负样本核心（LaMa 配置/模型缓存/批量生成）
│   │   ├── negative_sample_mask.py     #   polygon → 掩膜栅格化 + 膨胀
│   │   ├── negative_sample_preview.py  #   单图内存预览
│   │   ├── negative_sample_dataset.py  #   负样本数据集打包（labels/classes/yaml）
│   │   ├── negative_sample_blend.py    #   掺入/校验/撤销/台账
│   │   ├── opencv_service.py           #   图像处理与高级增强
│   │   ├── process_monitor.py          #   进程监控
│   │   ├── stream_service.py           #   流媒体
│   │   ├── tensorboard_service.py      #   TensorBoard 子进程
│   │   ├── tracking_service.py         #   目标追踪
│   │   ├── training_service.py         #   训练核心（迭代/断点/指标/产物）
│   │   └── upload_service.py           #   上传与清理
│   ├── static/                         # 源码静态资源（不含用户数据）
│   │   ├── css/ · fonts/ · images/ · libs/ · templates/
│   │   ├── js/                         #   35 个 JS 模块
│   │   ├── index.html                  #   SPA 单页入口（23 个 <template>）
│   │   └── login.html
│   ├── templates/train_script_template.py   # 训练脚本模板
│   ├── utils/                          # 编码/文件工具
│   └── main.py                         # FastAPI 入口（挂载、中间件、生命周期）
├── frontend/                           # Vue 3 前端重写（进行中，详见「前端状态说明」）
│   ├── src/{api,components,layout,router,stores,styles,utils,views}/
│   ├── vite.config.ts · package.json · pnpm-lock.yaml
│   └── index.html
├── output/                             # 用户数据根（位置由 .env base_dir 决定）
├── deploy/                             # 部署文档与资源
│   ├── DOCKER_DEPLOYMENT.md · GPU_SETUP.md · DATABASE_STRUCTURE.md
│   ├── traineye.sql                    #   数据库结构
│   └── torch*-macosx_x86_64.whl        #   macOS Intel 专用 whl
├── docs/                               # 教学手册 / 源码详解 / 前端改造计划
├── models/                             # 自动下载的预训练权重落地目录
├── tools/                              # 运维脚本（30 个）
│   └── migrate_to_output_dir.py        #   output 目录迁移工具
├── tests/                              # 测试与验证脚本
│   └── test_output_paths.py            #   路径契约回归测试（可独立运行）
├── backups/                            # 迁移前数据库备份
├── logs/                               # 运行日志
├── .env                                # 环境变量（含 base_dir）
├── docker-compose.yml · docker-compose-gpu.yml
├── Dockerfile · Dockerfile.gpu · Dockerfile-base · Dockerfile.gpu-base
├── requirements.txt
├── run.py                              # 常规启动（保留数据）
├── start.py                            # 初始化启动（会重置数据库）
├── init_db.py · setup_venv.py · setup_venv.sh
├── lama_config.json                    # LaMa 权重与默认参数
├── sam3_config.json                    # SAM3 权重与默认参数
├── 启动.bat                             # Windows 一键启动
└── README.md
```

---

## 技术栈

### 后端

| 分类 | 技术 | 说明 |
|---|---|---|
| Web 框架 | FastAPI + Uvicorn | 异步 Web 框架，自带 OpenAPI 文档 |
| ORM | SQLAlchemy 2.0 | 含自定义 `RelPathType` 类型装饰器 |
| 数据库 | PostgreSQL 12+ | 11 张表，路径列存相对路径 |
| 数据验证 | Pydantic 2.0 + pydantic-settings | 请求/响应模式与配置管理 |
| 认证 | python-jose (JWT) + passlib (pbkdf2_sha256) | 令牌认证与密码哈希 |
| AI 引擎 | Ultralytics >= 8.3.237 | YOLOv8 / YOLO11 / YOLO26 + SAM3 |
| 深度学习 | PyTorch 2.6.0（CUDA 12.6） | 训练与推理后端 |
| 图像修复 | simple-lama-inpainting（LaMa） | 负样本合成，需 `big-lama.pt` 权重 |
| SAM3 依赖 | timm >= 1.0.24 | SAM3 模型依赖 |
| 模型剪枝 | torch-pruning >= 1.6.1 | 结构化 / 非结构化剪枝 |
| 模型导出 | onnx + onnxslim | ONNX 导出与压缩 |
| 模型分析 | thop | FLOPs 计算、瓶颈层分析 |
| 训练监控 | TensorBoard >= 2.20.0 | 训练指标可视化 |
| GPU 监控 | nvitop + nvidia-ml-py | NVIDIA GPU 状态 |
| 系统监控 | psutil | CPU / 内存 / 磁盘 |
| 昇腾 NPU | torch_npu + acl | 华为昇腾算力（仅 Linux） |
| 图像处理 | OpenCV | 预处理与数据增强 |

> `simple-lama-inpainting` 目前未写入 `requirements.txt`，使用负样本功能前需手动安装：`pip install simple-lama-inpainting`，并在设置页配置 `big-lama.pt` 权重路径。

### 前端（当前运行版）

| 分类 | 技术 | 说明 |
|---|---|---|
| UI 框架 | Tabler（基于 Bootstrap 5.3） | 管理后台设计系统 |
| 脚本 | 原生 JavaScript（无框架） | 35 个模块，原生 DOM 操作，无构建工具 |
| 图标 | Bootstrap Icons | 矢量图标库 |
| 图表 | Chart.js | 训练指标曲线、迭代对比 |
| 架构 | `index.html` + 23 个 `<template>` SPA | `loadPage()` 按 `data-page` 注入页面片段 |
| 实时通信 | SSE (Server-Sent Events) | 流式检测实时推送 |

### 前端（Vue 3 重写，进行中）

| 分类 | 技术 | 版本 |
|---|---|---|
| 框架 | Vue | ^3.5.13 |
| 路由 / 状态 | vue-router / pinia | ^4.5.0 / ^2.3.1 |
| UI 库 | Element Plus + @element-plus/icons-vue | ^2.9.3 / ^2.3.1 |
| HTTP | axios | ^1.7.9 |
| 构建 | Vite + @vitejs/plugin-vue + TypeScript + vue-tsc | ^5.4.11 / ^5.2.1 / ~5.6.3 / ^2.2.0 |
| 图表 | 手写 SVG 折线图组件 | 无第三方图表库依赖 |

---

## 快速开始

### 环境要求

- **Python** 3.12
- **PostgreSQL** 12+
- **PyTorch** 2.6.0 + CUDA 12.6（GPU）或 CPU 版本
- **操作系统**：Windows 10/11、Linux（Ubuntu 18.04+）、macOS

### 三步启动

**1. 准备数据库** —— 启动 PostgreSQL，创建数据库（默认 `train_eye_dev`）与用户，并写入 `.env`（参见[`.env` 配置](#env-配置)）。

**2. 安装依赖**

```bash
python3 -m venv venv
source venv/bin/activate          # Linux/macOS
# venv\Scripts\activate           # Windows

pip install -r requirements.txt

# GPU 环境单独安装 torch（参考 PyTorch 官网）
# pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126

# 负样本功能（可选）
# pip install simple-lama-inpainting

# 仅 macOS Intel 芯片需要（whl 因体积未入库，可从
# https://github.com/Kinghammer1/Pytorch-MPS-AMDGPU-Mac/releases 下载）
# pip install deploy/torch-2.6.0-cp312-cp312-macosx_11_0_x86_64.whl
# pip install deploy/torchvision-0.21.0-cp312-cp312-macosx_11_0_x86_64.whl
```

**3. 启动服务**

```bash
python run.py
```

浏览器访问 <http://localhost:9000>，使用 `admin / admin@123` 登录（请立即改密）。API 文档在 `/docs`。

> `run.py` 为常规启动（保留数据）；`start.py` 为初始化启动（**会重置数据库**，谨慎使用）。

### 可选：启用 AI 辅助能力

- **SAM3 辅助标注**：下载 SAM3 权重（如 `sam3.1_multiplex.pt`），在「设置」页填写路径、`imgsz` 与半精度开关，保存后标注页 SAM3 工具即可用。
- **负样本合成**：安装 `simple-lama-inpainting`，下载 `big-lama.pt`，在「设置」页填写路径与默认膨胀核/设备。配置完成后标注项目内的「生成负样本」入口才会启用。

---

## 部署方式

### Docker

```bash
# CPU
docker-compose up -d

# GPU（需先安装 NVIDIA Container Toolkit）
docker-compose -f docker-compose-gpu.yml up -d
```

访问：Web `http://localhost:9000`，TensorBoard `http://localhost:6006`。

> ⚠️ 现有 `docker-compose*.yml` 仍沿用旧的 `./app/static:/app/app/static` 卷映射，未随 output 目录重构更新。容器部署时应在 `.env` 中设置 `base_dir=/data`，并为 `web` 服务增加 `./output:/data/output` 卷，否则用户数据会写入镜像层，容器重建即丢失。

详细说明见 `deploy/DOCKER_DEPLOYMENT.md`，GPU 配置见 `deploy/GPU_SETUP.md`，数据库结构见 `deploy/DATABASE_STRUCTURE.md`。

### Windows 一键启动

管理员权限运行 `启动.bat`，脚本自动创建虚拟环境、安装依赖并启动服务。

### 前端开发（Vue 版）

```bash
cd frontend
pnpm install
pnpm dev            # dev server :5173，/api 代理到 http://localhost:9000
pnpm build          # vue-tsc 类型检查 + vite build，产物在 frontend/dist
pnpm typecheck      # 仅类型检查
```

---

## 前端状态说明

仓库中同时存在两套前端，请勿混淆：

| | 当前生产前端 | Vue 3 重写 |
|---|---|---|
| 位置 | `app/static/` | `frontend/` |
| 技术 | Tabler + Bootstrap 5 + Chart.js + 原生 JS | Vue 3 + Element Plus + Vite + TS |
| 是否被后端托管 | ✅ `/` 与 `/login` 直接返回 `app/static/*.html` | ❌ `frontend/dist` 未被 FastAPI 挂载，Docker 构建也不含前端 |
| 覆盖模块 | 全部 11 个模块 | 登录、首页、在线标注（含工作区）、数据集、模型、训练、模型测试、对比、设置、用户管理 |
| 未覆盖 | — | 图像处理、视频处理、目标追踪、流媒体、系统监控 |
| JWT 滑动续期 | ✅ 已实现 | ❌ 尚未实现（仅 401 登出跳转） |

因此：**生产部署走当前前端**；Vue 版可用 `pnpm dev` 独立开发预览（`/api` 代理到 9000 端口的后端）。改造进度与设计见 `docs/前端Vue3改造计划.md`。

> 补充：`app/static/libs/jquery.min.js` 是历史遗留文件，未被任何页面或脚本引用，当前前端为纯原生 JavaScript。

---

## 常见问题

<details>
<summary>已安装 CUDA 但新建训练任务无法识别 GPU</summary>

检查是否使用项目虚拟环境，以及 Python / CUDA / torch 版本是否适配。建议顺序：先按 CUDA 版本选 torch 版本，再按 torch 版本选 Python 版本。
</details>

<details>
<summary>数据集/模型都不见了，或路径报错找不到文件</summary>

大概率是 `.env` 的 `base_dir` 变了或未设置。数据库只存相对路径，实际位置 = `base_dir` + `output` + 相对路径。确认 `.env` 中 `base_dir` 指向真实数据宿主目录（**不要带 `output` 这一层**）。

若是从旧版本升级，需要执行一次目录迁移：`python tools/migrate_to_output_dir.py`（先 dry-run 看清单，再 `--execute`），务必先停止应用。
</details>

<details>
<summary>负样本功能入口是灰的 / 提示 LaMa 未配置</summary>

1. 安装依赖：`pip install simple-lama-inpainting`
2. 下载 `big-lama.pt` 权重，在「设置」页填写绝对路径并保存（保存时会校验文件存在）
3. 仅**实例分割**项目支持生成负样本（需要 polygon 作为掩膜）
4. 首次使用建议先用「预览」验证单张效果，再用 `limit=5~20` 小批量试跑
</details>

<details>
<summary>负样本数据集为什么不能单独训练？</summary>

`full`（完全抹除）模式产出的全是空标签图片，其 `dataset.yaml` 刻意只写 `train:` 而不写 `val:` —— 纯空标签验证集会让 mAP 恒为 0。正确用法是通过「掺入」把它按 0–10% 比例合并到正样本数据集的 train 分割中。

另外，负样本数据集禁止参与「比例分割」；已掺入负样本的数据集再做比例分割会打散 `_neg` 文件（撤销时会作为 stray 文件被识别并清理，但仍建议先撤销再分割）。
</details>

<details>
<summary>有其他平台标注了一半的数据，想继续标注</summary>

标注格式仅支持 txt，须严格遵循最新标准（如 OBB 旋转框仅支持 4 点 8 数值）。建好 `images`、`labels` 目录和 `classes.txt`（一行一个类别，顺序与已标注一致），压缩为 ZIP 上传，并勾选【导入原标注】。导入后请核对类别顺序。
</details>

<details>
<summary>批量预标注很慢 / 显存不足</summary>

调低 `sam3_imgsz`（CPU 建议 512，GPU 可用 1024）、开启 **FP16 半精度**、或把 `device` 指定到空闲显卡。同一项目同时只允许一个批量任务，重复启动会返回 409。进度接口可查看 `current_image` 与 `device` 确认实际执行情况。
</details>

<details>
<summary>torch 相关依赖安装失败</summary>

访问 [PyTorch 官网](https://pytorch.org/get-started/locally/) 选择对应 CUDA 版本的命令。手动下载地址 <https://download.pytorch.org/whl/cu126>（`cu126` = CUDA 12.6，`cp312` = Python 3.12）。CPU 环境无需安装 CUDA 相关包。
</details>

<details>
<summary>TensorBoard 无法生成训练日志</summary>

确认 Ultralytics >= 8.3.191，并手动启用：`yolo settings tensorboard=True`。平台也提供「重启 TensorBoard」接口用于恢复服务。
</details>

<details>
<summary>训练权重是从哪来的？可以离线使用吗？</summary>

权重解析优先级：`base_weights`（迭代训练）> `model_id`（指定模型）> 按 `model_type` 回落到项目根 `models/` 目录。若 `models/` 中缺少对应权重，会通过 Ultralytics 从 GitHub Releases 自动下载（任务状态显示 `downloading_model`）。

平台**没有镜像源/代理配置**。离线环境请提前把 `yolov8n.pt` 等权重放入 `models/` 目录，或先上传到「模型管理」再在训练时显式选择。
</details>

---

## 许可证

本项目采用 **AGPL-3.0** 协议，详见 [LICENSE](LICENSE)。

训练与推理功能依赖 [Ultralytics](https://github.com/ultralytics/ultralytics)（AGPL-3.0），图像修复依赖 LaMa 相关实现。使用本项目产生的商业纠纷或侵权行为与本项目开发者无关，请自行承担法律风险并遵循各上游项目的开源协议。
