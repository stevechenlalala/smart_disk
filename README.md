# 灵阅智评 —— 基于蓝心大模型及多模态技术的教学智能助手

> 灵阅赋能，智评万千 —— 让 “AI” 读懂教育的 “爱”

> 一个专注服务教学评估场景的 AI 赋能系统，支持 OCR 识别、试卷批改与教学大纲总结，面向教师与教研机构。

## 📚 项目成员

陈立、陈佳程、曹家铭

## 📝 作品概述

“灵阅智评”是一款基于 **蓝心大模型** 与 **多模态技术** 的教学智能助手，服务对象为中小学及教育机构教师。项目聚焦于教学资源管理、试卷智能批改与学情分析三大核心应用场景。

系统围绕教育场景中存在的关键问题——如资源分散、批改效率低、反馈滞后、数据孤岛等——提供一站式智能解决方案。

**核心功能包括：**

- ✨ 教学资源的统一管理与调用
- ✨ 试卷上传后的图文智能识别（OCR + 多模态理解）
- ✨ 结合 70B 大模型的精准自动批改
- ✨ 个性化学情报告自动生成
- ✨ 百度网盘 API 集成，实现资源自动同步

## 🧱 技术架构

| 模块         | 技术栈 / API 接入                      |
|--------------|----------------------------------------|
| 前端框架     | Vue 3 + Vite + Axios                   |
| 后端服务     | Python 3.10 + Flask + Requests         |
| 模型调用     | 蓝心大模型 API等                         |
| 文件管理     | 百度网盘开发者 API                     |
| 数据缓存     | Flask Session / 可选 Redis             |
| 核心能力     | OCR、结构化识别、内容推荐、多模态抽取 |

---

## 🚀 安装与启动方式

本项目为前后端分离架构，请分别进入对应目录进行安装与启动。


### 环境依赖要求
```bash
✅ Node.js v16+
✅ Python 3.10+
✅ pip, npm, Git 已预安装
✅ 前端推荐使用 VSCode 开发环境
```
Node.js下载链接：
```
https://nodejs.org/dist/v20.19.3/node-v20.19.3-x64.msi
```
python-3.10下载链接：
```
https://www.python.org/ftp/python/3.10.0/python-3.10.0-amd64.exe
```
⚠️ 第一次安装需要更改系统环境变量
### 📦 前端（Vue 3 + Vite）

```bash
# 1. 进入前端项目目录
cd front_end

# 2. 安装依赖
npm install

# 3. 安装额外依赖库
npm install fabric@5.3.0 --save
npm install axios

# 4. 启动开发服务器
npm run build
npm run dev

# 5. 打开浏览器访问前端页面（默认端口为 5173）
http://localhost:5173/
```
### 🛠 后端（Python 3.10.x）

```bash
# 1. 确保你位于 smart_disk-main 根目录（注意：不要进入 back_end 文件夹）
cd smart_disk-main

# 2. 使用 pip 安装后端所需依赖（Python 3.10）
pip install -r requirements.txt

# 3. 启动后端服务
python -m back_end.app

# 4. 后端启动后将在本地运行（端口由 app 内部配置决定）
# 示例访问地址（假设为 Flask 默认端口）：
http://localhost:5000/
```
⚠️ 启动时，确保你位于 smart_disk-main 根目录（注意：不要进入 back_end 文件夹）

### 🖥️ 备用演示方案（远程桌面）

如在本地运行环境中遇到问题，可使用 Windows 自带的“远程桌面连接（mstsc）”工具，连接至以下演示环境：

```
🌐 远程地址：101.34.87.19
👤 用户名：Administrator
🔐 密码：SmartDisk123
```

> 登录后可直接访问已部署的项目环境，无需本地运行配置。
> 建议通过 Windows 自带的“远程桌面连接”工具（mstsc）访问，登录后可直接查看项目部署效果。
    
现阶段为方便快速体验功能，我们临时保留了“🔧测试直接登录”按钮，可触发快速写入 Token 以进入核心页面，效果功能与扫码登录无异，欢迎测试体验！

---

## 🔍 前后端目录结构

