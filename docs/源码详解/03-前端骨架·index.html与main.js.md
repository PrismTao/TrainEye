# 03. 前端骨架 · index.html 与 main.js 全量逐行

> 覆盖文件：`app/static/index.html`（3111 行）、`app/static/js/main.js`（800 行）
> 上一篇（02）讲了后端认证；这一篇把前端"房子"的骨架搭起来：index.html 的页面结构、模板机制、脚本加载顺序，以及主控 JS main.js 的每一行。
> 各功能页面的专属逻辑（dataset-manager.js 等）在 04~11 篇展开。

---

## 一、总览：index.html 的三大部分

```
index.html
├── <head>（1~18 行）：样式引入 + 主题防闪烁
├── <body>（19~155 行）：房子外壳
│   ├── 侧边栏 aside（22~96 行）：导航菜单（11 个入口）
│   ├── 顶部栏 header（99~122 行）：用户名/退出登录/修改密码
│   ├── 内容区 page-wrapper（125~136 行）：<div id="page-content"> 是"舞台"
│   └── 全局模态框 mainModal（140~155 行）：弹窗骨架
├── 模板区（157~3038 行）：21 个 <template>  = 21 个"页面积木"
└── 脚本区（3040~3111 行）：18 个 JS 文件 + 模态框加载 + 主题切换
```

**核心思想：页面内容不是写死的，而是"模板 + JS 动态填充"。** `main.js` 的 `loadPage()` 把对应模板复制进 `#page-content`，再由各功能模块 JS 去调接口、渲染数据。

---

## 二、index.html 骨架部分逐行（1~156 行）

### 2.1 `<head>`（1~18 行）

```html
1: <!DOCTYPE html>
2: <html lang="zh-CN">
3: <head>
4:     <meta charset="UTF-8">
5:     <meta name="viewport" content="width=device-width, initial-scale=1.0">
6:     <title>YOLO训练平台</title>
7:     <link rel="icon" href="/static/favicon.ico" type="image/x-icon">
```
▶ 第 1~5 行：与 login.html 相同（见 01 篇 2.1 节）。
▶ 第 6 行：标签页标题。
▶ 第 7 行：标签页图标（favicon）。

```html
8:     <script>
9:         // 防闪烁：在CSS加载前从localStorage恢复主题
10:         (function(){var t=localStorage.getItem('tblr-theme')||'light';document.documentElement.setAttribute('data-bs-theme',t);})();
11:     </script>
12:     <!-- Tabler 1.4 (内置 Bootstrap 5.3.7) -->
13:     <link rel="stylesheet" href="static/libs/tabler.min.css">
14:     <link rel="stylesheet" href="static/libs/bootstrap-icons.css">
15:     <link rel="stylesheet" href="static/css/style.css">
16:     <link rel="stylesheet" href="static/css/alert-styles.css">
17:     <link rel="stylesheet" href="static/css/monitoring.css">
18: </head>
```
▶ 第 10 行：主题防闪烁（同 login.html 第 8 行，见 01 篇）。
▶ 第 13~17 行：四个 CSS：
  - `tabler.min.css`：Tabler 主样式（含 Bootstrap 5.3.7）
  - `bootstrap-icons.css`：图标库
  - `style.css` / `alert-styles.css` / `monitoring.css`：**项目自定义样式**（位于 `app/static/css/`，可随意改——想换界面颜色就改这里）

### 2.2 侧边栏（19~96 行）

```html
19: <body>
20:     <div class="page">
21:         <!-- 侧边栏导航 -->
22:         <aside class="navbar navbar-vertical navbar-expand-sm" data-bs-theme="dark">
23:             <div class="container-xl">
24:                 <img src="static/images/logo.png"/>
25:                 <div class="collapse navbar-collapse" id="sidebar-menu">
26:                     <ul class="navbar-nav pt-lg-3">
```
▶ 第 22 行：`<aside>` = 侧边栏；`navbar-vertical` = 竖直导航样式；`data-bs-theme="dark"` = 侧边栏强制深色。
▶ 第 24 行：项目 logo 图片（`app/static/images/logo.png`）。
▶ 第 25 行：`id="sidebar-menu"` —— 顶部栏第 102 行的折叠按钮指向它（手机端可折叠菜单）。

**导航项的标准结构**（以在线标注为例，第 27~32 行）：

```html
27:                         <li class="nav-item">
28:                             <a class="nav-link" href="#" data-page="annotation">
29:                                 <span class="nav-link-icon"><i class="bi bi-pencil-square"></i></span>
30:                                 <span class="nav-link-title">在线标注</span>
31:                             </a>
32:                         </li>
```
▶ 第 28 行：**`data-page="annotation"` 是核心**——main.js 第 520~525 行给所有 `.nav-link` 绑定点击事件，点击后读 `data-page` 值并调用 `loadPage('annotation')`。`href="#"` 只是占位（防止默认跳转，实际跳转被 JS 拦截）。
▶ 第 29~30 行：图标 + 菜单文字。

其余导航项（33~92 行）结构完全相同，只是 data-page 和文字不同：

| 行号 | data-page | 菜单名 | 说明 |
|---|---|---|---|
| 28 | annotation | 在线标注 | 标注工具 |
| 34 | datasets | 数据集管理 | |
| 40 | models | 模型管理 | |
| 46 | training | 训练管理 | |
| 52 | detection | 模型测试 | |
| 58 | opencv | 图像处理 | |
| 64 | video | 视频处理 | |
| 70 | tracking | 目标追踪 | ⚠️ 前端有模板但 main.js 无对应 case（见 4.7） |
| 76 | user-management | 用户管理 | **`admin-only` 类：默认隐藏** |
| 82 | monitoring | 系统监控 | |
| 88 | settings | 系统设置 | |

