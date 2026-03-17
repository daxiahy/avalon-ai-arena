# dispatcher/dispatcher.py

import asyncio
from typing import List, Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from agents.player_agent import PlayerAgent


class Dispatcher:
    """
    Dispatcher 负责：
    - 并发调度多个 PlayerAgent
    - 收集所有 AI 的响应
    """

    async def broadcast(
        self,
        agents: List['PlayerAgent'],
        prompt: str,
        context: Dict[str, Any] | None = None,
    ) -> Dict[int, str]:
        """
        向多个 Agent 同时发送 prompt,并等待全部返回

        返回：
            {
                player_id: response_text
            }
        """

        tasks = [
            agent.act(prompt=prompt)
            for agent in agents
        ]

        results = await asyncio.gather(*tasks, return_exceptions=False)

        return {
            agent.player_id: result
            for agent, result in zip(agents, results)
        }
