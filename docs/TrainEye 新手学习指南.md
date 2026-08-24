# TrainEye 新手学习指南（零基础版）

> 你是技术小白？没关系。这份指南假设你**完全不懂**编程、Python、前端、数据库和 AI。
> 我们像拼乐高一样，一步步把 TrainEye 拆开，再装回去。
> 总共 **5 个阶段、20 个章节（任务）**，每个章节约 30~60 分钟，学完一个阶段你会非常有成就感。

---

## 学习前必读：这个项目到底是什么？（3 分钟）

**TrainEye 是一个"教电脑看东西"的平台。**

想象一下：你想让电脑在监控画面里认出"人"和"车"。电脑不会天生认识，你需要：

1. 给它**大量图片**，并在图片上**画出人和车**（这就是"数据标注"，标注好的人和车就是"训练数据"）
2. 让它**学习**这些图片里的规律（这就是"模型训练"，学出来的东西叫"模型"，可以理解为"老师的经验"）
3. 学完之后，再给它**新图片**，它能自己说出"这里有人、这里有车"（这就是"推理检测"）

TrainEye 就是把这三件事做成了一个**网站**，你在浏览器里点鼠标就能完成全流程，不用写代码。

| 生活比喻 | 专业名词 | 在 TrainEye 里的位置 |
|---|---|---|
| 给图片画框 | 数据标注 | 在线标注模块 |
| 收集整理图片 | 数据集管理 | 数据集管理模块 |
| 让电脑学习 | 模型训练 | 训练管理模块 |
| 考电脑 | 推理/检测 | 模型测试模块 |

**技术上是如何实现的？** TrainEye 是一个"前后端分离"的网站：
- **后端**（Python 写的服务程序）：负责思考、算数、存取数据
- **前端**（HTML/JavaScript 写的网页）：负责让你看得见、点得动
- **数据库**（PostgreSQL）：负责记住所有东西（账号、图片路径、训练记录等）

你现在不用全部理解，第 5 章会详细讲。先开始吧！

---

# 阶段一：把项目跑起来（第 1~3 章）

## 第 1 章 认识你电脑上的"零件"和这个项目的文件夹

### 学习目标
- 认识几个必备软件的名字（后面要用）
- 知道 TrainEye 每个文件夹大概放什么

### 大白话讲解

**先认识三个软件**（你现在可以不用装，第 2 章教装）：

1. **Python**：一门编程语言，就像"英语"。TrainEye 后端就是用 Python 写的。电脑不会说英语，但装了解释器就能执行 Python 代码了。
2. **PostgreSQL**：一个"超级 Excel"，专业叫**数据库**。能存上亿条数据还不卡。TrainEye 的所有记录（账号、数据集、训练任务）都存在这里。
3. **VS Code**：一个"高级记事本"，用来**看和改代码**。它能把代码染成五颜六色，方便阅读。

**再看 TrainEye 的文件夹**（打开项目根目录，对照着看）：

| 文件夹/文件 | 是什么 | 比喻 |
|---|---|---|
| `app/` | 项目的核心代码全在这 | 汽车的发动机舱 |
| `app/main.py` | 程序的总入口（开机按钮） | 引擎开关 |
| `app/api/endpoints/` | 网站的"服务窗口"，每个文件管一类功能 | 银行柜台（19 个窗口） |
| `app/services/` | 干活的"业务逻辑"，真正的计算发生在这 | 柜台后面的工作人员 |
| `app/crud/` | 操作数据库的代码（增删改查） | 记账员 |
| `app/models/` | 数据库表格的"图纸" | 记账本模板 |
| `app/static/` | 前端网页文件（HTML/CSS/JS） | 汽车外观和内饰 |
| `app/static/index.html` | 主页面 | 展厅大门 |
| `app/static/js/` | 前端逻辑（31 个 JS 文件） | 展厅里的按钮和电梯 |
| `requirements.txt` | 需要的第三方库清单 | 购物清单 |
| `run.py` / `start.py` | 启动脚本 | 点火钥匙 |
| `.env` | 配置文件（数据库密码等） | 车钥匙信息 |
| `venv/` | 虚拟环境（项目专属的 Python 环境） | 独立小房间，不污染全局 |

### 动手任务
1. 打开文件管理器，进入 `D:\PythonProjects\TrainEye`
2. 用 VS Code 打开这个文件夹（文件 → 打开文件夹）
3. 在 VS Code 左侧逐个点开文件夹，对照上面的表格"踩点"

### 自测
- 前端文件放在哪个文件夹？后端接口放在哪个文件夹？
- 登录账号密码存在哪里（文件/数据库）？—— 答案是数据库，`app/models/user.py` 是它的"图纸"。

---

## 第 2 章 安装必备工具（跟着做就行）

### 学习目标
- 装好 Python 3.12、PostgreSQL、VS Code、Git

### 大白话讲解

安装软件就像装手机 App，只是要从官网下载。注意：**版本必须对**，Python 装 3.12（不是 3.13，防止兼容问题）。

### 动手任务（按顺序）

**1. 安装 Python 3.12**
- 打开 https://www.python.org/downloads/ ，下载 Python 3.12.x 的 Windows 安装包
- 安装时**务必勾选** "Add python.exe to PATH"（这行字的意思是让电脑全局认识 python 命令）
- 验证：按 `Win + R` 输入 `cmd` 回车，输入 `python --version`，看到 `Python 3.12.x` 即成功