```html
75:                         <li class="nav-item admin-only" style="display: none;">
```
▶ 第 75 行：**`admin-only` 类 + 内联隐藏**——普通用户永远看不到"用户管理"入口；管理员登录后 main.js 的 `getCurrentUser()`（01 篇）会把所有 `.admin-only` 元素显示出来。⚠️ 注意：这层只是"藏起来"，真正权限拦截在 02 篇的 `get_current_admin_user`。

### 2.3 顶部栏（98~122 行）

```html
99:         <header class="navbar navbar-expand-sm d-print-none">
100:             <div class="container-xl">
101:                 <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#sidebar-menu">
102:                     <span class="navbar-toggler-icon"></span>
103:                 </button>
104:                 <div class="navbar-nav flex-row order-md-last ms-auto">
```
▶ 第 99 行：`d-print-none` = 打印页面时隐藏。
▶ 第 101 行：折叠按钮（手机端展开侧边栏），`data-bs-target="#sidebar-menu"` 指向侧边栏的 id。

```html
110:                     <div class="nav-item dropdown">
111:                         <a class="nav-link dropdown-toggle" href="#" id="userDropdown" role="button" data-bs-toggle="dropdown" aria-expanded="false">
112:                             <i class="bi bi-person-circle me-2"></i> <span id="current-username">加载中...</span>
113:                         </a>
114:                         <div class="dropdown-menu dropdown-menu-end" aria-labelledby="userDropdown">
115:                             <a class="dropdown-item" href="#" id="change-password-btn">修改密码</a>
116:                             <div class="dropdown-divider"></div>
117:                             <a class="dropdown-item" href="#" id="logout-btn">退出登录</a>
118:                         </div>
119:                     </div>
```
▶ 第 112 行：`<span id="current-username">` —— 显示用户名的地方。**默认"加载中..."**，main.js `getCurrentUser()` 成功后改成真实用户名（01 篇）。
▶ 第 115 行：`id="change-password-btn"` → main.js 第 482 行绑定点击事件（打开改密码弹窗）。
▶ 第 117 行：`id="logout-btn"` → main.js 第 486 行绑定退出登录。

### 2.4 内容区（124~137 行）

```html
125:         <div class="page-wrapper">
126:             <div class="page-body">
127:                 <div class="container-xl">
128:                     <div id="page-content">
129:                         <div class="text-center py-5">
130:                             <h2>欢迎使用 YOLO训练平台</h2>
131:                             <p class="lead">请从上方菜单选择功能</p>
132:                         </div>
133:                     </div>
134:                 </div>
135:             </div>
136:         </div>
137:     </div>
```
▶ 第 128 行：**`<div id="page-content">` 是整个前端的"舞台"**。`loadPage()` 做的事情就是：`pageContent.innerHTML = template.innerHTML` —— 把模板内容填进这个 div。初始内容是欢迎语（没点菜单前显示）。

### 2.5 全局模态框（139~155 行）

```html
140:     <div class="modal fade" id="mainModal" tabindex="-1" aria-hidden="true">
141:         <div class="modal-dialog">
142:             <div class="modal-content">
143:                 <div class="modal-header">
144:                     <h5 class="modal-title"></h5>
145:                     <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
146:                 </div>
147:                 <div class="modal-body">
148:                 </div>
149:                 <div class="modal-footer">
150:                     <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
151:                     <button type="button" class="btn btn-primary" id="modalSubmit">确定</button>
152:                 </div>
153:             </div>
154:         </div>
155:     </div>
```
▶ 第 140~155 行：**全局模态框**（弹窗骨架，Bootstrap Modal）：
  - `id="mainModal"`：全局唯一弹窗容器
  - 标题（144）、内容（147）、底部按钮（149~152）都是**空的骨架**
  - `id="modalSubmit"`：确认按钮
▶ 用法：JS 往里塞内容再 `modal.show()`。main.js 的 `showChangePasswordModal()`（第 117 行）就是往 `#mainModal .modal-body` 里塞改密表单。💡 另外 `showConfirm()`（main.js 第 257 行）不走这个弹窗，而是临时新建一个（防止复用冲突）。

---

## 三、模板区（157~3038 行）：21 个"页面积木"

### 3.1 什么是 `<template>`？

```html
<template id="datasets-template">
    ...一段 HTML 页面...
</template>
```
- `<template>` 是 HTML5 原生标签：**内容不显示、不渲染，只是"存着"**
- `id` 的命名规则：**`<页面名>-template`**（如 `datasets-template`、`training-template`）
- main.js 的 `loadPage('datasets')` 就是找 `datasets-template`，把它的内容复制到 `#page-content`

### 3.2 21 个模板地图

| 模板 id | 行号 | 用途 | 由哪个 JS 模块驱动（04 篇起详解） |
|---|---|---|---|
| `settings-template` | 158 | 系统设置 | `settings-manager.js` |
| `user-management-template` | 202 | 用户管理 | `user-manager.js` |
| `datasets-template` | 245 | 数据集列表 | `dataset-manager.js` |
| `models-template` | 289 | 模型列表 | `model-manager.js` |
| `training-template` | 325 | 训练任务列表 | `training-manager.js` |
| `export-models-template` | 359 | 模型导出弹窗 | `export-models.js` |
| `detection-template` | 421 | 模型测试/对比测试 | `detection-manager.js` |
| `opencv-template` | 628 | 图像处理（预处理/分析/增强/高级增强） | `opencv-tools.js` |
| `video-template` | 1125 | 视频处理 | `video-processor.js` |
| `add-dataset-template` | 1757 | 新建数据集弹窗 | `dataset-manager.js` |
| `import-local-dataset-template` | 1867 | 服务器目录导入弹窗 | `dataset-manager.js` + `directory-browser.js` |
| `convert-coco-template` | 2001 | COCO 格式转换弹窗 | `dataset-manager.js` |
| `split-dataset-template` | 2096 | 数据集分割弹窗 | `dataset-manager.js` |
| `add-model-template` | 2173 | 添加模型弹窗 | `model-manager.js` |
| `add-training-template` | 2228 | 创建训练任务弹窗 | `training-manager.js` |
| `annotation-template` | 2413 | 在线标注 | `online-annotation.js`（主标注页是独立文件 annotation.html） |
| `tracking-template` | 2517 | 目标追踪 | ⚠️ 无驱动 JS（见 4.7 说明） |
| `merge-annotation-projects-template` | 2638 | 标注项目合并弹窗 | `online-annotation.js` |
| `sam3-config-template` | 2721 | SAM3 配置弹窗 | `online-annotation.js` |
| `create-annotation-project-template` | 2770 | 创建标注项目弹窗 | `online-annotation.js` |
| `monitoring-template` | 2937 | 系统监控 | `monitoring.js` |

