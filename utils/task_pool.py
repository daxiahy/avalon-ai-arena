# utils/task_pool.py
import asyncio
import logging
from typing import List, Any, Coroutine, Optional

# 获取日志记录器
logger = logging.getLogger(__name__)

class TaskPool:
    """
    任务池管理器
    用于限制并发任务数量，避免过度并发导致的性能问题
    """
    
    def __init__(self, max_concurrency: int = 5):
        """
        初始化任务池
        
        Args:
            max_concurrency: 最大并发任务数
        """
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.tasks: List[asyncio.Task] = []
    
    async def submit(self, coro: Coroutine) -> Any:
        """
        提交任务到任务池
        
        Args:
            coro: 异步任务
            
        Returns:
            任务执行结果
        """
        async with self.semaphore:
            return await coro
    
    async def map(self, coros: List[Coroutine]) -> List[Any]:
        """
        批量提交任务到任务池
        
        Args:
            coros: 异步任务列表
            
        Returns:
            任务执行结果列表
        """
        tasks = []
        async with asyncio.TaskGroup() as tg:
            for coro in coros:
                tasks.append(await self._create_task(tg, coro))
        
        return [task.result() for task in tasks]
    
    async def _create_task(self, tg: asyncio.TaskGroup, coro: Coroutine) -> asyncio.Task:
        """
        创建任务并添加到任务组
        
        Args:
            tg: 任务组
            coro: 异步任务
            
        Returns:
            创建的任务
        """
        async def wrapped_coro():
            async with self.semaphore:
                return await coro
        
        return tg.create_task(wrapped_coro())
    
    def get_active_count(self) -> int:
        """
        获取当前活跃任务数
        
        Returns:
            当前活跃任务数
        """
        return self.max_concurrency - self.semaphore._value
    
    def get_max_concurrency(self) -> int:
        """
        获取最大并发数
        
        Returns:
            最大并发数
        """
        return self.max_concurrency

# 创建全局任务池实例
global_task_pool = TaskPool(max_concurrency=5)

def get_task_pool() -> TaskPool:
    """
    获取全局任务池实例
    
    Returns:
        任务池实例
    """
    return global_task_pool