**2. 安装 PostgreSQL**
- 打开 https://www.postgresql.org/download/windows/ 下载安装
- 安装时记得你设置的 `postgres` 用户密码（下面第 3 章要用）
- 验证：开始菜单搜索 "pgAdmin"，能打开即可

**3. 安装 VS Code**
- 打开 https://code.visualstudio.com/ 下载安装
- 装好后在 VS Code 里安装中文插件（扩展 → 搜索 "Chinese" → 安装 "中文（简体）语言包"）
- 顺便装 Python 插件（扩展 → 搜索 "Python" → 安装）

**4. 安装 Git**（版本管理工具，以后改代码不怕改坏）
- 打开 https://git-scm.com/download/win 下载安装，一路"下一步"即可

### 自测
- 能在 cmd 里运行 `python --version` 吗？
- 能打开 pgAdmin 吗？

---

## 第 3 章 第一次把 TrainEye 跑起来（最有成就感的一章）

### 学习目标
- 创建数据库
- 用项目自带的 `启动.bat` 完成首次初始化并启动

### 大白话讲解

程序跑起来需要三件事：**数据库就绪 → 装齐依赖 → 启动服务**。启动后，你的电脑就变成了一个小网站服务器，浏览器访问 `http://localhost:9000` 就能打开它（localhost = 你本机，9000 = 端口号，像门牌号）。

### 动手任务

**第 1 步：创建数据库**
1. 打开 pgAdmin（PostgreSQL 的管理界面）
2. 在左侧 "Servers" → 右键 → 连接你安装时的服务器
3. 右键 "Databases" → Create → Database，名称填 `yolov8_platform`
4. 打开项目根目录的 `.env` 文件，确认这几行（密码改成你安装 PostgreSQL 时设置的）：
   ```
   POSTGRES_SERVER=localhost
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=你的密码
   POSTGRES_DB=yolov8_platform
   ```

**第 2 步：一键初始化 + 启动**
1. 双击项目根目录的 `启动.bat`（第一次会下载大量依赖，需要 10~30 分钟，耐心等待）
2. 菜单选择 `2`（纯 CPU 环境，没独立显卡就选这个；有 NVIDIA 显卡想用 GPU 训练再选 1）
3. 初始化完成后选 `3` 启动系统
4. 打开浏览器访问 http://localhost:9000
5. 用 `admin` / `admin@123` 登录（登录后系统会要求改密码）

> 也可以自己手动操作：先双击 `activate.bat` 激活环境，再执行 `python run.py`。

### 涉及文件
- `启动.bat`（一键脚本：建虚拟环境→装依赖→初始化数据库→启动）
- `.env`（数据库连接信息）
- `run.py`（真正的启动脚本，看它的代码：先 `init_db()` 初始化数据库，再 `uvicorn.run(...)` 启动网站）

### 常见问题
- **访问不了 localhost:9000**：可能是初始化还没完成，看黑色命令行窗口的日志
- **报错连接不上数据库**：检查 `.env` 里的密码、数据库名是否正确
- **依赖装得很慢**：国内可给 pip 换清华镜像（以后再说，不影响学习）

### 自测
- 你能登录进 TrainEye 首页吗？左侧导航能看到几个模块？（应该能看到 11 个左右）

---

# 阶段二：打地基（第 4~8 章）

## 第 4 章 Python 快速入门（够用就行，不用学完一本书）

### 学习目标
- 能读懂 Python 的基础语法（后面看代码需要）
- 能写一个几行的 Python 小程序

### 大白话讲解

Python 是"最接近人话"的编程语言。你不需要精通，但**至少要能读懂**。用表格教你最核心的 7 个概念：

```python
# 1. 变量：给数据起名字（就像给宠物起名）
name = "小猫"
age = 3

# 2. 列表：一串数据（就像一排队列）
fruits = ["苹果", "香蕉", "橘子"]
print(fruits[0])        # 打印第一项：苹果（从 0 开始数！）

# 3. 字典：键值对（就像字典查词）
student = {"name": "小明", "age": 12}
print(student["name"])  # 打印：小明

# 4. 函数：把一段操作打包，随叫随用（就像菜谱）
def add(a, b):
    return a + b
result = add(1, 2)      # result = 3

# 5. 判断：如果……就……
if age >= 18:
    print("成年")
else:
    print("未成年")

# 6. 循环：重复做事（for 遍历列表）
for f in fruits:
    print(f)

# 7. import：引入别人写好的库（就像点外卖）
import os
print(os.getcwd())      # 打印当前所在目录
```

**对照阅读**：打开 `run.py`，现在你能看懂多少？`import os`、`import uvicorn`、`if __name__ == "__main__":`——其中 `if __name__ == "__main__"` 是 Python 的约定俗成："只有当我被直接运行时才执行下面代码"。

### 动手任务
1. 在 cmd 中输入 `python` 进入交互模式，逐行敲上面的例子，观察输出
2. 新建一个 `hello.py`，写一个函数打印 1 到 10 的平方，运行 `python hello.py`

### 自测
- `fruits[0]` 是第几个元素？
- `def` 关键字是干什么用的？

---

## 第 5 章 网站是怎么工作的？前端、后端、数据库的关系

### 学习目标
- 理解"前后端分离"架构
- 能画出 TrainEye 一次请求的完整路径

### 大白话讲解

**去饭店吃饭**是最好的比喻：