### 3.3 模板内部的结构套路（看懂一个，全都会了）

以 `datasets-template`（245~286 行）为例，几乎所有列表页都长这样：

```html
245:     <template id="datasets-template">
246:         <div class="page-header d-print-none mb-4">
247:             <div class="row align-items-center">
248:                 <div class="col">
249:                     <h2 class="page-title">数据集管理</h2>
250:                 </div>
251:                 <div class="col-auto">
252:                     <div class="btn-group" role="group">
253:                         <button class="btn btn-primary" id="add-dataset-btn">上传ZIP数据集</button>
254:                         <button class="btn btn-success" id="import-local-dataset-btn">服务器数据集</button>
255:                         <button class="btn btn-info" id="convert-coco-btn">COCO格式JSON转换</button>
256:                     </div>
257:                 </div>
258:             </div>
259:         </div>
260:         <div class="alert alert-info ...">提示...</div>
265:         <div class="table-responsive">
266:             <table class="table table-striped table-hover">
267:                 <thead> ...表头... </thead>
281:                 <tbody id="datasets-table-body">
282:                     <!-- 数据集列表将通过JavaScript动态加载 -->
283:                 </tbody>
284:             </table>
285:         </div>
286:     </template>
```
**套路拆解**（每个列表页通用）：
1. 头部：标题 + 右上角操作按钮（带 `id`，JS 绑定事件）
2. 提示条（可选）
3. **表格 `<tbody id="xxx-table-body">` 是空的**——里面的行完全由 JS 调接口后动态生成。**模板只画"空壳表格"，数据全靠 JS 填充**。这就是"前后端分离"在前端的体现：页面结构在 HTML，数据在 JSON。

### 3.4 以 `detection-template`（421 行）看表单页套路

```html
440:                 <form id="detection-form" class="single-detection-form">
441:                     <div class="mb-3">
442:                         <label for="model-task-type" class="form-label">选择任务类型</label>
443:                         <select class="form-select" id="model-task-type" required>
444:                             <option value="detect">目标检测(Detection)</option>
...
452:                         <select class="form-select" id="model-select" required>
453:                             <option value="">请选择模型</option>
454:                             <!-- 模型选项将通过JavaScript动态加载 -->
```
▶ 第 440 行：表单 `id="detection-form"`。
▶ 第 443~448 行：任务类型下拉框（detect/segment/pose/obb）——**静态选项写死在 HTML**。
▶ 第 452~455 行：模型下拉框——**动态加载**：选项由 JS 调 `/api/models/` 接口后逐个塞进去（所以初始只有"请选择模型"一个占位选项）。
💡 这个对比很有价值：**固定的写死，变化的动态**——这是所有动态页面的设计原则。

```html
464:                             <input type="range" class="form-range" min="0.1" max="1.0" step="0.05" value="0.25" id="conf-threshold">
465:                             <div class="text-center"><span id="conf-value">0.25</span></div>
```
▶ 第 464~465 行：滑块 + 数值显示（滑块移动时 JS 同步更新 `#conf-value` 文字）。

```html
498:                     <button type="submit" class="btn btn-primary">开始检测</button>
499:                 </form>
```
▶ 第 498 行：提交按钮——触发 `detection-form` 的 submit 事件（detection-manager.js 绑定，07 篇详解）。

---

## 四、脚本区（3040~3111 行）逐行 —— 加载顺序决定一切

```html
3040:     <!-- Bootstrap 5.3.x JS (提供 window.bootstrap 全局对象...) -->
3041:     <script src="static/libs/bootstrap.bundle.min.js"></script>
3042:     <!-- Chart.js 图表库 -->
3043:     <script src="static/libs/chart.min.js"></script>
```
▶ 第 3041 行：Bootstrap JS（弹窗/下拉/标签页组件）。注释说得很清楚：**提供 `window.bootstrap` 全局对象**，全站 33 处 Modal/Toast/Dropdown 依赖它。
▶ 第 3043 行：Chart.js（监控页图表用）。

```html
3044:     <!-- 内存管理器，必须最先加载 -->
3045:     <script src="static/js/memory-manager.js"></script>
3046:     <!-- 轮询管理器，用于管理API轮询 -->
3047:     <script src="static/js/polling_manager.js"></script>
3048:     <!-- 报警声音生成器 -->
3049:     <script src="static/js/alert-sound.js"></script>
3051:     <script src="static/js/alert-zone.js"></script>
3053:     <script src="static/js/alert-stats.js"></script>
3055:     <script src="static/js/trajectory.js"></script>
3057:     <script src="static/js/attention_tracker.js"></script>
3059:     <script src="static/js/streaming.js"></script>
3061:     <script src="static/js/directory-browser.js"></script>
3062:     <!-- 主JS文件 -->
3063:     <script src="static/js/main.js"></script>
```
▶ 第 3045~3061 行：基础工具库（按注释要求的顺序：memory-manager 必须最先）。
▶ 第 3063 行：**main.js 在这里加载**。⚠️ 注意：main.js 在功能模块**之前**加载，但它内部 `new TrainingManager()`（第 788~800 行）是在 `DOMContentLoaded` 回调里执行的——DOMContentLoaded 要等**所有**脚本都解析完才触发，所以此时 TrainingManager 类已经定义好了。**这就是"main.js 先加载却不报错"的原因**：类定义在解析阶段就绪，实例化延后到全部加载完毕。

