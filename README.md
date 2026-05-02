<p align="center">
  <h1 align="center">🐴 CodeHarness</h1>
  <p align="center">
    <strong>Lightweight Multi-Backend AI Coding Agent Engine</strong>
  </p>
  <p align="center">
    <a href="#-简体中文">简体中文</a> ·
    <a href="#-繁體中文">繁體中文</a> ·
    <a href="#-english">English</a>
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Tests-32%20Passed-brightgreen.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Backends-3-orange.svg" alt="3 Backends">
</p>

---

<a id="-简体中文"></a>

## 🎉 项目介绍

**CodeHarness** 是一款轻量级、多后端AI编码Agent引擎，为开发者提供终端内的智能编码助手体验。

**解决的核心痛点：**
- 🔌 现有AI编码工具往往绑定单一LLM供应商，切换成本高
- 💰 缺乏直观的Token成本追踪，开发者难以控制API开销
- 🧩 大多数CLI编码工具不支持自定义工具扩展
- 📊 缺少会话管理和历史记录功能

**自研差异化亮点：**
- **三后端统一接口** — OpenAI / Anthropic / Ollama 一键切换，零学习成本
- **实时成本追踪** — 每次API调用精确计算费用，支持多模型费率
- **插件化架构** — 通过Python文件即可扩展自定义工具
- **项目感知** — 自动扫描项目结构，理解代码上下文
- **零依赖设计** — 仅需Python标准库 + requests，安装即用

---

## ✨ 核心特性

- 🔌 **多LLM后端支持** — OpenAI (GPT-4o/4/3.5)、Anthropic (Claude)、Ollama (本地模型)
- 💬 **交互式编码会话** — 上下文感知的多轮对话，支持会话保存与恢复
- 📁 **项目感知能力** — 自动扫描项目结构，读取关键文件，理解代码上下文
- 🔧 **内置工具系统** — 文件读写、终端命令执行、Git操作、代码搜索
- 💰 **Token成本实时追踪** — 精确计算每次API调用的费用，支持多模型费率
- 🧩 **插件扩展机制** — 通过Python文件定义自定义工具，无缝集成
- 📊 **会话历史管理** — 多会话支持，历史记录持久化存储
- ⚡ **零外部依赖** — 仅需 `requests`，安装即用，无环境陷阱
- 🛡️ **安全沙箱** — 内置危险命令检测，防止误操作

---

## 🚀 快速开始

### 环境要求

- Python 3.9 或更高版本
- pip 包管理器

### 安装

```bash
# 从PyPI安装（即将发布）
pip install codeharness

# 或从源码安装
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e .
```

### 配置API密钥

```bash
# 方式一：环境变量（推荐）
export OPENAI_API_KEY='your-openai-api-key'
export ANTHROPIC_API_KEY='your-anthropic-api-key'

# 方式二：配置文件
codeharness --init
# 然后编辑 ~/.codeharness/config.json
```

### 启动

```bash
# 交互模式
codeharness

# 使用Ollama本地模型（无需API密钥）
codeharness --backend ollama --model llama3

# 单次提问模式
codeharness --prompt "用Python写一个快速排序"

# 指定配置文件
codeharness --config ./my-config.json
```

---

## 📖 详细使用指南

### 交互式命令

在交互模式中，你可以使用以下命令：

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助信息 |
| `/status` | 查看当前Agent状态 |
| `/cost` | 查看成本统计 |
| `/backend <name>` | 切换LLM后端 |
| `/model <name>` | 切换模型 |
| `/models` | 列出可用模型 |
| `/session [title]` | 创建新会话 |
| `/sessions` | 查看历史会话 |
| `/clear` | 清空对话历史 |
| `/config` | 查看当前配置 |
| `/save` | 保存配置 |
| `/plugins` | 查看已加载插件 |
| `/quit` | 退出 |

### 使用示例

```
🐴> 帮我分析当前项目的代码结构
🤖 正在扫描项目...

🐴> 在src目录下找一个处理用户认证的函数
🤖 找到以下匹配结果...

🐴> 帮我重构这个函数，添加错误处理
🤖 这是重构后的代码...
```

### 配置文件说明

配置文件路径：`~/.codeharness/config.json` 或项目目录下 `.codeharness/config.json`

```json
{
  "backend": "openai",
  "model": "gpt-4o-mini",
  "max_tokens": 4096,
  "temperature": 0.7,
  "system_prompt": "你是一个专业的编码助手...",
  "cost_tracking": true,
  "backends": {
    "openai": {
      "api_key": "sk-...",
      "base_url": "https://api.openai.com/v1"
    },
    "ollama": {
      "base_url": "http://localhost:11434"
    }
  }
}
```