| 场景 | 比喻 | TrainEye 对应 |
|---|---|---|
| 你点菜 | 浏览器发请求 | 前端 JS 调用 `/api/xxx` 接口 |
| 菜单 | 前端页面 | `app/static/index.html` + `js/` |
| 服务员传话 | HTTP 协议（网址就是"菜单编号"） | FastAPI 路由 |
| 后厨做菜 | 后端业务逻辑 | `app/services/` |
| 厨师查库存 | 查数据库 | `app/crud/` + PostgreSQL |
| 记账员 | 数据库 | PostgreSQL |
| 上菜 | 返回 JSON 数据 | 前端 JS 渲染页面 |

**一次完整请求的旅程**（这是本项目最重要的流程图，请背下来）：

```
你在浏览器点"查看数据集列表"
  ↓
main.js 中的代码调用 authenticatedFetch('/api/datasets/')
  ↓
FastAPI 收到请求，检查你的登录令牌（JWT，见第 17 章）
  ↓
api/endpoints/datasets.py 中的路由函数开始处理（这是"服务窗口"）
  ↓
调用 services/dataset_service.py（这是"后厨"，真正的逻辑）
  ↓
调用 crud/crud_dataset.py（这是"记账员"，拼 SQL 查数据库）
  ↓
PostgreSQL 返回数据 → 层层返回
  ↓
前端 JS 收到 JSON 数据 → 画成表格显示在页面上
```

### 涉及文件（现在就打开看一眼，不要求看懂）
- `app/main.py`：`app.include_router(api_router, prefix="/api")` 这一行把 19 个接口模块全部挂载到 `/api` 前缀下
- `app/api/api.py`：看这 29 行，每行注册一个"服务窗口"
- `app/static/js/main.js`：`loadPage()` 函数负责切换页面

### 自测
- 假设你点击了"模型列表"，按顺序说出请求经过的 4 层（提示：endpoints → services → crud → 数据库）
- 前端调用的网址统一以什么开头？—— `/api`

---

## 第 6 章 数据库与 SQLAlchemy：数据是怎么存的

### 学习目标
- 理解"表"和"行"（数据库的基本单位）
- 知道 SQLAlchemy 是"用 Python 操作数据库的翻译官"

### 大白话讲解

**数据库就是多张 Excel 表格**。TrainEye 有 10 张表：

| 表（Excel 文件） | 里面记什么 |
|---|---|
| `users` | 用户（账号、密码哈希、角色） |
| `datasets` | 数据集（路径、类别数、图片数） |
| `models` | 模型（文件名、任务类型、来源） |
| `training_tasks` | 训练任务（用了哪个数据集、训练到第几轮） |
| `annotation_projects` / `annotation_images` | 标注项目和标注的图片 |
| `detection_tasks` | 检测任务记录 |
| `audit_logs` | 谁在什么时间做了什么操作（审计日志） |
| `revoked_tokens` | 已注销的登录令牌 |
| `role_permissions` | 角色权限 |

**SQLAlchemy 是什么？** 数据库说自己的语言叫 SQL（结构化查询语言，比如 `SELECT * FROM users`）。SQLAlchemy 就是"翻译官"，让你用 Python 写：
```python
db.query(User).filter(User.username == "admin").first()
```
它帮你翻译成 SQL 去查数据库。好处：不用记 SQL 语法，代码也更安全。

**"图纸"（ORM 模型）**：`app/models/user.py` 定义了 `User` 类，每个类 = 一张表，类的每个属性 = 表格的一列。`app/db/init_db.py` 负责照图纸把表建出来。

### 涉及文件
- `app/models/`（10 个文件 = 10 张表的图纸）
- `app/crud/`（每个文件 = 给某张表"增删改查"的工具包）
- `app/db/session.py`（怎么连接数据库）
- `app/db/init_db.py`（建表 + 创建默认 admin 账号）

### 动手任务（使用 pgAdmin，可视化体验）
1. 打开 pgAdmin，连上数据库 `yolov8_platform`
2. 展开 Tables，找到 `users` 表，右键 → View Data → 看看有没有 admin 用户
3. 右键 → Query Tool，输入 `SELECT username, role FROM users;` 点击执行（这就是 SQL！）

### 自测
- SQLAlchemy 的作用是什么？用一句话说。
- 用户表里存的是明文密码吗？（不是，是哈希值，第 17 章讲）

---

## 第 7 章 前端基础：HTML、CSS、JavaScript、jQuery

### 学习目标
- 能区分 HTML/CSS/JS 各自的职责
- 能看懂本项目前端 JS 的核心模式

### 大白话讲解

网页由三种语言组成，就像盖房子：

| 语言 | 职责 | 比喻 |
|---|---|---|
| HTML | 结构（有什么东西） | 房子的承重墙和房间布局 |
| CSS | 样式（好不好看） | 装修、刷漆 |
| JavaScript | 行为（点击后干什么） | 房子里的水电和电梯 |
| jQuery | 一个让 JS 写起来更省力的工具库 | 装修队的工具箱 |

**本项目前端特点**：没有用现代前端框架（Vue/React），而是"老式但简单"的方式：
- 所有页面都写在 `app/static/index.html` 一个文件里，用 `<template>` 标签装 21 个"页面片段"
- `js/main.js` 的 `loadPage(pageName)` 函数：点菜单 → 找到对应的 `<template>` → 把它复制到页面主体位置 → 再加载对应的 JS 模块