### 📁 前端目录结构说明（front_end/）
```bash
front_end/
├── public/                      # 静态资源目录（如 favicon）
├── src/
│   ├── api/                     # 与后端交互的接口封装
│   │   └── index.js
│   ├── assets/                  # 样式资源目录
│   │   └── style.css
│   ├── components/              # 公共组件（如侧边栏）
│   │   └── Sidebar.vue
│   ├── directives/              # 自定义指令（如水波纹效果）
│   │   └── ripple.js
│   ├── router/                  # 路由配置与守卫逻辑
│   │   └── index.js
│   └── views/                   # 页面视图（核心功能页面）
│       ├── Annotator.vue       # 教案标注功能页面
│       ├── chat.vue            # 聊天/问答对话页面
│       ├── feedback.vue        # 用户反馈页面
│       ├── login.vue           # 登录页
│       ├── setting.vue         # 设置页
│       ├── share.vue           # 资源分享页
│       ├── SmartGrader.vue     # AI批改页面
│       └── workbench.vue       # 教学工作台主页
├── App.vue                     # 根组件
├── index.html                  # 主 HTML 页面入口
├── main.js                     # 应用入口文件
├── package.json                # 项目依赖配置
├── package-lock.json           # 锁定依赖版本
└── vite.config.js              # Vite 构建配置文件
```

### 📁 后端目录结构说明（back_end/）

```
back_end/
│
├── models/ # 数据结构定义
│ └── SmartGrader/
│     ├── exam_template.py # 定义题目区域 QuestionRegion、模板结构
│     ├── student_result.py # 定义学生答题结果 QuestionResult
│ └── init.py
│
├── services/ # 核心业务逻辑模块
│     └── SmartGrader/
│     ├── analysis_service.py # 借助因果推理的答题辅助分析模块
│     ├── multimodal_service.py # 多模态模型调用与答题理解
│     ├── preprocessing_service.py # 卷面图像拼接 + 区域提取
│     ├── report_service.py # 学生/教师报告生成
│     ├── SmartGraderGateway.py # 统一服务网关与流程管理
│     └── init.py
│     └── Chat/ #对话界面对应功能函数
|     ├── Netdisk_file_summary_service.py # 云盘资源摘要与索引
│     ├── Smart_file_search_service.py # 文件智能搜索
│     ├── Smart_organize_suggestion_service.py # 文件智能归档建议
│     ├── Summary_teaching_program_service.py # 教案总结与备课建议
│     └── user_common_query_service.py # 用户非指令自然语言对话
│     └── Feedback/ 
│     ├── init.py
│     ├── feedback_process_service.py #用户反馈功能后端
├── tools/ # 标注辅助工具
│ └── region_annotator.py # 教师图形标注工具（区域坐标生成）
│
├── utils/ # 工具类与模型 API 封装
│ └── SmartGrader/
│     ├── auth_util.py # 蓝心 API 鉴权
│     ├── data_utils.py # JSON / CSV 导入导出
│     ├── image_utils.py # 图像处理（合并、增强等）
│     ├── logger.py # 日志记录器（可扩展）
│     ├── large_model_client.py # 文本大模型接口（如蓝心70B）
│     ├── multimodal_client.py # 多模态模型接口（图+文本）
│     └── init.py
│ └── Chat/
│     ├── General_Functions.py # 通用函数库
│     ├── get_all_files.py # 文件遍历与资源采集
│     └── init.py
│ ├──auth_util.py #蓝心权鉴模块
│ ├──config.py #对话功能所有公共配置
├── app.py #  后端主服务入口（Flask Web 应用）
├── exam_runner.py #  多模态答题批量分析入口（图文题处理）
├── report_runner.py #  报告批量生成入口（学生+班级报告）
└── main.py #  临时测试脚本（调试用，可忽略）
```



---

## 🔮 未来开发预期（Roadmap）

为进一步提升平台智能化水平与用户体验，项目将持续拓展以下功能：

### 📦 百度网盘 API 集成
- 自动抓取用户指定的试卷文件（支持图片/PDF 等格式）；
- 批量下载并智能发起批改流程；
- 与 OCR 与题区识别模块联动，构建端到端云端试卷处理闭环。

### 🧠 用户画像与个性化推荐系统
- 基于用户操作行为、批改记录与资源使用频次，构建教师/学生画像；
- 利用蓝心大模型能力进行资源智能匹配与教学建议生成；
- 实现“千人千面”的教育资源推荐体验。

### 🎙️ 多模态交互支持
- 支持拍照识别上传试卷；
- 提供答题图像视觉分析，图像切割试卷范围 + 文本理解的 AI 辅助批改能力。

### 🔔 实时反馈机制（WebSocket）
- 构建后台任务推送机制，实时反馈批改状态；
- 支持学生/教师同步查看评分结果与批注建议。