### 编写插件

在 `.codeharness/plugins/` 目录下创建Python文件：

```python
from codeharness.plugins import BasePlugin

class MyPlugin(BasePlugin):
    @property
    def name(self):
        return "my_plugin"

    @property
    def description(self):
        return "My custom plugin"

    def get_tool_definitions(self):
        return [{
            "type": "function",
            "function": {
                "name": "my_tool",
                "description": "My custom tool",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    }
                }
            }
        }]

    def execute_tool(self, tool_name, arguments):
        if tool_name == "my_tool":
            return f"Result: {arguments.get('query')}"
```

---

## 💡 设计思路与迭代规划

### 设计理念

CodeHarness 的核心设计理念是 **"轻量但不简陋"**：

1. **统一抽象层** — 通过 `BaseBackend` 抽象类统一不同LLM API的差异，让用户无需关心底层实现
2. **工具即插件** — 所有能力（文件操作、命令执行等）都以工具形式注册，可自由组合和扩展
3. **本地优先** — 会话数据、配置文件均存储在本地，保护用户隐私
4. **渐进式复杂度** — 简单场景开箱即用，复杂场景通过插件和配置灵活扩展

### 技术选型原因

- **Python** — 最广泛的开发者受众，丰富的生态，快速开发迭代
- **requests** — 唯一外部依赖，HTTP请求的事实标准
- **JSON配置** — 人类可读，易于版本管理，无需额外解析库

### 后续迭代计划

- [ ] 🔄 流式输出支持（Streaming）
- [ ] 🖼️ 多模态输入（图片理解）
- [ ] 📦 PyPI发布
- [ ] 🌐 Web UI界面
- [ ] 📝 Jupyter Notebook集成
- [ ] 🔄 MCP协议支持
- [ ] 🧪 更多内置工具（数据库操作、HTTP请求等）

---

## 📦 打包与部署指南

### 从源码安装

```bash
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e .
```

### 开发模式安装

```bash
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e ".[dev]"
pytest  # 运行测试
```

### 运行测试

```bash
cd CodeHarness
python -m pytest tests/ -v
```

### 兼容环境

| 环境 | 最低版本 |
|------|---------|
| Python | 3.9+ |
| OS | Windows / macOS / Linux |
| 依赖 | requests >= 2.28.0 |

---

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. Fork 本仓库
2. 创建功能分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

### 提交规范

遵循 Angular 提交规范：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

### Issue反馈

