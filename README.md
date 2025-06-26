# 🧠 教师智能批改系统（后端）· 开发文档

本项目为“基于蓝心大模型与多模态图像识别的教师批改助手”，此文档专供项目组内部使用，帮助后端开发成员理解目录结构、各模块职责与依赖关系。

---

## 📁 项目结构总览

```
back_end/
├── models/                # 数据结构（题目区域、学生结果等）
├── services/              # 各模块核心业务逻辑
├── tools/                 # 工具脚本（如教师区域框选）
├── utils/                 # 公共工具与API封装
├── resources/             # 运行期间生成的试卷数据
├── batch_run.py           # 全班学生批改入口（批量处理）
├── exam_runner.py         # 单学生分析入口（调试用）
├── report_run.py          # 分析报告生成入口
├── main.py                # 临时测试入口（可忽略）
```

---

## 🧱 模块功能详解

### 📦 `models/` — 数据结构定义

| 文件 | 说明 |
|------|------|
| `exam_template.py` | 定义题目区域 `QuestionRegion`、模板整体结构 |
| `student_result.py` | 定义每题解答结果 `QuestionResult`，学生总体结果 |

---

### ⚙️ `services/` — 业务逻辑模块

| 文件 | 功能 |
|------|------|
| `preprocessing_service.py` | 图像拼接与题目区域生成 |
| `multimodal_service.py`    | 多模态模型调用与答题理解 |
| `analysis_service.py`      | 错因归类分析辅助模块（可拓展） |
| `report_service.py`        | 文本报告生成（学生 + 教师） |

---

### 🛠️ `utils/` — 工具类 & API 封装

| 文件 | 功能说明 |
|------|----------|
| `auth_util.py`             | 蓝心 API 鉴权与签名 |
| `data_utils.py`            | JSON / CSV 导入导出 |
| `image_utils.py`           | 图像合并、绘制等基础处理 |
| `multimodal_client.py`     | 多模态模型调用封装 |
| `large_model_client.py`    | 文字模型调用封装（蓝心70B） |
| `logger.py`                | 统一日志输出（可拓展） |

---

### 🔧 `tools/` — 独立使用脚本

| 文件 | 功能 |
|------|------|
| `region_annotator.py` | 教师试卷区域标注图形工具，生成题目框坐标模板 |

---

### 🧪 根目录主程序

| 脚本 | 用途说明 |
|------|----------|
| `exam_runner.py`  | 单学生调试流程，便于开发阶段测试 |
| `batch_run.py`    | 全班学生试卷分析主入口 |
| `report_run.py`   | 报告生成（学生报告 + 班级总结） |

---

## 🔁 运行流程图

```mermaid
graph TD
A[region_annotator.py 教师框题目区域] --> B[exam_runner.py / batch_run.py 多模态分析]
B --> C[results_json/*.json 分析结果]
C --> D[report_run.py 报告生成（学生+教师）]
```

---

## 🚀 开发建议 & 调试指引

- 🔍 **调试单题目流程** → 使用 `exam_runner.py`
- 📊 **调试报告生成逻辑** → 修改 `report_service.py`
- 🧩 **错误类型归类扩展** → `student_result.py` + `analysis_service.py`
- 🖼️ **测试图像合成工具** → 独立调用 `image_utils.py`

---

## 🔮 后续建议开发功能

- ✅ 自动题型识别（由蓝心模型完成）
- 📈 支持教学图表分析（柱状图、雷达图等）
- 🌐 接入前后端平台（推荐 FastAPI）
- 📄 报告导出 PDF（样式排版）

---

## 🧭 项目协作约定

| 内容 | 说明 |
|------|------|
| 数据目录结构 | 所有考试放在 `resources/exam_xxxxx/` 目录下 |
| 必含文件夹 | `teacher_images/`, `students/`, `template/` |
| 学生图片命名 | `students/S202501/1.jpg` 按页命名，文件夹名为学号 |

---

# 🎓 Campus Trade Frontend（校园资源共享平台前端）
一个基于 Vue 3 + Vite + Composition API 构建的校园二手/学习资源交易平台前端，支持页面登录、对话交流、资源分享、问题反馈等功能。

## 🚀 技术栈
| 类别   | 技术                                            |
| ---- | --------------------------------------------- |
| 前端框架 | [Vue 3](https://vuejs.org/) (Composition API) |
| 构建工具 | [Vite](https://vitejs.dev/)                   |
| 状态管理 | Vue `ref` + 局部响应式                             |
| 组件库  | 自定义 CSS + scoped 样式模块                         |
| 路由   | `vue-router`                                  |
| 通信协议 | `fetch` 接口调用 REST API                         |
| 图片资源 | `public/images/` 目录静态托管                       |


## 📁 项目结构说明
```
school-trade-frontend/
├── public/                         # 静态资源目录
│   └── images/                    # 存放静态封面图片等资源
├── src/
│   ├── api/                        # 封装后端 API 请求（例如 login、share、feedback）
│   │   └── index.js
│   ├── assets/                     # 公共样式资源
│   │   └── style.css
│   ├── components/                 # 公共组件
│   │   ├── Sidebar.vue             # 侧边栏组件
│   │   └── ripple.js               # 自定义指令（波纹效果）
│   ├── views/                      # 页面视图
│   │   ├── login.vue               # 登录页（二维码方式）
│   │   ├── chat.vue                # 聊天对话页面（支持图片上传）
│   │   ├── share.vue               # 学习资料资源广场，分页浏览
│   │   └── feedback.vue            # 问题反馈页面（表单上传）
│   ├── router/
│   │   └── index.js                # Vue 路由定义
│   ├── App.vue                     # 根组件
│   └── main.js                     # 应用入口文件
├── index.html                      # 项目 HTML 模板
├── package.json                    # 项目信息及依赖描述
├── vite.config.js                  # Vite 配置文件
└── README.md                       # 项目说明文件（当前文件）
```
## 🛠️ 环境搭建与运行
✅ 安装依赖
请确保你已安装 Node.js (v16+)。
npm install

## 🚗 启动开发环境
npm run dev

## 📌 功能模块说明
| 页面            | 功能概述                                  |
| ------------- | ------------------------------------- |
| `/login`      | 二维码登录页（自动获取 device\_code 并查询 auth 状态） |
| `/chat`       | 用户对话交流，支持文字与图片上传                      |
| `/share`      | 资源展示广场，分页展示每页 8 条资源卡片                 |
| `/feedback`   | 用户问题反馈表单，填写信息并 POST 上传                |
| `Sidebar.vue` | 侧边栏导航组件，高亮当前项                         |

🔗 示例 API 调用（定义于 src/api/index.js）
// 获取登录二维码
export function getDeviceCode() {
  return fetch('/api/getDeviceCode').then(res => res.json())
}

// 提交反馈
export function submitFeedback(data) {
  return fetch('/api/submitFeedback', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
  }).then(res => res.json())
}


🧩 TODO（可扩展）
✅ 登录二维码状态监听

✅ 聊天上传图片显示

✅ 用户反馈表单提交

🔲 用户注册与认证

🔲 聊天消息历史记录

🔲 后台管理面板

