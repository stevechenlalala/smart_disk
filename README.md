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

## 🚀 安装与启动方式

本项目为前后端分离架构，请分别进入对应目录进行安装与启动。

---
### 环境依赖要求
```bash
✅ Node.js v16+
✅ Python 3.10+
✅ pip, npm, Git 已预安装
✅ 前端推荐使用 VSCode 开发环境
```

## 📦 前端（Vue 3 + Vite）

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

## 🛠 后端（Python 3.10）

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

### 📁 后端目录结构说明（back_end/）

```
back_end/
├── models/                # 数据结构（题目区域、学生结果等）
├── services/              # 各模块核心业务逻辑
├── tools/                 # 工具脚本（如教师区域框选）
├── utils/                 # 公共工具与API封装
├── resources/             # 运行期间生成的试卷数据
├── batch_run.py           # 全班学生批改入口（批量处理）
├── exam_runner.py         # 单学生分析入口（调试用）
├── report_runner.py          # 分析报告生成入口
├── main.py                # 临时测试入口（可忽略）
```


### 🖥️ 备用演示方案（远程桌面）

如在本地运行环境中遇到问题，可使用 Windows 自带的“远程桌面连接（mstsc）”工具，连接至以下演示环境：

🌐 远程地址：101.34.87.19
👤 用户名：Administrator
🔐 密码：SmartDisk123

> 登录后可直接访问已部署的项目环境，无需本地运行配置。

    建议通过 Windows 自带的“远程桌面连接”工具（mstsc）访问，登录后可直接查看项目部署效果。
---
### 🖼️ 复赛海报
<p align="center">
  <img src="复赛海报.png" alt="复赛海报" style="max-width: 100%; height: auto;" />
</p>

---