```html
<!-- index.html 里的大致模样（示意，不用管细节） -->
<template data-page="datasets">
    ...数据集页面的 HTML...
</template>
<template data-page="training">
    ...训练页面的 HTML...
</template>
```

**JS 模块命名规律**：`xxx-manager.js` 就对应 `xxx` 功能模块（如 `training-manager.js` 管训练页）。打开 `training-manager.js`，你会看到大量 `$.ajax({...})` 或 `fetch(...)` 调用 —— 这就是"打电话给后端"的动作。

### 动手任务
1. 打开浏览器登录 TrainEye，按 `F12` 打开开发者工具，切到 "Console"（控制台）
2. 点击"数据集"菜单，观察控制台输出的日志（JS 代码里写了很多 console.log）
3. 切到 "Network"（网络）标签，再点一次菜单，观察发出去的请求，点开一个，看它返回的 JSON 数据 —— 这就是前端拿到后用来画页面的数据！

### 自测
- HTML、CSS、JS 分别管什么？
- 前端调接口的网址前缀是什么？在 Network 里验证一下。

---

## 第 8 章 Bootstrap / Tabler：为什么界面这么好看

### 学习目标
- 知道 Bootstrap 是什么
- 知道 Tabler 是什么，两者关系

### 大白话讲解

**Bootstrap** 是最流行的"CSS 样式库"：别人把常用的按钮、表格、弹窗样式都写好打包了，你只要在 HTML 里加 `class="btn btn-primary"` 这样的标记，它就自动变好看，不用自己写样式。就像**预制菜**：买回来热一下就能上桌。

**Tabler** 是**基于 Bootstrap 做的一套"管理后台模板"**——专门给内部管理系统用的皮肤，自带侧边栏、导航、卡片等成套样式。TrainEye 用的是 Tabler 1.4（基于 Bootstrap 5.3.7）。

在代码里的体现：
```html
<!-- Tabler/Bootstrap 的类名直接写在 HTML 里 -->
<button class="btn btn-primary">训练</button>
<button class="btn btn-danger">删除</button>
```
`btn` = 按钮基础样式，`btn-primary` = 蓝色主题，`btn-danger` = 红色警告主题。**不用记，查文档就行**。

### 涉及文件
- `app/static/libs/`（tabler、bootstrap、jquery、chart.js 等第三方库，不用改动）
- 打开 `app/static/index.html`，搜 `class="btn `，看看样式类名怎么用的

### 动手任务
用浏览器开发者工具体验：在"训练管理"页面找一个蓝色按钮，右键 → 检查（Inspect），能看到它的 `class` 属性里写着 `btn btn-primary`。把 `btn-primary` 改成 `btn-danger` 回车，按钮变红了！刷新页面恢复。**这就是 Bootstrap 魔法**。

### 自测
- 想把一个按钮变成红色，class 里加什么？—— `btn-danger`
- Tabler 和 Bootstrap 是什么关系？

---

# 阶段三：AI 核心概念（第 9~12 章）

## 第 9 章 什么是机器学习、深度学习、YOLO？

### 学习目标
- 用生活例子理解 AI 三兄弟：机器学习 → 深度学习 → YOLO
- 知道"训练"和"推理"的本质区别

### 大白话讲解

**机器学习**：不写死规则，让电脑自己从例子中"总结经验"。
- 传统方法：写规则"身高 > 170 且 体重 > 70 → 大人"（写不完）
- 机器学习：给 10 万条"身高体重 → 大人/小孩"的例子，电脑自己总结规律

**深度学习**：机器学习的一种，用"神经网络"（模仿大脑神经元的层层计算结构）学习，处理图片视频特别厉害。

**YOLO**：深度学习里专门做"目标检测"的明星算法家族（You Only Look Once，只看一眼）。**一眼就能在图片里找出所有目标及位置**。已更新到 YOLO11、YOLO26。TrainEye 支持 YOLOv8 / YOLO11 / YOLO26。

**两个关键状态（务必分清）**：
| | 训练 (Training) | 推理 (Inference/Detection) |
|---|---|---|
| 干什么 | 让模型从数据中学习 | 用学好的模型预测新图片 |
| 消耗 | 非常耗算力（小时~天） | 很快（毫秒级） |
| 产物 | 生成 `.pt` 模型文件 | 输出框和类别 |
| 比喻 | 学生复习备考 | 学生考试答题 |

### 涉及文件（略读即可）
- `app/services/training_service.py`（训练：把数据集喂给 Ultralytics 的 `model.train(...)`）
- `app/services/detection_service.py`（推理：`model.predict(...)`）
- 根目录的 `yolo11n.pt`、`yolov8n.pt`（n = nano 微型版，预训练好的现成模型，可直接拿来检测，也可作为训练的起点）

### 自测
- 训练和推理哪个更花时间？产物分别是什么？
- YOLO 是干什么的算法？

---

## 第 10 章 数据标注：教电脑的第一步

### 学习目标
- 理解 YOLO 标注格式（txt 文件里那串数字是什么意思）
- 在 TrainEye 里完成一次真实标注

### 大白话讲解

**标注 = 给图片里的目标画框并告诉电脑它是什么。**

YOLO 的标注文件是**每张图片配一个同名 .txt 文件**，每行表示一个目标：
```
类别ID 中心点x(比例) 中心点y(比例) 宽(比例) 高(比例)
```
例如图片宽 1000 像素，一个"人"的框中心在 (500, 300)，宽 200，高 400，则写：
```
0 0.5 0.3 0.2 0.4
```
- 第一个数 `0` 是类别编号（0 = classes.txt 里的第一类）
- 后面四个数都是**比例**（0~1 之间），这样图片尺寸怎么变都不影响标注