```html
3065:     <script src="static/js/training-manager.js"></script>
3066:     <script src="static/js/dataset-manager.js"></script>
...
3075:     <script src="static/js/export-models.js"></script>
```
▶ 第 3065~3075 行：11 个功能模块。**每个文件的核心：定义一个"类"（如 `class DatasetManager`）**，main.js 第 788~800 行统一 `new` 成实例挂到 `window` 上（如 `window.datasetManager`）。

```html
3077:     <!-- 引入模态框 -->
3078:     <div id="modals-container"></div>
3079:     <script>
3080:         // 加载模态框
3081:         fetch('/static/modals.html')
3082:             .then(response => response.text())
3083:             .then(html => {
3084:                 document.getElementById('modals-container').innerHTML = html;
3085:             })
3086:             .catch(error => {
3087:                 console.error('Error loading modals.html:', error);
3088:             });
3089:     </script>
```
▶ 第 3078 行：占位 div。
▶ 第 3081~3085 行：**运行时加载 `modals.html`**（各功能通用的弹窗模板，如选择文件目录的模态框）塞进占位 div。用 fetch 动态加载而非写在 index.html 里——避免 index.html 过长。
💡 ⚠️ 坑点：这是异步加载，其他 JS 如果立即找 modals.html 里的元素会找不到。所以相关代码要么延迟执行，要么报错后重试。

```html
3090:     <script>
3091:         // 明暗主题切换
3092:         (function(){
3093:             var toggle = document.getElementById('theme-toggle');
3094:             if (!toggle) return;
```
▶ 第 3093~3094 行：找主题切换按钮——**但侧边栏里这个按钮被注释掉了（第 105~109 行）**，所以 `!toggle` → 直接 return，这段代码不生效。属于"功能留了、界面暂时隐藏"的常见处理。

```html
3101:             toggle.addEventListener('click', function() {
3102:                 var current = document.documentElement.getAttribute('data-bs-theme');
3103:                 var next = current === 'dark' ? 'light' : 'dark';
3104:                 document.documentElement.setAttribute('data-bs-theme', next);
3105:                 localStorage.setItem('tblr-theme', next);
3106:                 updateIcon();
3107:             });
```
▶ 第 3101~3107 行：点击切换明暗主题：改 `<html>` 的 `data-bs-theme` 属性（CSS 响应变化）+ 存 localStorage（下次打开记住）。

---

## 五、`main.js` 全量逐行（800 行）

> 已经讲过的部分（01 篇）：`isLoggedIn`（26~30）、`logout`（32~39）、`getCurrentUser`（42~115 的核心）、`authenticatedFetch`（303~326）。
> 本篇把**剩余全部**逐行讲完。

### 5.1 全局变量（1~16 行）

```javascript
1: // 全局变量
2: const API_URL = '/api';  // API路径
3: let currentPage = '';
4: let modal;
5: let DEBUG_MODE = false;  // 全局DEBUG模式开关
6: let currentUser = null; // 当前用户信息
```
▶ 第 2 行：**API 前缀常量**——所有接口调用的地址都以它开头（`${API_URL}/auth/users/me`）。
▶ 第 3 行：当前页面名（`loadPage` 用它判断"重复点击不加载"和"切页前清理"）。
▶ 第 4 行：全局模态框对象（Bootstrap Modal 实例）。
▶ 第 5 行：DEBUG 模式开关（控制台日志开关）。
▶ 第 6 行：当前用户信息（登录后填充）。

```javascript
9: window.goToUserManagement = function() {
10:     console.log('尝试直接进入用户管理页面...');
11:     if (currentUser && currentUser.role && currentUser.role.toLowerCase() === 'admin') {
12:         loadPage('user-management');
13:     } else {
14:         showAlert('您需要管理员权限才能访问用户管理功能', 'warning');
15:     }
16: };
```
▶ 第 9 行：挂到 `window` 上的全局函数（HTML 里 `onclick="goToUserManagement()"` 能直接调用）。
▶ 第 11~15 行：管理员才放行（前端防线），否则弹提示。

### 5.2 修改密码弹窗（117~204 行）

```javascript
118: function showChangePasswordModal() {
119:     const modalTitle = document.querySelector('#mainModal .modal-title');
120:     const modalBody = document.querySelector('#mainModal .modal-body');
121:     const modalSubmit = document.getElementById('modalSubmit');
122:     modalTitle.textContent = '修改密码';
123:     modalBody.innerHTML = `...改密表单 HTML...`;
141:     modalSubmit.textContent = '确认修改';
144:     modalSubmit.onclick = changePassword;
147:     modal.show();
148: }
```
▶ 第 119~121 行：`querySelector('#mainModal .modal-title')` = 找 mainModal 里的标题元素（CSS 选择器语法：id + 空格 + class）。
▶ 第 123 行：把弹窗内容区替换成改密表单（含三个输入框：当前密码/新密码/确认密码）。
▶ 第 144 行：**把确定按钮的点击事件指向 `changePassword` 函数**。
▶ 第 147 行：`modal.show()` = 显示弹窗。

```javascript
151: function changePassword() {
152:     const currentPassword = document.getElementById('current-password').value;
153:     const newPassword = document.getElementById('new-password').value;
154:     const confirmPassword = document.getElementById('confirm-password').value;
157:     if (!currentPassword || !newPassword || !confirmPassword) {
158:         showAlert('请填写所有字段', 'warning');
159:         return;
160:     }
162:     if (newPassword.length < 6) {
163:         showAlert('新密码长度至少为6个字符', 'warning');
164:         return;
165:     }
167:     if (newPassword !== confirmPassword) {
168:         showAlert('两次输入的新密码不一致', 'warning');
169:         return;
170:     }
```
▶ 第 152~154 行：读三个输入框的值。
▶ 第 157~170 行：**前端表单校验三层**：非空 → 长度 ≥ 6 → 两次一致。`return` 提前退出（不合格不发请求）。💡 前端校验只是"体验优化"，后端 Pydantic 还会再验一次（02 篇 schemas/user.py）。