### 🧑‍🏫 多角色用户与权限体系
- 管理端支持：超级管理员 / 教师 / 学生多角色分级；
- 实现教学资源的分级共享与访问控制。


更多功能持续设计与开发中，欢迎提出建议或参与贡献 🙌

---
### 🖼️ 复赛海报
<p align="center">
  <img src="复赛海报.png" alt="复赛海报" style="max-width: 100%; height: auto;" />
</p>

---
# 灵阅智评 - 用户系统与数据库说明

## 🆕 更新内容（2025年8月）

本次更新重点构建了完整的用户身份系统，支持多种登录方式、百度扫码授权及账户信息管理：

### ✅ 新增功能模块：

#### 1. 用户注册与登录（普通方式）
- 支持账号注册，自动写入数据库 `sh_user` 表
- 密码采用 `bcrypt` 加密存储
- 支持账号密码登录校验，返回角色、昵称信息

#### 2. 百度扫码登录（OAuth Device Flow）
- 用户通过百度网盘扫码授权
- 第一次扫码会自动创建游客临时账号（`baidu_时间戳` 命名）
- 后续登录将自动识别已绑定的百度 openid 并登录

#### 3. 用户信息管理（设置页面）
- 获取当前账号与昵称
- 修改昵称
- 修改密码（校验旧密码）
- 百度账号绑定/解绑检测
- 新增“注销账号”功能：输入密码后可永久删除账号

---

## 🛠 数据库配置说明（MySQL 8.0）

### ✅ 数据库信息

| 参数         | 值            |
|--------------|-----------------|
| Host         | `localhost`     |
| Port         | `3306`          |
| User         | `root`          |
| Password     | `123456`        |
| Database     | `db_smartdisk`  |

### ✅ 启动与导入方法

#### （一）启动 MySQL 服务（Windows）

1. 以**管理员身份**打开命令提示符（CMD）
2. 启动 MySQL：

```bash
net start mysql80
```

如果服务名不同（不是 `mysql80`），可在服务管理器中确认或使用：

```bash
sc query state= all | findstr /i "mysql"
```

---

#### （二）导入数据库结构

方法一：使用 Workbench 导入 SQL 文件：

- 打开 MySQL Workbench
- 连接数据库（使用上方账号信息）
- 选择菜单：`File > Open SQL Script`，打开 `DB_smartdisk.sql`
- 点击运行按钮（闪电图标）

方法二：命令行导入：

```bash
mysql -u root -p123456 < DB_smartdisk.sql
```

---

## 🗂 数据库表结构简述

### 表：`sh_user`

| 字段名         | 类型        | 描述                    |
|----------------|-------------|-------------------------|
| id             | BIGINT      | 自增主键                |
| account_number | VARCHAR(16) | 用户账号                |
| password       | VARCHAR(64) | 加密密码（bcrypt）      |
| nickname       | VARCHAR(32) | 用户昵称                |
| sign_in_time   | DATETIME    | 注册时间                |
| user_status    | TINYINT     | 状态（默认 0 正常）     |
| role           | ENUM        | 用户角色（默认 teacher）|
| baidu_id       | VARCHAR(64) | 百度绑定 openid         |

### 表：`sh_admin`

| 字段名         | 类型        | 描述           |
|----------------|-------------|----------------|
| id             | BIGINT      | 主键           |
| account_number | VARCHAR(16) | 管理员账号     |
| password       | VARCHAR(64) | 密码（加密）   |
| name           | VARCHAR(32) | 管理员名称     |
| created_at     | DATETIME    | 创建时间       |

---

## 🚀 后端启动（Flask）

### ✅ 依赖安装

```bash
pip install flask flask-mysqldb flask-cors flask-bcrypt requests
```

### ✅ 启动后端服务

```bash
python app.py
```

确保 `app.py` 中的 MySQL 配置为：

```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '123456'
app.config['MYSQL_DB'] = 'db_smartdisk'
```

---

## 💻 前端登录系统说明

### 页面功能：

- `login.vue`
  - 普通账号密码登录
  - 百度扫码登录（成功跳转 `/chat`）
- `setting.vue`
  - 昵称修改、密码修改
  - 百度账号绑定状态展示
  - 注销账号（输入密码后删除账户）

### 本地运行方式：

```bash
npm install
npm run dev
```

---

## 🔐 安全提示

- 所有密码均通过 bcrypt 加密