请使用 [GitHub Issues](https://github.com/gitstq/CodeHarness/issues) 提交Bug报告或功能建议。

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="-繁體中文"></a>

## 🎉 專案介紹

**CodeHarness** 是一款輕量級、多後端AI編碼Agent引擎，為開發者提供終端內的智慧編碼助手體驗。

**解決的核心痛點：**
- 🔌 現有AI編碼工具往往綁定單一LLM供應商，切換成本高
- 💰 缺乏直觀的Token成本追蹤，開發者難以控制API開銷
- 🧩 大多數CLI編碼工具不支援自訂工具擴展
- 📊 缺少會話管理和歷史記錄功能

**自研差異化亮點：**
- **三後端統一介面** — OpenAI / Anthropic / Ollama 一鍵切換，零學習成本
- **即時成本追蹤** — 每次API呼叫精確計算費用，支援多模型費率
- **外掛化架構** — 透過Python檔案即可擴展自訂工具
- **專案感知** — 自動掃描專案結構，理解程式碼上下文
- **零依賴設計** — 僅需Python標準庫 + requests，安裝即用

---

## ✨ 核心特性

- 🔌 **多LLM後端支援** — OpenAI (GPT-4o/4/3.5)、Anthropic (Claude)、Ollama (本地模型)
- 💬 **互動式編碼會話** — 上下文感知的多輪對話，支援會話儲存與恢復
- 📁 **專案感知能力** — 自動掃描專案結構，讀取關鍵檔案，理解程式碼上下文
- 🔧 **內建工具系統** — 檔案讀寫、終端命令執行、Git操作、程式碼搜尋
- 💰 **Token成本即時追蹤** — 精確計算每次API呼叫的費用，支援多模型費率
- 🧩 **外掛擴展機制** — 透過Python檔案定義自訂工具，無縫整合
- 📊 **會話歷史管理** — 多會話支援，歷史記錄持久化儲存
- ⚡ **零外部依賴** — 僅需 `requests`，安裝即用，無環境陷阱
- 🛡️ **安全沙箱** — 內建危險命令偵測，防止誤操作

---

## 🚀 快速開始

### 環境需求

- Python 3.9 或更高版本
- pip 套件管理器

### 安裝

```bash
# 從原始碼安裝
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e .
```

### 設定API金鑰

```bash
# 環境變數（推薦）
export OPENAI_API_KEY='your-openai-api-key'
export ANTHROPIC_API_KEY='your-anthropic-api-key'

# 或使用設定檔
codeharness --init
```

### 啟動

```bash
# 互動模式
codeharness

# 使用Ollama本地模型（無需API金鑰）
codeharness --backend ollama --model llama3

# 單次提問模式
codeharness --prompt "用Python寫一個快速排序"
```

---

## 📖 詳細使用指南

### 互動式命令

| 指令 | 說明 |
|------|------|
| `/help` | 顯示幫助資訊 |
| `/status` | 查看當前Agent狀態 |
| `/cost` | 查看成本統計 |
| `/backend <name>` | 切換LLM後端 |
| `/model <name>` | 切換模型 |
| `/models` | 列出可用模型 |
| `/session [title]` | 建立新會話 |
| `/sessions` | 查看歷史會話 |
| `/clear` | 清空對話歷史 |
| `/quit` | 結束程式 |

### 編寫外掛

在 `.codeharness/plugins/` 目錄下建立Python檔案：

```python
from codeharness.plugins import BasePlugin

class MyPlugin(BasePlugin):
    @property
    def name(self):
        return "my_plugin"

    @property
    def description(self):
        return "我的自訂外掛"

    def get_tool_definitions(self):
        return [{
            "type": "function",
            "function": {
                "name": "my_tool",
                "description": "我的自訂工具",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    }
                }
            }
        }]

    def execute_tool(self, tool_name, arguments):
        if tool_name == "my_tool":
            return f"結果: {arguments.get('query')}"
```

---

## 💡 設計思路與迭代規劃

### 設計理念

CodeHarness 的核心設計理念是 **"輕量但不簡陋"**：

1. **統一抽象層** — 透過 `BaseBackend` 抽象類別統一不同LLM API的差異
2. **工具即外掛** — 所有能力都以工具形式註冊，可自由組合和擴展
3. **本地優先** — 會話資料、設定檔均儲存在本地，保護使用者隱私
4. **漸進式複雜度** — 簡單情境開箱即用，複雜情境透過外掛和設定靈活擴展

### 後續迭代計畫

- [ ] 🔄 串流輸出支援
- [ ] 🖼️ 多模態輸入（圖片理解）
- [ ] 📦 PyPI發佈
- [ ] 🌐 Web UI介面
- [ ] 🔄 MCP協議支援

---

## 📦 打包與部署指南

### 相容環境

| 環境 | 最低版本 |
|------|---------|
| Python | 3.9+ |
| OS | Windows / macOS / Linux |
| 依賴 | requests >= 2.28.0 |

### 執行測試

```bash
cd CodeHarness
python -m pytest tests/ -v
```

---

## 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. Fork 本儲存庫
2. 建立功能分支：`git checkout -b feature/amazing-feature`
3. 提交變更：`git commit -m 'feat: add amazing feature'`
4. 推送分支：`git push origin feature/amazing-feature`
5. 提交 Pull Request

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="-english"></a>

## 🎉 Introduction

**CodeHarness** is a lightweight, multi-backend AI coding agent engine that provides an intelligent coding assistant experience right in your terminal.

**Core Problems Solved:**
- 🔌 Existing AI coding tools are often locked to a single LLM provider, making switching costly
- 💰 Lack of intuitive token cost tracking makes it hard to control API spending
- 🧩 Most CLI coding tools don't support custom tool extensions
- 📊 Missing session management and conversation history features

**Differentiation Highlights:**
- **Unified Multi-Backend Interface** — Switch between OpenAI / Anthropic / Ollama with a single command
- **Real-time Cost Tracking** — Precise per-call cost calculation with multi-model rate support
- **Plugin Architecture** — Extend with custom tools via simple Python files
- **Project Awareness** — Automatically scans project structure and understands code context
- **Zero Dependencies** — Only requires Python stdlib + requests, install and go

---

## ✨ Core Features

- 🔌 **Multi-LLM Backend Support** — OpenAI (GPT-4o/4/3.5), Anthropic (Claude), Ollama (local models)
- 💬 **Interactive Coding Sessions** — Context-aware multi-turn conversations with save/restore
- 📁 **Project Awareness** — Auto-scans project structure, reads key files, understands codebase
- 🔧 **Built-in Tool System** — File read/write, shell execution, Git operations, code search
- 💰 **Real-time Token Cost Tracking** — Precise cost calculation per API call with multi-model rates
- 🧩 **Plugin Extension System** — Define custom tools via Python files, seamless integration
- 📊 **Session History Management** — Multi-session support with persistent history storage
- ⚡ **Zero External Dependencies** — Only requires `requests`, install and run, no environment traps
- 🛡️ **Safety Sandbox** — Built-in dangerous command detection to prevent accidental damage

---

## 🚀 Quick Start

### Requirements

- Python 3.9+
- pip package manager

### Installation

```bash
# Install from source
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e .
```

### Configure API Keys

```bash
# Option 1: Environment variables (recommended)
export OPENAI_API_KEY='your-openai-api-key'
export ANTHROPIC_API_KEY='your-anthropic-api-key'

# Option 2: Config file
codeharness --init
# Then edit ~/.codeharness/config.json
```

### Launch

```bash
# Interactive mode
codeharness

# Use Ollama local models (no API key needed)
codeharness --backend ollama --model llama3

# Single prompt mode
codeharness --prompt "Write a quicksort in Python"

# With custom config
codeharness --config ./my-config.json
```

---

## 📖 Detailed Usage Guide

### Interactive Commands

| Command | Description |
|---------|-------------|
| `/help` | Show help information |
| `/status` | Show current agent status |
| `/cost` | Show cost summary |
| `/backend <name>` | Switch LLM backend |
| `/model <name>` | Switch model |
| `/models` | List available models |
| `/session [title]` | Create new session |
| `/sessions` | List saved sessions |
| `/clear` | Clear conversation history |
| `/config` | Show current configuration |
| `/save` | Save configuration |
| `/plugins` | List loaded plugins |
| `/quit` | Exit CodeHarness |

### Usage Examples

```
🐴> Analyze the current project structure
🤖 Scanning project...

🐴> Find a function that handles user authentication in the src directory
🤖 Found the following matches...

🐴> Refactor this function with proper error handling
🤖 Here's the refactored code...
```

### Configuration File

Config path: `~/.codeharness/config.json` or `.codeharness/config.json` in your project

```json
{
  "backend": "openai",
  "model": "gpt-4o-mini",
  "max_tokens": 4096,
  "temperature": 0.7,
  "system_prompt": "You are an expert coding assistant...",
  "cost_tracking": true,
  "backends": {
    "openai": {
      "api_key": "sk-...",
      "base_url": "https://api.openai.com/v1"
    },
    "ollama": {
      "base_url": "http://localhost:11434"
    }
  }
}
```

### Writing Plugins

Create a Python file in `.codeharness/plugins/`:

```python
from codeharness.plugins import BasePlugin

class MyPlugin(BasePlugin):
    @property
    def name(self):
        return "my_plugin"

    @property
    def description(self):
        return "My custom plugin"

    def get_tool_definitions(self):
        return [{
            "type": "function",
            "function": {
                "name": "my_tool",
                "description": "My custom tool",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"}
                    }
                }
            }
        }]

    def execute_tool(self, tool_name, arguments):
        if tool_name == "my_tool":
            return f"Result: {arguments.get('query')}"
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

CodeHarness follows the principle of **"Lightweight but Not Simplistic"**:

1. **Unified Abstraction Layer** — `BaseBackend` abstracts away LLM API differences
2. **Tools as Plugins** — All capabilities are registered as tools, freely composable and extensible
3. **Local-First** — Session data and configs stored locally, protecting user privacy
4. **Progressive Complexity** — Simple use cases work out of the box; complex ones via plugins

### Technology Choices

- **Python** — Widest developer audience, rich ecosystem, rapid development
- **requests** — The only external dependency, de facto standard for HTTP
- **JSON Config** — Human-readable, easy to version control

### Roadmap

- [ ] 🔄 Streaming output support
- [ ] 🖼️ Multimodal input (image understanding)
- [ ] 📦 PyPI publication
- [ ] 🌐 Web UI
- [ ] 📝 Jupyter Notebook integration
- [ ] 🔄 MCP protocol support
- [ ] 🧪 More built-in tools (database ops, HTTP requests, etc.)

---

## 📦 Build & Deployment

### Install from Source

```bash
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e .
```

### Development Mode

```bash
git clone https://github.com/gitstq/CodeHarness.git
cd CodeHarness
pip install -e ".[dev]"
pytest  # Run tests
```

### Compatible Environments

| Environment | Minimum Version |
|-------------|----------------|
| Python | 3.9+ |
| OS | Windows / macOS / Linux |
| Dependencies | requests >= 2.28.0 |

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'feat: add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Submit a Pull Request

### Commit Convention

Following Angular commit convention:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/tooling related

### Issue Reporting

Please use [GitHub Issues](https://github.com/gitstq/CodeHarness/issues) to submit bug reports or feature requests.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">CodeHarness Team</a>
</p>