**TrainEye 数据集的标准目录结构**（记住它，第 11 章要用）：
```
dataset/
├── classes.txt      # 类别名字，一行一个
├── data.yaml        # 可选的配置文件（没有会自动生成）
├── train/images/    # 训练图片
├── train/labels/    # 对应的标注文件
├── val/images/      # 验证图片（陪电脑练习的"模拟考"）
├── val/labels/
└── test/images/     # 可选（最终"期末考试"）
    └── test/labels/
```

### 动手任务（在 TrainEye 里真实标一次）
1. 找 10 张图片（小猫小狗照片就行）放到一个文件夹，压缩成 ZIP
2. 登录平台 → **在线标注** → 新建项目 → 上传 ZIP → 创建标注项目
3. 进入标注界面，左侧创建类别（如 cat、dog），然后画框标注，保存
4. 标注完成后，**导出为系统数据集**（导出的就是上面那个标准目录结构！）
5. 到 **数据集管理** 页面，应该能看到刚导出的数据集，还能做"比例分割"（把图片按 train/val/test 分配）

### 涉及文件
- `app/api/endpoints/annotation.py`、`app/services/annotation_service.py`（标注后端逻辑）
- `app/static/js/annotation*.js`（标注画布等前端逻辑）
- `app/schemas/annotation.py`（标注数据格式定义）

### 自测
- YOLO 的标注文件里第一个数字代表什么？后面四个数字是像素还是比例？
- train 和 val 有什么区别？

---

## 第 11 章 模型训练：点一次"训练"按钮背后发生了什么

### 学习目标
- 看懂训练页面的每个参数（epochs、batch 等）
- 理解训练服务端代码的大致流程

### 大白话讲解

训练页面的参数，用"学生备考"来理解：

| 参数 | 含义 | 比喻 |
|---|---|---|
| epochs（轮数） | 把整个数据集学几遍 | 复习几轮 |
| batch size（批次） | 一次看几张图再更新一次经验 | 一次做几道题再对答案 |
| image size | 图片缩放尺寸（越大越慢越准） | 答题卡的清晰度 |
| learning rate（学习率） | 每次修正经验的步子大小 | 订正笔记的力度 |
| 预训练模型 | 从别人训练好的模型继续学（迁移学习） | 请学霸当起点 |

**点击"开始训练"后，服务端流程**（对照 `training_service.py`）：
1. 检查数据集、模型、硬件资源是否可用
2. 组装 Ultralytics 的配置（epochs、batch、lr 等）
3. 启动**子进程**运行 `model.train(...)` —— 注意是子进程！训练很耗时，不能让主网站进程卡住
4. 同时启动**进程监控线程**（`process_monitor.py`）盯住训练进程的输出日志
5. 前端轮询（`polling_manager.js` 每隔几秒问一次）显示进度
6. 训练结束，自动保存模型到 `app/static/models/`，并记录到数据库

### 动手任务（体验一次真实训练）
1. 确保你已经有一个数据集（第 10 章导出的，或用 `datasets_import/` 里的示例）
2. 模型管理 → 确认有 `yolov8n.pt`（根目录有，可以上传）
3. 训练管理 → 新建训练任务：选择数据集、模型 yolov8n.pt，epochs 设 **3**（学习用，几秒钟就完），batch 8，image size 640
4. 开始训练，观察"训练日志"里的进度条和 loss（损失值，越大说明越"错"）
5. 训练完成后，在模型管理里能看到新生成的模型文件
6. 进阶：访问 http://localhost:6006 看 TensorBoard 曲线（训练的可视化报表）

### 涉及文件
- `app/api/endpoints/training.py`（接口）
- `app/services/training_service.py`（核心业务，重点读注释）
- `app/services/process_monitor.py`（进程监控）
- `app/static/js/training-manager.js` + `polling_manager.js`（前端）

### 常见问题
- **训练特别慢**：CPU 环境正常现象，epochs 少一点、image size 小一点
- **报错显存不足**：batch size 调小

### 自测
- epochs=3 表示什么意思？batch size 调大有什么代价（显存）？
- 训练为什么要用子进程？

---

## 第 12 章 模型测试与检测：让训练成果发挥价值

### 学习目标
- 用训练好的模型检测图片
- 理解置信度阈值和 IoU 阈值

### 大白话讲解

检测 = 拿训练好的模型（.pt 文件）对新图片"考试"。结果画框 + 标注类别和**置信度**（confidence，电脑对答案的自信程度，0~1）。

两个重要参数：
- **置信度阈值**（conf）：低于这个自信程度的检测结果直接扔掉。设 0.5 = 只保留 50% 以上自信的结果。
- **IoU 阈值**（nms）：同一目标画了多个重叠框时，删除重叠度过高的冗余框。IoU = 两个框重合面积 / 两框合并面积。

**模型缓存**（`model_cache.py`）：检测时模型要加载进内存，很费时间。TrainEye 用 LRU 缓存（最多保留 3 个模型），同一模型只加载一次，不用了自动释放 GPU 内存。检测完的图片存在 `app/static/results/`。

### 动手任务
1. 模型测试 → 上传一张有猫狗的图片 → 选择 yolov8n.pt → 检测
2. 把置信度阈值从 0.25 调到 0.8，再测一次，看结果框少了没
3. 试试**视频检测**（上传一段视频，后台逐帧检测）
4. 试试**对比测试**：同时选 yolov8n.pt 和 yolo11n.pt 检测同一批图，看对比结果

