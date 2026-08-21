# TrainEye 前端 Vue3 全面改造计划

> 目标:将现有"巨型单页 index.html + 全局函数式 vanilla JS"前端,渐进式重写为 **Vue3 工程化前端**。
> 原则:**后端 FastAPI 一律不动**,前端通过现有 REST API 对接,新旧系统并行运行,按页面逐步替换。

---

## 一、现状盘点

### 1.1 技术现状

| 项 | 现状 |
|---|---|
| 前端形态 | `app/static/index.html`(188KB,内含 10 个 `<template>` 页面)+ `login.html` |
| JS 规模 | 23 个文件,约 1.07MB,约 22,500 行 |
| 架构模式 | 全局 `window.xxxManager` 对象 + DOM 手工拼接 + `loadPage()` 切换模板 |
| UI 库 | Tabler CSS(Bootstrap 5 系)+ Bootstrap Icons + Chart.js |
| 状态管理 | localStorage(token、currentPage、debugMode)|
| 通信 | fetch + `authenticatedFetch()` 封装;轮询(polling_manager.js);MJPEG 流(`<img src>`) |
| 构建工具 | 无(Vite/打包工具完全没有)|

### 1.2 页面/模块清单(10 个模板 + 登录 + 用户管理)

| 页面 | 对应 JS 文件 | 行数(约) | 复杂度 | 迁移顺序 |
|---|---|---|---|---|
| login | login.html 内联 | ~0.8K | ★ | P1 |
| 主布局/导航 | index.html + main.js | 1.6K | ★ | P1 |
| settings | settings-manager.js | 1.8K | ★ | P1 |
| user-management | user-manager.js | 17.5K | ★★ | P1 |
| datasets 数据集 | dataset-manager.js | 82.8K | ★★★ | P2 |
| models 模型 | model-manager.js | 68.9K | ★★★ | P2 |
| training 训练 | training-manager.js | 96.7K | ★★★★ | P2 |
| detection 检测 | detection-manager.js | 36.3K | ★★★ | P3 |
| opencv 图像处理 | opencv-tools.js | 31.9K | ★★★ | P3 |
| video 视频处理 | video-processor.js | 117.4K | ★★★★ | P3 |
| streaming 流媒体 | streaming.js + alert-*.js + attention_tracker.js + trajectory.js | ~120K | ★★★★ | P3 |
| annotation 在线标注 | online-annotation.js + annotation.js + annotation-canvas.js + annotation-manager.js + keypoints-tool.js + obb-tool.js + segmentation-tool.js | ~370K | ★★★★★ | P4 |
| monitoring 监控 | monitoring.js + alert-stats.js | 48K | ★★★ | P5 |
| 公共 | main.js、polling_manager.js、memory-manager.js、directory-browser.js、alert-util.js、auth-utils.js | ~50K | — | P1/P0 |

> 注:`annotation.js`(173KB)疑似旧版标注系统,迁移前需先确认与 `online-annotation.js` 的替代关系,确认后**直接废弃**,可省约 40% 标注工作量。

### 1.3 后端 API 分组(前端迁移的唯一契约)

