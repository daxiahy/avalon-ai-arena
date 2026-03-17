# 阿瓦隆AI竞技场 (Avalon AI Arena)

一个基于大语言模型(LLM)的智能阿瓦隆游戏系统，让AI玩家自动进行游戏并做出决策。

## 🌟 项目亮点

- **全自动化游戏流程**：从角色分配到游戏结束，完全由AI自主完成
- **智能决策系统**：基于大语言模型的AI玩家能够进行复杂的推理和策略制定
- **模块化架构**：清晰的代码结构，易于扩展和维护
- **多LLM支持**：默认集成阿里云百炼，可轻松扩展其他LLM提供商
- **完整的游戏记录**：详细记录游戏过程和AI决策，便于分析和优化

## 📋 项目概述

阿瓦隆AI竞技场是一个完整的阿瓦隆游戏实现，使用大语言模型作为AI玩家，能够自动进行游戏的全过程：

- 🎭 **角色分配**：根据玩家人数自动分配适合的角色
- 👥 **队伍选择**：队长选择出征队伍
- 💬 **讨论阶段**：AI玩家进行策略讨论
- 🗳️ **投票**：玩家对队伍进行投票
- 🎯 **任务执行**：队员执行任务并决定任务结果
- 🔪 **刺杀阶段**：如果蓝方胜利，刺客选择刺杀梅林
- 🏆 **游戏结束判定**：根据游戏规则判定获胜方

## 🛠️ 技术栈

- **后端**：Python 3.8+
- **异步处理**：asyncio (可选uvloop)
- **LLM集成**：OpenAI兼容接口（阿里云百炼）
- **数据存储**：SQLite
- **配置管理**：YAML
- **项目管理**：Git

## 📦 安装说明

### 1. 克隆项目

```bash
git clone <repository-url>
cd avalon-ai-arena
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

创建 `.env` 文件并添加以下配置：

```dotenv
# LLM配置
LLM_API_KEY=your_llm_api_key
LLM_MODEL_ID=your_llm_model_id
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

# 可选：多个模型ID，逗号分隔
LLM_MODEL_IDS=model1,model2,model3

