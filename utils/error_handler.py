# utils/error_handler.py
import traceback
import logging
import asyncio
from typing import Optional, Callable, Any, TypeVar, Union

# 获取日志记录器
logger = logging.getLogger(__name__)

# 定义自定义异常类
class AvalonError(Exception):
    """
    阿瓦隆游戏基础异常类
    """
    pass

class GameConfigError(AvalonError):
    """
    游戏配置错误
    """
    pass

class LLMError(AvalonError):
    """
    LLM调用错误
    """
    pass

class GameStateError(AvalonError):
    """
    游戏状态错误
    """
    pass

class DecisionError(AvalonError):
    """
    决策错误
    """
    pass

class StorageError(AvalonError):
    """
    存储错误
    """
    pass

# 错误处理装饰器
def handle_error(exception_classes: tuple = (Exception,), default_return: Any = None):
    """
    错误处理装饰器
    
    Args:
        exception_classes: 要捕获的异常类
        default_return: 发生异常时的默认返回值
        
    Returns:
        装饰后的函数
    """
    def decorator(func: Callable) -> Callable:
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except exception_classes as e:
                logger.error(f"Error in {func.__name__}: {str(e)}")
                logger.debug(traceback.format_exc())
                return default_return
        
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except exception_classes as e:
                logger.error(f"Error in {func.__name__}: {str(e)}")
                logger.debug(traceback.format_exc())
                return default_return
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# 异步错误处理工具
async def safe_async_call(coro, default_return: Any = None, error_message: str = ""):
    """
    安全调用异步函数
    
    Args:
        coro: 异步函数
        default_return: 发生异常时的默认返回值
        error_message: 错误信息
        
    Returns:
        函数返回值或默认值
    """
    try:
        return await coro
    except Exception as e:
        if error_message:
            logger.error(f"{error_message}: {str(e)}")
        else:
            logger.error(f"Error in async call: {str(e)}")
        logger.debug(traceback.format_exc())
        return default_return

# 同步错误处理工具
def safe_sync_call(func, *args, **kwargs):
    """
    安全调用同步函数
    
    Args:
        func: 同步函数
        *args: 函数参数
        **kwargs: 函数关键字参数
        
    Returns:
        函数返回值或None
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.error(f"Error in {func.__name__}: {str(e)}")
        logger.debug(traceback.format_exc())
        return None