```javascript
173:     const requestBody = {
174:         current_password: currentPassword,
175:         new_password: newPassword
176:     };
179:     authenticatedFetch(`${API_URL}/auth/users/me/password`, {
180:         method: 'PUT',
181:         headers: { 'Content-Type': 'application/json' },
184:         body: JSON.stringify(requestBody)
185:     })
186:     .then(response => {
187:         if (response.ok) {
188:             return response.json();
189:         } else if (response.status === 401) {
190:             throw new Error('当前密码不正确');
191:         }
192:         throw new Error('密码修改失败');
193:     })
194:     .then(() => {
195:         showAlert('密码修改成功，请重新登录', 'success');
196:         modal.hide();
197:         // 修改成功后强制退出登录
198:         logout();
199:     })
```
▶ 第 179~185 行：调 `PUT /api/auth/users/me/password`（02 篇 auth.py 第 120 行）。`JSON.stringify` 把 JS 对象转成 JSON 字符串。
▶ 第 186~193 行：401 = 当前密码错（映射成友好提示）；其他失败给通用提示。
▶ 第 194~199 行：成功后**强制重新登录**（`logout()` 清令牌跳登录页）——密码改了，旧会话理应作废。

```javascript
200:     .catch(error => {
201:         showAlert('错误: ' + error.message, 'danger');
202:         console.error('修改密码失败:', error);
203:     });
204: }
```

### 5.3 全局提示 showAlert（206~255 行）—— 页面右上角的气泡

```javascript
209: function showAlert(message, type, duration) {
210:     if (type === undefined) type = 'info';
211:     if (duration === undefined) duration = 4000;
213:     var container = document.getElementById('tabler-alert-container');
214:     if (!container) {
215:         container = document.createElement('div');
216:         container.id = 'tabler-alert-container';
217:         container.style.cssText = 'position: fixed; top: 20px; left: 50%; transform: translateX(-50%); z-index: 1080; max-width: 520px; min-width: 300px;';
218:         document.body.appendChild(container);
219:     }
```
▶ 第 210~211 行：参数默认值：类型默认 info（蓝色），时长默认 4 秒自动消失。
▶ 第 213 行：找全局容器（所有气泡都放这里，形成堆叠）。
▶ 第 214~219 行：**找不到就创建**：`createElement('div')` + 内联样式（固定在页面顶部居中，`z-index: 1080` = 压在所有元素上面）+ 追加到 body。

```javascript
221:     var icons = {
222:         success: 'bi-check-circle-fill',
223:         info: 'bi-info-circle-fill',
224:         warning: 'bi-exclamation-triangle-fill',
225:         danger: 'bi-x-circle-fill'
226:     };
228:     var alertEl = document.createElement('div');
229:     alertEl.className = 'alert alert-' + type + ' alert-dismissible fade show';
230:     alertEl.setAttribute('role', 'alert');
231:     alertEl.style.cssText = 'margin-bottom: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);';
232:     alertEl.innerHTML =
233:         '<div class="d-flex">' +
234:         '<div><i class="bi ' + (icons[type] || icons.info) + ' me-2"></i></div>' +
235:         '<div>' + message + '</div>' +
236:         '</div>' +
237:         '<a class="btn-close" data-bs-dismiss="alert" aria-label="close"></a>';
```
▶ 第 221~226 行：类型 → 图标的映射表。
▶ 第 229 行：`'alert alert-' + type` = 拼接 Bootstrap 的 alert 类（如 `alert-success` 绿色、`alert-danger` 红色）。
▶ 第 232~237 行：**用字符串拼 HTML**（老式 jQuery 风格，注意 `+` 拼接）。`(icons[type] || icons.info)` = 未知类型回退 info 图标。

```javascript
239:     container.appendChild(alertEl);
241:     if (duration > 0) {
242:         setTimeout(function() {
243:             if (alertEl.parentNode) {
244:                 alertEl.classList.remove('show');
245:                 setTimeout(function() {
246:                     if (alertEl.parentNode) {
247:                         alertEl.parentNode.removeChild(alertEl);
248:                     }
249:                 }, 150);
250:             }
251:         }, duration);
252:     }
253:     return alertEl;
254: }
```
▶ 第 241~252 行：**定时自动消失**：`setTimeout(回调, 毫秒)` = 到时执行。先去掉 `show` 类（触发淡出动画 150 毫秒），再彻底移除元素。⚠️ `parentNode` 判断 = 防"已被手动关闭后重复删除"报错。

### 5.4 全局确认框 showConfirm（257~300 行）—— 返回 Promise 的弹窗

```javascript
259: function showConfirm(message, title) {
260:     return new Promise(function(resolve) {
261:         var modalHtml = '...Bootstrap 模态框 HTML 字符串...';
278:         var modalEl = document.createElement('div');
279:         modalEl.innerHTML = modalHtml;
280:         var modalNode = modalEl.querySelector('.modal');
281:         document.body.appendChild(modalNode);
283:         var modal = new bootstrap.Modal(modalNode);
284:         var resolved = false;
286:         modalNode.querySelector('[data-confirm-ok]').addEventListener('click', function() {
287:             resolved = true;
288:             modal.hide();
289:         });
291:         modalNode.addEventListener('hidden.bs.modal', function() {
292:             if (modalNode.parentNode) {
293:                 modalNode.parentNode.removeChild(modalNode);
294:             }
295:             resolve(resolved);
296:         });
298:         modal.show();
299:     });
300: }
```
▶ 第 259~260 行：返回一个 Promise，**调用方用 `await showConfirm('确定删除？')` 等待用户点按钮**，得到 true/false。
▶ 第 278~281 行：动态创建弹窗节点（每次新建，用完销毁——避免和 mainModal 冲突）。
▶ 第 283 行：`new bootstrap.Modal(modalNode)` = 用 Bootstrap 初始化弹窗。
▶ 第 286~289 行：点"确定"→ 标记 resolved=true 并关闭。
▶ 第 291~296 行：`hidden.bs.modal` = Bootstrap 弹窗完全关闭后的事件 → 移除节点 + **resolve 出结果**（这就是"异步等待用户决定"的实现）。
▶ 第 284 行的 `resolved` 变量：被闭包捕获，点"取消"时保持 false。💡 **闭包**：内部函数能访问外部函数的变量——这里 `resolved` 就是靠闭包在"点击回调"和"关闭回调"之间共享。