# 游戏配置（可选）
GAME_MAX_ROUNDS=5
GAME_SUCCESS_THRESHOLD=3
GAME_MAX_FAILED_VOTES=5
```

## 🚀 使用方法

### 启动游戏

```bash
python main.py --players 6
```

**参数说明**：
- `--players`：玩家人数（5-10），默认值为6

### 游戏流程

1. **初始化阶段**：加载配置、创建LLM实例、初始化玩家代理
2. **角色分配**：根据玩家人数自动分配角色
3. **多轮游戏**：每轮包括队伍选择、讨论、投票、任务执行
4. **刺杀阶段**：如果蓝方胜利，刺客选择刺杀梅林
5. **游戏结束**：判定获胜方并保存游戏记录

## 📁 项目结构

```
avalon-ai-arena/
├── agents/             # AI玩家代理
│   ├── __init__.py
│   ├── discussion_manager.py  # 讨论管理器
│   ├── player_agent.py        # 玩家代理
│   ├── memory_manager.py      # 记忆管理器
│   └── skill_manager.py       # 技能管理器
├── config/             # 配置管理
│   ├── config.yaml     # 配置文件
│   ├── config_manager.py  # 配置管理器
│   └── logging_config.py  # 日志配置
├── db/                 # 数据存储
│   ├── db.py           # 数据库操作
│   └── game.sql        # 数据库初始化脚本
├── dispatcher/         # 调度器
│   ├── __init__.py
│   └── dispatcher.py   # 调度器实现
├── docs/               # 文档
│   └── 全 AI 阿瓦隆（Avalon AI Arena）产品文档.md
├── engine/             # 游戏引擎
│   ├── __init__.py
│   ├── game_engine.py  # 游戏引擎
│   ├── game_state.py   # 游戏状态
│   ├── reducer.py      # 决策解析器
│   ├── state_manager.py  # 状态管理器
│   ├── decision_manager.py  # 决策管理器
│   ├── rule_engine.py  # 规则引擎
│   └── storage_manager.py  # 存储管理器
├── llm/                # LLM集成
│   ├── __init__.py
│   ├── aliyun_llm.py   # 阿里云百炼LLM
│   ├── fake_llm.py     # 模拟LLM
│   ├── base_llm.py     # 基础LLM接口
│   └── llm_factory.py  # LLM工厂
├── logs/               # 日志目录
├── plugins/            # 插件系统
│   ├── __init__.py
│   ├── base_plugin.py  # 基础插件接口
│   ├── game_analysis_plugin.py  # 游戏分析插件
│   └── examples/       # 插件示例
├── prompt/             # 提示词管理
│   ├── __init__.py
│   ├── prompt_engine.py  # 提示词引擎
│   └── schema/          # 提示词模式目录
│       ├── base.json
│       ├── requirements/  # 各阶段要求
│       ├── roles/         # 角色配置
│       └── skills/        # 技能配置
├── tests/              # 测试模块
│   ├── __init__.py
│   ├── test_llm_factory.py  # LLM工厂测试
│   └── test_rule_engine.py  # 规则引擎测试
├── utils/              # 工具模块
│   ├── __init__.py
│   ├── error_handler.py  # 错误处理
│   └── task_pool.py    # 任务池
├── .env                # 环境变量（需要创建）
├── .gitignore
├── AI发言系统开发计划.md
├── README.md           # 项目说明
├── main.py             # 入口文件
├── requirements.txt    # 依赖文件
└── validate_json.py    # JSON验证工具
```

## 🎯 核心模块说明

### 1. 游戏引擎 (GameEngine)

负责游戏的整体流程控制，协调各个模块的工作，是整个系统的核心。

### 2. 状态管理器 (StateManager)

专门负责游戏状态的管理和操作，包括状态更新、历史记录等，确保游戏状态的一致性和可追踪性。

### 3. 决策管理器 (DecisionManager)

处理AI玩家的决策逻辑，包括队伍选择、投票、任务执行等，是AI玩家与游戏系统交互的桥梁。

### 4. 规则引擎 (RuleEngine)

封装游戏规则，包括角色分配、队伍大小、胜负判定等，确保游戏按照规则进行。

### 5. 存储管理器 (StorageManager)

统一数据存储接口，负责游戏记录的保存和读取，支持游戏数据的持久化。

### 6. LLM集成

支持多种LLM提供商，默认使用阿里云百炼，也可使用模拟LLM进行测试，为AI玩家提供智能决策能力。

### 7. 提示词引擎 (PromptEngine)

生成结构化的提示词，引导LLM做出符合游戏规则和角色定位的决策。

## 🔧 扩展指南

### 添加新的LLM提供商

1. 在 `llm` 目录下创建新的LLM实现文件
2. 继承 `BaseLLM` 接口，实现 `generate` 方法
3. 在 `LLMFactory` 中添加新的LLM创建逻辑

### 添加新的游戏规则

1. 修改 `config/config.yaml` 中的游戏配置
2. 在 `RuleEngine` 中添加新的规则逻辑

### 添加新的插件

1. 在 `plugins` 目录下创建新的插件文件
2. 继承 `BasePlugin` 接口，实现相应的方法
3. 在 `PluginManager` 中注册新插件

### 添加新的功能

1. 在 `agents` 目录下创建新的代理或管理器
2. 在游戏引擎中集成新功能
3. 更新相关的配置和文档

## 🤝 贡献指南

1. **Fork 项目**
2. **创建功能分支** (`git checkout -b feature/amazing-feature`)
3. **提交更改** (`git commit -m 'Add some amazing feature'`)
4. **推送到分支** (`git push origin feature/amazing-feature`)
5. **打开 Pull Request**

## 📄 许可证

[MIT License](LICENSE)

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- **Issue**：在项目仓库中创建Issue
- **Email**：[your-email@example.com]

## 🎉 鸣谢

感谢所有为项目做出贡献的开发者和贡献者！

---

**享受AI与阿瓦隆的魅力！** 🎉