### 涉及文件
- `app/api/endpoints/detection.py`（SSE 流式检测就在这里）
- `app/services/detection_service.py`（检测核心逻辑）
- `app/services/model_cache.py`（模型缓存）
- `app/static/js/detection-manager.js`

### 自测
- 置信度阈值调高，检测框变多变少？
- 模型缓存是干什么的？为什么重要？

---

# 阶段四：深入源码（第 13~17 章）

> 从现在开始，你要"读代码"了。不用每行都懂，**跟着注释看主流程**就行。

## 第 13 章 阅读源码第一课：端到端走通"一个请求"

### 学习目标
- 选一个最简单接口，从 URL 追到数据库，全链路读懂

### 大白话讲解

推荐从**监控接口**入手，因为它最简单。打开 `app/api/endpoints/monitoring.py`，你会看到类似这样的结构（以实际代码为准）：

```python
@router.get("/system")
def get_system_info(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return system_monitor.get_system_info()
```

**逐词拆解**（这是 FastAPI 的核心语法）：
- `@router.get("/system")`：装饰器，声明"这是个 GET 请求接口，地址是 /api/monitoring/system"
- `def 函数名(...)`：处理函数，进来一个请求就执行一次
- `Depends(get_db)`：依赖注入，自动提供一个数据库会话 —— 相当于"系统自动帮你把数据库连接准备好递过来"
- `Depends(get_current_active_user)`：先检查登录状态，没登录直接拒绝
- `return ...`：返回的数据自动变成 JSON 发给前端

**完整链路**（对着代码走一遍）：
```
GET /api/monitoring/system
  → api.py 找到 monitoring 模块（prefix="/monitoring"）
  → monitoring.py 路由函数
  → services/monitoring_service.py 的 system_monitor
  → 返回 CPU/内存数据 JSON
```

### 动手任务
1. 打开 `app/api/endpoints/monitoring.py`，找到 `@router.get(...)` 的每一行，数数有几个接口
2. 打开 `app/api/api.py`，找到 `monitoring.router` 注册在哪一行，确认 URL 前缀
3. 用浏览器访问 `http://localhost:9000/api/monitoring/system`（没登录会报 401，这是好事——说明认证生效了；登录后打开 Network 里能看到带 token 的请求，复制 token 加 ?token=xxx 再访问试试）

### 自测
- `Depends` 起什么作用？
- 为什么直接访问接口会报 401？

---

## 第 14 章 后端三层架构：endpoints → services → crud

### 学习目标
- 理解为什么代码要分三层，每层干什么
- 能画出任意功能模块的三层对应关系

### 大白话讲解

**分层的目的：把"门口接待"、"内部干活"、"记账"分开，哪层坏了只改哪层。**

| 层 | 职责 | 不允许做的事 | 比喻 |
|---|---|---|---|
| endpoints（路由层） | 接请求、传参数、返回结果 | 不能写复杂业务逻辑 | 前台接待 |
| services（服务层） | 业务规则、计算、调用其他服务 | 尽量不直接碰 SQL | 后厨 |
| crud（数据层） | 就是增删改查数据库 | 不做业务判断 | 记账员 |

**对照练习**：以"训练任务"为例，打开这三个文件：
- `app/api/endpoints/training.py` → 找创建训练的接口，看它调用哪个 service
- `app/services/training_service.py` → 找创建任务的函数，看它调用哪个 crud
- `app/crud/crud_training_task.py` → 找 `create` 函数（大概率是几行 `db.add()` + `db.commit()`）

你会发现：**接口函数都很短**，真正的逻辑都在 service；crud 更短，基本就是数据库增删改查。

### 动图式自测
用箭头把以下六个文件连成"三层结构"：
`endpoints/datasets.py`、`services/dataset_service.py`、`crud/crud_dataset.py`、`endpoints/training.py`、`services/training_service.py`、`crud/crud_training_task.py`

答案：前三个一组（数据集），后三个一组（训练），组内顺序是 endpoints → services → crud。

---

## 第 15 章 前端 SPA 机制：index.html 的秘密

### 学习目标
- 理解 SPA 概念
- 读懂 main.js 的 loadPage 流程

### 大白话讲解

**SPA（单页应用）**：传统网站点菜单会刷新整个页面；SPA 只在**一个页面**内切换内容，不刷新。像"单间病房里的隔断"，拉开不同帘子看到不同科室。

**main.js 的核心**：
1. 左侧菜单每个按钮带 `data-page="xxx"` 属性（HTML 的自定义属性）
2. 点击 → `loadPage('xxx')`
3. 去 `index.html` 里找 `<template data-page="xxx">` 的模板
4. 把模板内容注入到 `#page-content` 区域
5. 执行该页面需要的初始化 JS

```html
<!-- 菜单按钮（示意） -->
<li><a href="#" data-page="datasets">数据集管理</a></li>
```

**注意**：页面切换后，界面上的"数据列表"都是 JS 再去调 `/api/...` 接口动态生成的。**前端只是个壳，数据全在后端**。

### 动手任务
1. 在 `app/static/index.html` 里搜索 `data-page=`，数数有几个页面模板（应该约 21 个）
2. 打开 `app/static/js/main.js`，找到 `loadPage` 函数，用上面 5 步流程对照注释阅读
3. 浏览器 F12 → Elements 面板，点菜单切换页面，观察 `#page-content` 区域内容的变化（重点看 Network 标签里每次切换发了什么请求）