### 5.5 DEBUG 工具（328~361 行）

```javascript
329: function loadDebugMode() {
330:     const savedDebugMode = localStorage.getItem('debugMode');
331:     DEBUG_MODE = savedDebugMode === 'true';
332: }
337: function saveDebugMode(debugMode) {
338:     DEBUG_MODE = debugMode;
339:     localStorage.setItem('debugMode', debugMode);
340: }
343: function log() { if (DEBUG_MODE) { console.log.apply(console, arguments); } }
350: function error() { if (DEBUG_MODE) { console.error.apply(console, arguments); } }
357: function warn() { if (DEBUG_MODE) { console.warn.apply(console, arguments); } }
```
▶ 第 329~332 行：从 localStorage 恢复 DEBUG 开关（存的是字符串 "true"/"false"，用 `=== 'true'` 转布尔）。
▶ 第 343~361 行：**包装的日志函数**——DEBUG 关着时静默，开着才打印。项目里所有 `log(...)` 调用都是这三个包装函数。💡 找 bug 技巧：设置页打开"调试模式"开关，控制台日志立刻丰富起来。

### 5.6 流媒体全局函数（363~433 行）

```javascript
364: window.startStream = function(streamId) {
365:     authenticatedFetch(`${API_URL}/streaming/start/${streamId}`, { method: 'POST' })
368:     .then(data => {
369:         if (data.success) {
370:             showAlert('流媒体启动成功！', 'success');
373:             if (typeof window.loadStreamsManagementList === 'function') { window.loadStreamsManagementList(); }
376:             if (typeof window.loadStreamsList === 'function') { window.loadStreamsList(); }
379:         } else {
380:             showAlert('启动失败: ' + (data.message || '未知错误'), 'danger');
381:         }
382:     })
```
▶ 第 364~386 行：启动流媒体：POST `/api/streaming/start/{id}`，成功后刷新两个列表。
▶ 第 373~377 行：`typeof window.xxx === 'function'` = **先检查函数存不存在再调用**（跨模块调用的防御写法——列表函数定义在 streaming.js，可能没加载）。

```javascript
388: window.stopStream = function(streamId) {...}   // 结构与 startStream 对称
412: window.deleteStream = async function(streamId) {
413:     if (await showConfirm('确定要删除这个流媒体吗？')) {
415:         authenticatedFetch(`${API_URL}/streaming/stop/${streamId}`, { method: 'POST' })
...
433: };
```
▶ 第 412~433 行：删除流媒体：**`await showConfirm(...)` 等用户确认**（5.4 节的用法示范），确认后调停止接口 + 刷新列表。

### 5.7 testApiEndpoints（436~470 行）—— 启动时的自检

```javascript
436: function testApiEndpoints() {
440:     authenticatedFetch(`${API_URL}/datasets/`)
441:         .then(response => { log('Datasets API status:', response.status); return response.json(); })
446:         .then(data => {
447:             log('Datasets API response:', data);
...
459:     authenticatedFetch(`${API_URL}/datasets/local-available`)
...
470: }
```
▶ 第 436~470 行：页面加载后自动调两个接口测试后端是否正常（DEBUG 模式可见输出）。**启动自检**：后端挂了这里立刻能发现。

### 5.8 DOMContentLoaded 主逻辑（473~572 行）

```javascript
473: document.addEventListener('DOMContentLoaded', function() {
474:     loadDebugMode();
476:     if (isLoggedIn()) {
477:         getCurrentUser();
482:         const changePasswordBtn = document.getElementById('change-password-btn');
483:         if (changePasswordBtn) { changePasswordBtn.addEventListener('click', showChangePasswordModal); }
488:         const logoutBtn = document.getElementById('logout-btn');
489:         if (logoutBtn) { logoutBtn.addEventListener('click', logout); }
492:     } else {
493:         window.location.href = '/login';
494:     }
```
▶ 第 473~494 行：页面就绪后的初始化（认证部分已在 01 篇详解）。

```javascript
497:     // 初始化Bootstrap模态框
498:     try {
499:         if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
500:             modal = new bootstrap.Modal(document.getElementById('mainModal'));
501:         } else {
502:             // Bootstrap未加载，跳过模态框初始化
505:             modal = { show: function() {...}, hide: function() {...} };
506:         }
507:     } catch (error) {
510:         error('初始化Bootstrap模态框失败:', error);
513:         modal = { show: function() {...}, hide: function() {...} };
514:     }
```
▶ 第 498~517 行：初始化全局弹窗对象。⚠️ 看这段**防御代码的价值**：Bootstrap 没加载/加载失败时，`modal` 会变成一个"假弹窗"（show/hide 只打警告）——**后续所有 `modal.show()` 调用不会因为 modal 是 undefined 而崩溃**。这就是"优雅降级"。

