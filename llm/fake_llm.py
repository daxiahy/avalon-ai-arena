# llm/fake_llm.py

import random
import asyncio
from typing import Any, Dict

from llm.base_llm import BaseLLM


class FakeLLM(BaseLLM):
    """
    FakeLLM 是一个"永远不会出错"的模型替身
    用来验证：调度 / Prompt / 状态机 是否正确
    """

    def __init__(self, model_name: str = "fake-llm"):
        super().__init__("fake_llm", model_name)
        self.model_name = model_name

    async def generate(self, prompt: str) -> dict:
        """模拟 LLM 决策,输出 JSON"""
        await asyncio.sleep(0.1)  # 模拟延迟
        # 随机投票决策
        vote = random.choice([True, False])
        # 随机选队伍（最多3人）
        team_choice = random.sample(range(5), 3)
        return {
            "vote": vote,
            "team_choice": team_choice
        }