### 自测
- 切页面时，浏览器刷新了整个页面吗？（没有，看 Network 里没有 html 请求）
- 21 个 template 对应 README 里说的几个功能模块？（11 个一级模块，有些模块有多个 template）

---

## 第 16 章 进阶服务解剖：训练服务、模型缓存、SSE 流式检测

### 学习目标
- 读懂三个"高级零件"的设计思想（不用抠细节）

### 大白话讲解

**1. 训练服务（training_service.py）—— 断点续训**
- 训练可能跑几天，中途断电怎么办？
- 机制：训练时把"当前进度"记录到数据库（epoch、best.pt 路径等）；再次启动时，检测到已有进度 → `resume_training` 接着上次的 epoch 继续，不从头再来。
- 阅读提示：搜索 `resume` 关键字。

**2. 模型缓存（model_cache.py）—— LRU 是什么**
- LRU = Least Recently Used（最久没用的先淘汰）。类似食堂座位：只有 3 个座位，新来的人坐下，最久没吃饭的人被请走。
- 为什么重要：模型加载到 GPU 很慢还很占显存。缓存让"常用模型"只加载一次，检测速度大幅提升；淘汰时 `del model` + `torch.cuda.empty_cache()` 释放显存。
- 阅读提示：搜索 `LRU` 或 `cache`，看 `get` / `put` / `evict`。

**3. SSE 流式检测（detection.py）—— 实时视频的秘密**
- 传统方式：每帧请求一次接口，慢且重复加载模型。
- SSE：建立一条长连接，服务器持续把帧推给浏览器，模型只加载一次。
- 对比 WebSocket：SSE 是单向（服务器→浏览器），实现简单，正好适合"检测结果推送"。
- 阅读提示：打开 `detection.py` 搜索 `stream-detect` 或 `StreamingResponse`。

### 动手任务
- 在 `training_service.py` 里搜索 `resume`，把相关代码读 10 分钟，写一句注释总结它的逻辑（写在笔记里）
- 在 `model_cache.py` 里找到"淘汰模型"的代码，标注出来

### 自测
- LRU 缓存最多缓存几个模型？淘汰时做什么操作？
- SSE 和传统逐帧请求相比，最大的优势是什么？

---

## 第 17 章 用户认证与安全：JWT、RBAC、审计日志

### 学习目标
- 理解 JWT 令牌原理
- 知道 admin 和普通用户的权限区别

### 大白话讲解

**JWT（令牌）—— 相当于"临时入场券"**
1. 登录时：输入密码 → 服务器核对 → 发给你一串加密字符串（JWT 令牌），里面包含你的用户名和过期时间
2. 之后每次请求：前端在请求头里带上 `Authorization: Bearer <令牌>`
3. 服务器解密令牌 → 知道你是谁 → 放行

**流程全在 `app/api/deps.py`**：
- `create_access_token()`：登录成功时发令牌
- `get_current_user()`：解密令牌，查用户，查令牌是否被吊销
- `get_current_active_user()`：再检查账号是否启用
- `get_current_admin_user()`：再检查是否管理员

**RBAC（角色权限控制）**：不同角色能干不同的事。TrainEye 有两级：admin 全部权限；普通用户看 `_OPERATOR_PERMISSIONS` 白名单（datasets/models/training 等模块的读写）。审计日志接口（audit）只有 admin 能看。

**密码安全**：数据库不存明文密码，存的是哈希值（`pbkdf2_sha256` 单向加密，猜不回去）。

### 动手任务
1. 浏览器 F12 → Network → 登录一次，找到登录请求，看返回的 `access_token`
2. 随便点一个功能请求，看请求头里的 `Authorization: Bearer xxx`
3. 用 admin 账号创建"普通用户"（用户管理模块），登录普通用户，对比可用的菜单
4. 打开 pgAdmin，看 `users` 表的 `hashed_password` 字段——是不是看不懂的乱码？这就是哈希

### 自测
- 令牌过期了服务器会返回什么状态码？（401）
- 谁可以查看审计日志？为什么？

---

# 阶段五：进阶与实战（第 18~20 章）

## 第 18 章 Docker 部署：把你的网站装进集装箱

### 学习目标
- 理解 Docker 的核心概念（镜像、容器）
- 会运行 docker-compose 启动项目

### 大白话讲解

**Docker = 把整套环境（Python、依赖、代码）打包成一个"集装箱"**。别人拿到箱子，不需要装环境，一条命令就能跑。

| 概念 | 比喻 | 本项目文件 |
|---|---|---|
| 镜像 (Image) | 集装箱的设计图纸 | `Dockerfile` |
| 容器 (Container) | 按图纸造出来的箱子（正在运行的实例） | — |
| Docker Compose | 同时指挥多个箱子的调度员 | `docker-compose.yml` |

**本项目两个镜像**：
- `Dockerfile`（CPU 版）
- `Dockerfile.gpu`（GPU 版，需要宿主机装 NVIDIA Container Toolkit）

### 动手任务
1. 安装 Docker Desktop（https://www.docker.com/products/docker-desktop/）
2. 打开 `docker-compose.yml` 读注释，看它启动了哪两个服务（应该是 web + postgres）
3. 在项目目录运行：
   ```
   docker compose up -d
   ```