```javascript
519:     // 导航菜单点击事件
520:     document.querySelectorAll('.nav-link').forEach(link => {
521:         link.addEventListener('click', function(e) {
522:             e.preventDefault();
523:             const page = this.getAttribute('data-page');
524:             loadPage(page);
525:         });
526:     });
```
▶ 第 520 行：`querySelectorAll('.nav-link')` = 找**所有**带 nav-link 类的元素（侧边栏 11 个菜单）。
▶ 第 522 行：`e.preventDefault()` = 阻止 `<a href="#">` 的默认跳转。
▶ 第 523~524 行：**读 `data-page` → 调 loadPage**。这就是"菜单点击 → 页面切换"的机制（02 篇讲 index.html 时的那个钩子，在这里闭合）。

```javascript
529:     testApiEndpoints();
532:     const savedPage = localStorage.getItem('currentPage');
533:     if (savedPage) {
535:         loadPage(savedPage);
536:     } else {
537:         // 默认加载数据集页面
538:         loadPage('datasets');
539:     }
```
▶ 第 532~539 行：**刷新页面恢复上次所在页面**（localStorage 记忆）+ 首次访问默认进数据集页。

```javascript
541:     getBackendDebugMode();
547:     // 添加调试代码 - 5秒后检查COCO按钮是否存在并强制绑定事件
548:     setTimeout(function() {
549:         log('DEBUG: 检查COCO按钮并强制绑定事件');
550:         const cocoButton = document.getElementById('import-coco-dataset-btn');
551:         if (cocoButton) {
555:             window.showCocoModal = function() {...};
562:             cocoButton.onclick = window.showCocoModal;
565:             cocoButton.setAttribute('onclick', 'return window.showCocoModal();');
567:         } else {
568:             error('DEBUG: 5秒后仍未找到COCO按钮');
569:         }
570:     }, 5000);
```
▶ 第 548~571 行：**延时 5 秒后的兜底绑定**——COCO 按钮事件绑不上（历史遗留：模板动态加载时序问题），用 setTimeout 等页面渲染完再强制绑一次。属于"历史补丁"，新手可以理解为：**动态渲染的页面元素，事件绑定时机不可靠时，用延时重试兜底**。

### 5.9 loadPage —— 页面切换心脏（583~733 行）

```javascript
584: function loadPage(page) {
585:     if (currentPage === page) return;
```
▶ 第 585 行：**重复点击同一页面直接返回**（不重复加载）。

```javascript
587:     // 在切换页面之前清理当前页面的资源
588:     if (currentPage === 'training' && typeof stopTrainingTasksAutoRefresh === 'function') {
589:         stopTrainingTasksAutoRefresh();
590:     }
593:     if (currentPage === 'video' && typeof window.videoProcessor !== 'undefined') {
595:         if (window.videoProcessor.isDetecting) {
596:             window.videoProcessor.stopRealTimeDetection();
597:         }
600:         if (window.PollingManager) {
601:             window.PollingManager.clearAllPolls();
602:         }
603:     }
606:     if (currentPage === 'video' && typeof window.streamDetector !== 'undefined') {
607:         if (window.streamDetector.isDetecting) {
608:             window.streamDetector.stopDetection();
609:         }
610:     }
```
▶ 第 588~610 行：**切页前清理**——离开训练页停掉轮询、离开视频页停掉检测线程。💡 重要设计：**后台任务在切页时必须清理，否则页面不在了定时器还在跑（浪费 + 报错）**。

```javascript
613:     currentPage = page;
616:     localStorage.setItem('currentPage', page);
620:     document.querySelectorAll('.nav-link').forEach(link => {
621:         if (link.getAttribute('data-page') === page) {
622:             link.classList.add('active');
623:         } else {
624:             link.classList.remove('active');
625:         }
626:     });
```
▶ 第 613~617 行：更新全局变量 + 存 localStorage（刷新恢复用）。
▶ 第 620~626 行：**高亮当前菜单**：当前页对应的菜单加 `active` 类（变蓝），其他去掉。

```javascript
628:     // 获取页面模板
629:     const template = document.getElementById(`${page}-template`);
630:     if (!template) return;
633:     // 加载页面内容
634:     const pageContent = document.getElementById('page-content');
635:     pageContent.innerHTML = template.innerHTML;
```
▶ 第 629 行：**模板名 = 页面名 + "-template"**（`${page}-template` 模板字符串）。找不到模板（如 tracking）就 `return`——但注意 `currentPage` 已经改过了，菜单会高亮，内容区保持原样。⚠️ 这就是 tracking 页"点了没反应"的代码级解释。
▶ 第 634~635 行：**把模板内容整个塞进 `#page-content`**——页面切换的核心动作。`innerHTML` = 元素内部 HTML（替换旧内容）。

```javascript
637:     // 根据页面类型加载数据和绑定事件
638:     switch (page) {
639:         case 'datasets':
640:             if (typeof window.datasetManager !== 'undefined') {
641:                 window.datasetManager.loadDatasets();
642:                 window.datasetManager.bindDatasetEvents();
643:             }
644:             break;
```
▶ 第 638~644 行：**分发器**——每个页面 case 调用对应模块的两个方法：`loadXxx()`（拉数据渲染列表）+ `bindXxxEvents()`（绑定按钮事件）。`typeof` 检查 = 模块未加载时静默跳过。

其余 case 结构相同（645~732 行）：

| case | 调用的模块方法 | 详情见 |
|---|---|---|
| models | `modelManager.loadModels()` + `bindModelEvents()` | 05 篇 |
| training | `trainingManager.loadTrainingTasks()` + `bindTrainingEvents()` | 06 篇 |
| detection | `detectionManager.loadDetectionForm()` + `bindDetectionEvents()` | 07 篇 |
| opencv | `opencvTools.loadOpenCVPage()` + `bindOpenCVEvents()` | 09 篇 |
| video | `videoProcessor.loadVideoPage()` + `bindVideoEvents()` | 10 篇 |
| annotation | `onlineAnnotation.loadAnnotationPage()` + `bindAnnotationEvents()` | 08 篇 |
| settings | `loadSettingsPage()` + `bindSettingsEvents()`（本文件内函数） | — |
| user-management | 管理员才 `userManager.loadUserManagementPage()`（688~723 行），否则显示"权限不足" | 11 篇 |
| monitoring | `monitoring.initMonitoringPage()` + `bindEventListeners()` | 11 篇 |