| 分组 | 前缀 | 典型端点 |
|---|---|---|
| 认证 | `/api/auth` | /token、/users/me、/users/me/password、/logout、/validate-token |
| 用户 | `/api/users` | /users、/users/{id} |
| 数据集 | `/api/datasets` | create、import-*、local-available、split、augment-dataset、convert-coco |
| 模型 | `/api/models` | models、/classes、analyze、prune、download/*、import-default |
| 训练 | `/api/training` | train、/tasks、/tasks/{id}/logs、/start、/stop、/resume、tensorboard |
| 检测 | `/api/detection` | analyze-image、batch-process、sync-detect、track-frame |
| OpenCV | `/api/opencv` | preprocess、draw-boxes、detect-motion、detect-scenes |
| 视频 | `/api/video` | extract-frames、frames/*、download-frames |
| 流媒体 | `/api/streaming` | start/stop、mjpeg/{id}、frame/{id}、stream-detect |
| 标注 | `/api/annotation` | projects CRUD、images、auto-annotate、export、merge-projects |
| 追踪/计数 | `/api/tracking`、`/api/counting` | line、zone、set-single-target、reset-tracker |
| 监控 | `/api/monitoring` | system-resources、gpu-memory-info、all-gpus-info |
| SAM3 | `/api/sam3` | segment |
| 对比 | `/api/comparison` | compare-images |
| 设置 | `/api/settings` | debug-mode、save_config |

全部 130+ 端点,已有 POST/GET/JSON 明确契约,**后端零改动**是硬性要求。

---

## 二、技术选型

| 领域 | 选型 | 理由 |
|---|---|---|
| 框架 | **Vue 3.5 + Composition API + `<script setup>`** | 响应式模型适合轮询/画布交互;中文生态好 |
| 构建 | **Vite 5 + @vitejs/plugin-vue** | 秒级 HMR,后续可做按需懒加载 |
| 语言 | **TypeScript(严格模式)** | 22K 行旧代码重写是绝佳的"补类型"时机,防回归 |
| 状态 | **Pinia** | 官方推荐;authStore/任务轮询 store |
| 路由 | **Vue Router 4** | 替代 loadPage() 的 hash 切换 |
| HTTP | **Axios 封装(拦截器)** | 统一注入 Bearer、401 自动登出(替代 authenticatedFetch)|
| UI | **Element Plus(按需引入)** | 表单/表格/上传/树组件齐全,自带状态与校验,省去手写 Bootstrap JS 封装;替代 Tabler |
| 图表 | **ECharts** | 监控/训练曲线,与 Element Plus 生态配套,封装为 Vue 组件 |
| 图标 | **Element Plus Icons** | 内置于组件库生态,替代 Bootstrap Icons |
| 测试 | Vitest + Vue Test Utils(核心模块) | 至少覆盖 api client、stores、轮询 composable、画布工具纯函数 |

> 说明:放弃 Tabler(Bootstrap 系)改为 Element Plus,原因是 80% 页面为表单/表格/弹窗,组件库自带上传、分页、表单校验,整体代码量反而更少。代价是**界面视觉风格会变化**(需 UI 确认),且迁移期新旧页面风格并存;标注画布、视频、流媒体等自定义组件不受影响。CSS 中若有个别想保留的 Tabler 视觉元素,迁移时按需手动抄写。若中途发现风格难以接受,可回到"保 Tabler"方案,P1 阶段内切换成本最低。

---

## 三、目录结构与工程布局

```
frontend/                      # 新增独立前端工程(仓库根目录下)
├── package.json
├── vite.config.ts             # dev proxy: /api -> http://localhost:8000
├── tsconfig.json
├── src/
│   ├── main.ts
│   ├── App.vue
│   ├── router/
│   ├── stores/                # Pinia
│   │   ├── auth.ts
│   │   ├── polling.ts         # 全局轮询注册表
│   │   └── training.ts
│   ├── api/                   # API 封装(按后端分组 1:1)
│   │   ├── http.ts            # axios 实例 + 拦截器
│   │   └── modules/           # auth.ts / datasets.ts / models.ts / training.ts ...
│   ├── composables/
│   │   ├── usePolling.ts      # 周期轮询 + 页面切换自动清理
│   │   ├── useCanvas.ts       # Canvas 缩放/坐标换算/绘制基元
│   │   └── useMjpeg.ts        # MJPEG <img> 挂载辅助
│   ├── components/
│   │   ├── common/            # Alert/Confirm/Modal/FileUpload/PasswordInput...
│   │   └── annotation/        # 标注画布组件(后期)
│   ├── views/                 # 每个页面一个目录
│   │   ├── login/
│   │   ├── layout/            # 侧边栏+顶栏框架
│   │   ├── settings/
│   │   ├── user-management/
│   │   ├── datasets/
│   │   ├── models/
│   │   ├── training/
│   │   ├── detection/
│   │   ├── opencv/
│   │   ├── video/
│   │   ├── streaming/
│   │   ├── annotation/
│   │   └── monitoring/
│   └── utils/
└── dist/                      # 构建产物,由 FastAPI 托管
```

**运行方式(双轨并行):**
- 开发:Vite dev server(5173) + proxy 到后端 8000,`npm run dev`
- 生产:FastAPI 挂载 `frontend/dist`,`npm run build` 后由 `main.py` 提供
- **回滚开关**:`main.py` 读环境变量 `FRONTEND_MODE=vue|legacy`,默认 legacy;Vue 版完全可用后切默认值

---

## 四、分阶段实施计划

### Phase 0 —— 基建与脚手架(0.5 周)

1. 初始化 `frontend/`(Vite + Vue3 + TS + Pinia + Router + Axios + ESLint/Prettier)
2. 引入 Element Plus(按需自动导入 + Icons)、ECharts
3. `http.ts` 封装:注入 token、401 统一登出(对齐 `authenticatedFetch` 语义)
4. `usePolling.ts` composable:对齐 polling_manager.js 的 4 种轮询模式(固定间隔/首次立即/条件启停/页面离开清理)
5. FastAPI 侧:`FRONTEND_MODE` 环境变量 + `dist` 托管 + `index.html` fallback 路由
6. 交付物:dev/prod 全链路跑通,访问 5173 能看到空布局框架;产出"旧 Tabler 样式 → Element Plus"对照表(P1 页面所需部分)

### Phase 1 —— 登录 + 布局 + 简单页面(1 周)

| 任务 | 说明 |
|---|---|
| 登录页 | 复用 login.html 逻辑;el-form 校验、错误提示 |
| 布局组件 | el-container + el-menu 侧边栏、顶栏;ElMessage/ElMessageBox 全局封装(替代 showAlert/showConfirm)|
| authStore | token 存取、currentUser 获取、角色权限守卫(替代 main.js 的 currentUser 全局)、路由守卫 |
| settings | debugMode 开关(读/写 localStorage + 后端同步) |
| user-management | 用户 CRUD + 角色管理(admin-only 路由守卫,el-table + el-dialog) |

**验收**:登录 → 布局 → settings/用户管理全流程可用;旧系统这些页面冻结。同时产出整体视觉风格基准(主色/间距/明暗主题),供后续页面统一遵循。

### Phase 2 —— 数据集 / 模型 / 训练(2~2.5 周)

难度主要在大表单、轮询和任务状态机:

- **datasets**(82K):导入流程(本地上传/local-available/外部目录/COCO 转换)、数据集列表卡片、拆分、增强(augment-dataset 轮询)、导入进度
- **models**(69K):模型列表、结构分析(analyze/analyze-structure)、剪枝 prune、导出 onnx/pt、注册外部模型、释放模型
- **training**(97K):训练创建表单(参数很多)、任务列表、日志查看/下载、启动/停止/恢复、TensorBoard 链接、训练状态轮询 → 用 `usePolling` + `training` store 统一管理,替代原 `stopTrainingTasksAutoRefresh` 手动清理逻辑

**验收**:P2 三个页面与旧版功能逐项对拍通过(表单字段、轮询刷新、错误提示一致)。

### Phase 3 —— 检测 / OpenCV / 视频 / 流媒体(2.5~3 周)

- **detection**(36K):图片上传预览 + 同步检测 + 结果绘制;batch-process 批量任务轮询
- **opencv**(32K):图片预处理参数面板、前后对比、draw-boxes、动/场景检测轮询
- **video**(117K,大):分帧提取(extract-frames + extraction-status 轮询)、帧浏览/下载、视频检测流程(MJPEG/结果覆盖层)、批处理
- **streaming**(~120K):流列表启停、MJPEG 播放(useMjpeg)、流检测(stream-detect)、告警(alert-zone 画布叠加、alert-stats、attention_tracker 注意力热区、trajectory 轨迹叠加)

**关键点**:所有轮询统一走 `usePolling`,页面卸载自动清理 —— 这是旧版最大的坑(`window.videoProcessor`、`PollingManager.clearAllPolls()` 手工作业)。

### Phase 4 —— 在线标注(3~4 周,最大工程)

拆成 4 个可独立交付的组件:

1. **标注项目管理**:项目列表/创建(上传 zip/目录扫描/原标注导入)、类名管理、图片列表、进度统计
2. **画布核心**(annotation-canvas/manager 重构):缩放平移、坐标换算、撤销重做、快捷键、多边形/矩形/圆/线段编辑 —— 封装为 `AnnotationCanvas.vue`,通过 props/events 与 Vue 层通信,内部保持纯 Canvas 逻辑
3. **工具集**:box / keypoints(39K)/ OBB(16K)/ segmentation(18.5K)/ SAM3(25K 集成)
4. **辅助功能**:auto-annotate、expand-data、export、merge-projects、mark-all-completed

**注意**:先确认 `annotation.js`(173K)是否死代码,若是则本阶段工作量减半。

### Phase 5 —— 监控 + 收尾(1 周)

- **monitoring**(32K + alert-stats 16K):系统资源图表(ECharts 组件化封装)、GPU 信息、告警统计面板
- 全局清理:移除 `window.*` 全局对象、`main.js` 的 DOM 拼接逻辑全部消灭
- 删除旧 index.html/JS(或保留在 `legacy/` 备用)

### Phase 6 —— 打磨、测试、切换(1 周)

1. Vitest 补核心用例(api client、auth store、usePolling、画布纯函数)
2. 全功能回归:10 个页面 × 冒烟用例清单
3. 性能:`npm run build` 产物按路由懒加载,首屏 < 1.5MB 目标
4. 切换 `FRONTEND_MODE=vue`,观察 1~2 周,稳定后删除 legacy 代码

---

## 五、工作量汇总

| 阶段 | 内容 | 工期(单人) |
|---|---|---|
| P0 | 脚手架与基建 | 0.5 周 |
| P1 | 登录/布局/简单页 | 1 周 |
| P2 | 数据集/模型/训练 | 2~2.5 周 |
| P3 | 检测/OpenCV/视频/流媒体 | 2.5~3 周 |
| P4 | 在线标注 | 3~4 周(标注死代码确认后可减半) |
| P5 | 监控/收尾 | 1 周 |
| P6 | 测试/切换 | 1 周 |
| **合计** | | **11~13 周(约 3 个月)** |

> 若 P4 确认 `annotation.js` 为死代码、P3 流媒体功能砍掉非核心告警模块,可压到 **8~10 周**。

---

## 六、风险与对策

| 风险 | 等级 | 对策 |
|---|---|---|
| 标注画布交互复杂,重写引入回归 | 高 | 保留 Canvas 核心为纯函数/类,单测覆盖坐标换算;P4 单独排期 |
| 22K 行代码量大,长时间双轨维护 | 高 | 严格分页替换,每页完成后旧页冻结;共用 api client,页面间无耦合 |
| 轮询管理混乱(旧版最大问题) | 中 | 统一 usePolling composable,路由卸载自动清理 |
| 后端契约隐含(接口字段靠前端代码反推) | 中 | 先读后端 schema 生成 TypeScript 类型(`/openapi.json` 可辅助);先补 api 类型再写页面 |
| 人员/时间中断导致半途而废 | 中 | 每个阶段都"可交付可运行",不要求一步到位 |
| 训练/检测长任务状态机难对拍 | 中 | P2 先做 training 的轮询 store 原型,与旧页并行对拍再铺开 |
| 生产环境切换风险 | 低 | FRONTEND_MODE 开关 + 老版本保留,随时回滚 |
| 界面风格变化(Tabler → Element Plus)不被接受 | 中 | P1 先做 1~2 个参考页面确认风格(与 UI 干系人评审);P1 内仍可低成本切回"保 Tabler"方案 |
| 迁移期新旧页面风格并存 | 中 | 严格按页面整体替换,避免新旧控件混用;P1 定出风格基准后统一执行 |

---

## 七、验收标准(DoD)

1. 10 个页面功能与旧版逐项对拍通过(同一后端实例、同一测试数据集)
2. 无任何 `window.*` 全局对象残留,无 DOM 字符串拼接渲染
3. 路由级代码分割,首屏体积达标
4. 页面切换无遗留轮询(DevTools 网络面板验证)
5. 后端代码零改动(git diff 为空)
6. 生产切 `FRONTEND_MODE=vue`,稳定运行 2 周无 P0 级问题

---

## 八、建议的开工顺序(第一周排期)

1. 写 `/openapi.json` 拉取后端契约 → 生成 API 类型骨架(半天)
2. 初始化 frontend 工程 + 双轨启动脚本(半天)
3. http.ts + authStore + usePolling + 登录页 + 布局(el-container/el-menu + Element Plus 按需引入)(2 天)
4. settings + 用户管理(1 天)
5. 交差前:确认 `annotation.js` 是否死代码,决定 P4 工作量(0.5 天)

---

## 九、AI 驱动测试闭环(无头浏览器 + AI 视觉评估)

> 思路:AI 不只写代码,还通过"无头浏览器自动运行 + 截图喂给多模态模型评估"来校验界面,让它逼近真实用户视角。

### 9.1 工作流闭环

```
AI 写 Vue 页面 → Playwright headless 运行 → 截图 + DOM 快照 + trace
   → AI 读截图/报错信息 → 反馈修改(布局/样式/逻辑)
   → 重跑 → 收敛
```

- **AI 生成用例**:把旧 JS 页面行为描述给 AI,自动产出 `*.spec.ts`(登录、导入数据集、启动训练、开监控等冒烟链路)
- **AI 自愈测试**:E2E 失败时,AI 读取错误 + trace + 截图,判断是产品 bug 还是选择器失效,给出修复
- **视觉评估**:新旧页面并排截图,Tabler(旧) vs Element Plus(新),AI 检查:功能等价、元素重叠/溢出/遮挡、空状态引导、色彩与对比度

### 9.2 技术栈

| 工具 | 用途 |
|---|---|
| Playwright(`@playwright/test`) | headless Chromium 跑 E2E、截图、trace 录屏 |
| pixelmatch | 截图基线对比,防重构破坏布局 |
| 多模态 AI API | 解析截图做 UI 质量与等价性评估 |

### 9.3 落地位置

- `frontend/e2e/`,测试目录与 `src/views/` 一一对应
- Playwright 配置:`headless: true`,`viewport` 与生产一致,`baseURL` 指向 FastAPI(8000)
- 每个阶段验收增加一条:`新旧页面并排截图 + AI 评估通过`

### 9.4 已知边界

- headless 无法完全模拟 GPU Canvas 性能 → 标注画布用 **headed + 视频录制**验证一次即可
- E2E 易 flaky → 用 stable 选择器(优先 `[data-testid]`),失败自动 retry(默认 2 次)
- Chromium 需要首次 `npx playwright install` 下载(~130MB),纳入 P0 交付
