# 电影评论情感分析系统

基于BERT的中文电影评论情感分析与可视化系统

## 系统架构

- **前端**: Vue 3 + Element Plus + ECharts
- **后端**: Flask + PyTorch + BERT
- **数据库**: MySQL
- **AI模型**: BERT中文情感分析模型 (`uer/roberta-base-finetuned-jd-binary-chinese`)

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 16+
- MySQL 8.0+

### 安装步骤

#### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/movie-sentiment-analysis.git
cd movie-sentiment-analysis
```

#### 2. 后端设置

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境 (Windows)
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 下载BERT模型（首次运行会自动下载，或手动下载）
# 模型会自动从 Hugging Face 下载到 models/bert-chinese-sentiment/
# 如果网络受限，可以手动下载模型文件并放置到该目录
```

#### 3. 前端设置

```bash
cd frontend

# 安装依赖
npm install

# 或使用 yarn
yarn install
```

#### 4. 数据库设置

创建MySQL数据库并配置连接信息（在 `backend/app.py` 中）：

```sql
CREATE DATABASE movie_sentiment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 5. 启动项目

**使用 VS Code（推荐）**：
- 打开项目
- 按 `Ctrl+Shift+P` → `Tasks: Run Task` → `启动完整系统`

**或手动启动**：
```bash
# 终端1 - 启动后端
cd backend
venv\Scripts\activate
python app.py

# 终端2 - 启动前端
cd frontend
npm run dev
```

## 在 Visual Studio Code 中运行

### 方法一：使用 VS Code 任务（推荐）

1. 打开 VS Code，按 `Ctrl+Shift+P` 打开命令面板
2. 输入 `Tasks: Run Task`
3. 选择 `启动完整系统`
4. 系统会自动启动前端和后端服务

### 方法二：使用终端手动启动

#### 启动后端
```cmd
cd backend
venv\Scripts\activate
py app.py
```

#### 启动前端（新终端）
```cmd
cd frontend
npm run dev
```

### 方法三：使用批处理脚本

双击项目根目录的 `启动系统.bat` 文件

## 访问系统

- **前端地址**: http://localhost:5173
- **后端API**: http://localhost:5000
- **默认管理员账号**: admin / 123456

## 停止系统

- **VS Code**: 在终端面板点击垃圾桶图标停止任务
- **批处理**: 双击 `停止系统.bat` 文件
- **手动**: 在各个终端窗口按 `Ctrl+C`

## 项目结构

```
movie-sentiment-analysis/
├── backend/              # 后端代码
│   ├── venv/            # Python虚拟环境
│   ├── models/          # BERT模型文件
│   ├── app.py           # Flask主程序
│   ├── sentiment_analyzer.py  # 情感分析模块
│   └── requirements.txt # Python依赖
├── frontend/            # 前端代码
│   ├── src/            # Vue源代码
│   ├── public/         # 静态资源
│   └── package.json    # Node依赖
├── .vscode/            # VS Code配置
│   ├── tasks.json      # 任务配置
│   └── launch.json     # 调试配置
├── 启动系统.bat        # 启动脚本
├── 停止系统.bat        # 停止脚本
└── README.md           # 本文件
```

## 功能特性

- ✅ 用户注册/登录
- ✅ 电影浏览与搜索
- ✅ 评论提交与情感分析
- ✅ 情感趋势可视化
- ✅ 管理后台（用户/评论管理）
- ✅ 个人中心
- ✅ 数据导出

## 技术栈

### 前端
- Vue 3
- Vue Router
- Element Plus
- ECharts
- Axios

### 后端
- Flask
- PyTorch
- Transformers (BERT)
- PyMySQL
- Flask-JWT-Extended

### 数据库
- MySQL 8.0

## 注意事项

⚠️ **BERT模型文件**：由于模型文件较大（约400MB），未包含在Git仓库中。首次运行时，系统会自动从Hugging Face下载模型。如果下载失败，系统会自动降级到基于规则的情感分析器。

⚠️ **数据库配置**：请根据实际情况修改 `backend/app.py` 中的数据库连接信息。

⚠️ **端口占用**：确保5000端口（后端）和5173端口（前端）未被占用。

## 许可证

本项目仅供学习和研究使用。
