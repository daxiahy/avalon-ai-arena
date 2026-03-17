# main.py
import asyncio
import os
import argparse
import random
from dotenv import load_dotenv

# 尝试导入uvloop以提高异步性能
try:
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
except ImportError:
    pass

from agents.player_agent import PlayerAgent
from llm.llm_factory import LLMFactory
from engine.game_engine import GameEngine
from prompt.prompt_engine import PromptEngine
from config.config_manager import ConfigManager
from config.logging_config import LoggingConfig

# 加载 .env 文件
load_dotenv()

# 获取日志记录器
logger = LoggingConfig.get_logger(__name__)



async def main():
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="阿瓦隆游戏")
    parser.add_argument("--players", type=int, default=6, help="玩家人数（5-10）")
    args = parser.parse_args()
    
    # 验证玩家人数
    num_players = args.players
    if num_players < 5 or num_players > 10:
        logger.warning("玩家人数必须在5-10之间,默认使用5人局")
        num_players = 5
    
    logger.info(f"设置游戏人数为：{num_players}人")
    
    # 获取配置管理器实例
    config_manager = ConfigManager()
    
    # 获取OpenAI API密钥
    openai_api_key = os.getenv("OPENAI_API_KEY")
    
    # 从.env中读取多个LLM_MODEL_IDS
    llm_model_ids = os.getenv("LLM_MODEL_IDS", "").split(",")
    # 过滤掉空字符串
    llm_model_ids = [model_id.strip() for model_id in llm_model_ids if model_id.strip()]
    
    # 如果没有配置模型ID,使用默认值
    if not llm_model_ids:
        llm_model_ids = ["ep-20260130115545-2jxxs"]

    # 创建LLM实例
    llms = []
    model_names = []
    for i in range(num_players):
        # 随机选择一个模型ID
        model_id = random.choice(llm_model_ids)
        llm_name = f"AI_{i+1}"
        # 创建LLM实例时传递配置字典
        config = {
            "type": "aliyun",
            "model": model_id,
            "api_key": openai_api_key
        }
        llm = LLMFactory.create_llm(llm_name, config)
        llms.append(llm)
        model_names.append(model_id)

    # 创建 PlayerAgent (暂时使用None作为prompt_engine，稍后在GameEngine中更新)
    agents = [PlayerAgent(player_id=i+1, llm=llms[i], prompt_engine=None, nickname=model_names[i]) for i in range(num_players)]

    # 创建 GameEngine
    engine = GameEngine(agents=agents)

    # 启动游戏
    await engine.start_game()

if __name__ == "__main__":
    # 配置日志系统
    LoggingConfig.configure()
    # 运行主函数
    asyncio.run(main())