```javascript
691:         case 'user-management':
693:             if (typeof window.userManager !== 'undefined') {
694:                 // 使用增强的角色检测逻辑来判断是否是管理员
695:                 let isAdmin = false;
696:                 if (currentUser && currentUser.role) {
697:                     if (typeof currentUser.role === 'string') {
698:                         isAdmin = currentUser.role.toLowerCase() === 'admin';
699:                     } else if (typeof currentUser.role === 'object') {
700:                         if (currentUser.role.value) {
701:                             isAdmin = currentUser.role.value.toLowerCase() === 'admin';
702:                         } else if (currentUser.role.name) {
703:                             isAdmin = currentUser.role.name.toLowerCase() === 'admin';
704:                         }
705:                     }
706:                 }
711:                 if (isAdmin) {
712:                     window.userManager.loadUserManagementPage();
713:                     window.userManager.bindUserManagementEvents();
714:                 } else {
716:                     pageContent.innerHTML = `<div class="text-center py-5"><h2>权限不足</h2>...</div>`;
717:                 }
718:             }
```
▶ 第 695~706 行：**兼容两种 role 格式**的判断（字符串 "admin" 或对象 {value:"admin"}）——历史版本 role 可能是对象，这里做了兼容。
▶ 第 711~717 行：非管理员直接把内容区替换成"权限不足"页面（前端第二道防线；后端还有第三道）。

### 5.10 设置页函数（735~784 行）

```javascript
738: function bindSettingsEvents() {
740:     const saveBtn = document.getElementById('saveSettingsBtn');
741:     if (saveBtn) {
742:         saveBtn.addEventListener('click', function() {
743:             const debugModeToggle = document.getElementById('debugModeToggle');
744:             if (debugModeToggle) {
745:                 const newDebugMode = debugModeToggle.checked;
746:                 saveDebugMode(newDebugMode);
749:                 showSettingsSaveMessage(`DEBUG模式已${newDebugMode ? '启用' : '禁用'}`);
750:             }
751:         });
752:     }
753: }
```
▶ 第 740~752 行：设置页"保存"按钮 → 读复选框状态（`.checked`）→ 存 localStorage。

```javascript
771: function getBackendDebugMode() {
772:     if (DEBUG_MODE) {
773:         authenticatedFetch(`${API_URL}/settings/debug-mode`)
776:             .then(data => { log(`后端DEBUG模式状态: ${data.debug_mode}`); })
780:             .catch(err => { error('获取后端DEBUG模式状态失败:', err); });
781:     }
782: }
```
▶ 第 771~783 行：前端 DEBUG 开启时顺便查后端 DEBUG 状态（settings.py 的接口，11 篇详）。

### 5.11 模块实例化（786~800 行）—— 全局对象初始化

```javascript
788: document.addEventListener('DOMContentLoaded', function() {
790:     window.trainingManager = new TrainingManager();
791:     window.datasetManager = new DatasetManager();
792:     window.modelManager = new ModelManager();
793:     window.userManager = new UserManager();
794:     window.opencvTools = new OpenCVTools();
795:     window.videoProcessor = new VideoProcessor();
796:     window.onlineAnnotation = new OnlineAnnotation();
797:     window.detectionManager = new DetectionManager();
798:     window.settingsManager = new SettingsManager();
799:     window.exportModelsManager = new ExportModelsManager();
800: });
```
▶ 第 790~799 行：**把所有功能模块类实例化并挂到 window 上**——为什么挂 window？因为 loadPage 的 switch 里用 `window.datasetManager.loadDatasets()`，而 HTML 事件属性（`onclick="window.xxx()"`）也需要全局可访问。
▶ 时序：这些类在 3065~3075 行的脚本里定义（类定义 = 声明，不执行）。DOMContentLoaded 触发时所有类已定义，`new` 成功。
💡 这就是整个前端架构的接线图：
```
index.html 菜单 → main.js loadPage → window.xxxManager 方法 → authenticatedFetch → 后端 API
```

---

## 六、验证任务（动手做）

1. **观察模板机制**：F12 → Elements → 找 `#page-content`，点几个菜单，观察它的 innerHTML 如何被替换
2. **观察菜单高亮**：点"训练管理"，看侧边栏对应菜单 `<a>` 元素 class 里多了什么（`active`）
3. **验证 localStorage**：Application → Local Storage → 找 `currentPage`，点不同页面后刷新浏览器——页面停在最后点的那个
4. **找模块实例**：F12 Console 输入 `window.datasetManager`，回车——能看到 DatasetManager 实例的所有方法；再输入 `window.trainingManager`
5. **实验：让 tracking 页有反应**（可选挑战）：在 main.js 的 switch 里加 `case 'tracking':` 调 `window.streaming` 或自写逻辑，刷新后点"目标追踪"
6. **DEBUG 日志实验**：设置页打开调试模式 → Console 日志明显变多

---

## 七、本篇小结

| 知识点 | 一句话 |
|---|---|
| 页面切换 | 菜单 `data-page` → `loadPage()` → 模板内容塞进 `#page-content` |
| 模板命名 | `<页面名>-template`，21 个模板 = 21 个页面 |
| 数据渲染 | 表格 `<tbody>` 是空的，JS 调接口后动态生成行 |
| 模块化 | 每个功能一个类（TrainingManager 等），main.js 统一 `new` 挂 window |
| 脚本顺序 | 基础库 → main.js → 功能模块；实例化延后到 DOMContentLoaded |
| 切页清理 | 轮询/检测等后台任务在 loadPage 前部清理 |
| 权限前端防线 | `admin-only` 隐藏 + loadPage 内二次校验（后端还有第三道） |