4. 浏览器访问 http://localhost:8000 （注意 Docker 部署的端口是 8000，本地跑是 9000）
5. 阅读 `deploy/DOCKER_DEPLOYMENT.md` 了解细节

### 常见问题
- **端口冲突**：改 docker-compose.yml 里的端口映射 `8000:9000`
- **数据不持久**：看 compose 里的 volume 挂载配置

### 自测
- 镜像和容器是什么关系？
- Docker 部署和本地跑有什么区别？（环境隔离，不用自己装 Python 依赖）

---

## 第 19 章 GPU、CUDA 与性能优化

### 学习目标
- 理解 GPU 为什么快、CUDA 是什么
- 知道怎么检查自己的环境能不能用 GPU

### 大白话讲解

**GPU（显卡）= 专门为"并行计算"设计的算力**。训练神经网络要做海量重复计算，GPU 有几千个计算单元同时算，比 CPU 快几十倍。CUDA 是 NVIDIA 提供的"让 Python 用上 GPU"的工具包。华为昇腾 NPU 是另一个生态（本项目通过 `torch_npu` 支持，仅 Linux）。

**版本匹配是新手最容易踩的坑**：Python 版本、torch 版本、CUDA 版本、显卡驱动必须互相匹配。建议：
1. 打开 `requirements.txt`，里面 torch 相关依赖是注释掉的（注释 = 以 `#` 开头，不生效），说明 torch 要按你的环境单独装
2. 检查 GPU：cmd 里运行 `nvidia-smi`，看顶部 CUDA 版本
3. 装对版本：https://pytorch.org/get-started/locally/ 选你的环境复制安装命令

### 动手任务
1. cmd 运行 `nvidia-smi`——没有这个命令说明没有 NVIDIA 驱动/显卡
2. 登录 TrainEye → 系统监控 → 看 GPU 区域是否显示（有显卡的话）
3. 训练一个任务，对比 CPU 和 GPU 的耗时差异（有 GPU 的话，可以先用 CPU 版本环境，再按官网装 GPU 版 torch）
4. 阅读 `deploy/GPU_SETUP.md`

### 自测
- 没有 NVIDIA 显卡能跑 TrainEye 吗？（能，用 CPU，就是慢）
- `nvidia-smi` 是干什么的命令？

---

## 第 20 章 毕业设计：动手改 TrainEye（第一个小作业）

### 学习目标
- 综合运用前面所有知识，完成一次真实改动

### 作业（三选一，从易到难）

**作业 A：给系统改个名字（最简单）**
1. 搜索所有 "TrainEye" 出现的位置（`grep` 或 VS Code 全局搜索）
2. 找到 `app/main.py` 里的 `settings.PROJECT_NAME`，以及 `.env` 文件
3. 把名字改成 "MyAI 训练平台"，重启系统，看浏览器标题和首页变化
4. 思考：为什么改一个名字要改这么多地方？（答案：前后端都有显示，硬编码 vs 配置）

**作业 B：给数据集接口加一个"备注"字段（进阶）**
1. `app/models/dataset.py`：加一个 `remark` 列
2. `app/schemas/dataset.py`：请求/响应里加 `remark`
3. `app/services/dataset_service.py` 或 `crud`：创建/更新时处理 remark
4. 前端 `dataset-manager.js`：加一个输入框
5. 重启 → 测试整个链路（这就是第 14 章三层架构的实际应用！）

**作业 C：写一个自己的计数算法（挑战）**
1. 阅读 `app/services/algorithm_registry.py` 的 `AlgorithmBase` 和 `AlgorithmRegistry`
2. 参考 `counting_service.py` 里已有的算法，注册一个"只统计置信度最高的 N 个目标"的算法
3. 在前端检测界面选择它，验证生效

### 完成后
1. 用 Git 提交你的改动（`git add .` → `git commit -m "我的第一个功能"`）
2. 在 README.md 或笔记里记录你的心得

---

# 附：学习路线图总览与建议

```
阶段一（第1-3章）: 跑起来      → 2~4 小时
阶段二（第4-8章）: 打地基      → 6~10 小时
阶段三（第9-12章）: AI 核心概念 → 4~6 小时（多实操）
阶段四（第13-17章）: 读源码    → 8~12 小时（放慢速度）
阶段五（第18-20章）: 进阶实战   → 6~10 小时
```

**给新手的 5 条忠告：**
1. **先跑起来，再搞懂**。看不懂不要停，先动手点按钮。
2. **阅读代码先读注释和函数名**，不用逐行。
3. **F12 开发者工具是你的好朋友**，看 Network 就知道请求发到哪了。
4. **遇到报错先读最后几行**，把它复制到搜索引擎。
5. **改代码前先备份或 commit**，改坏了能退回去。

**高频查阅文件清单：**
| 想了解什么 | 看哪个文件 |
|---|---|
| 有哪些接口 | `app/api/api.py` |
| 数据库怎么连接 | `app/db/session.py`、`.env` |
| 训练逻辑 | `app/services/training_service.py` |
| 检测逻辑 | `app/services/detection_service.py` |
| 认证逻辑 | `app/api/deps.py` |
| 前端怎么切页 | `app/static/js/main.js` + `index.html` |
| 页面长什么样 | `app/static/index.html`（21 个 template） |
| 启动流程 | `run.py` + `app/main.py` |

祝你学习愉快！任何一步卡住了，记住：**搜索引擎 + 报错日志 + 本指南** 三件套够用。
