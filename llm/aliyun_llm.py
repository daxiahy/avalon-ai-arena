# llm/aliyun_llm.py
from openai import OpenAI
import asyncio
import os
import random
import logging

# 导入错误处理模块
from utils.error_handler import LLMError, handle_error

from llm.base_llm import BaseLLM

log = logging.getLogger(__name__)

class AliyunLLM(BaseLLM):
    """
    封装阿里云百炼 LLM 接口
    输出 JSON,与 FakeLLM 接口一致
    """
    def __init__(self, name: str, model: str = None, api_key: str = None, base_url: str = None):
        super().__init__(name, model)
        self.model = model or os.environ.get("LLM_MODEL_ID", "qwen-plus")
        self.api_key = api_key or os.environ.get("LLM_API_KEY")
        self.base_url = base_url or os.environ.get("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    def _validate_json_structure(self, data: dict, prompt: str) -> dict:
        """
        验证 JSON 结构和字段类型
        根据 prompt 类型验证返回的数据是否符合预期结构
        """
        try:
            # 验证 team_choice 类型的 JSON
            if 'team_choice' in prompt:
                if isinstance(data, dict):
                    # 检查是否包含必要字段
                    if 'team_choice' in data and 'reason' in data:
                        # 验证 team_choice 是列表
                        if isinstance(data['team_choice'], list):
                            # 验证列表中的元素是整数
                            valid_team = [int(item) for item in data['team_choice'] if isinstance(item, (int, str))]
                            if valid_team:
                                return {
                                    "team_choice": valid_team,
                                    "reason": str(data['reason']) if isinstance(data['reason'], str) else "选择理由"
                                }
            # 验证 vote 类型的 JSON
            elif 'vote' in prompt:
                if isinstance(data, dict):
                    # 检查是否包含必要字段
                    if 'vote' in data and 'reason' in data:
                        # 验证 vote 是布尔值
                        vote_value = data['vote']
                        if isinstance(vote_value, bool):
                            return {
                                "vote": vote_value,
                                "reason": str(data['reason']) if isinstance(data['reason'], str) else "投票理由"
                            }
                        elif isinstance(vote_value, str):
                            # 尝试将字符串转换为布尔值
                            vote_str = vote_value.lower()
                            if vote_str in ['true', 'yes', 'y', '1']:
                                return {
                                    "vote": True,
                                    "reason": str(data['reason']) if isinstance(data['reason'], str) else "投票理由"
                                }
                            elif vote_str in ['false', 'no', 'n', '0']:
                                return {
                                    "vote": False,
                                    "reason": str(data['reason']) if isinstance(data['reason'], str) else "投票理由"
                                }
            # 验证 target 类型的 JSON
            elif 'target' in prompt:
                if isinstance(data, dict):
                    # 检查是否包含必要字段
                    if 'target' in data and 'reason' in data:
                        # 验证 target 是整数
                        target_value = data['target']
                        if isinstance(target_value, int):
                            return {
                                "target": target_value,
                                "reason": str(data['reason']) if isinstance(data['reason'], str) else "刺杀理由"
                            }
                        elif isinstance(target_value, str) and target_value.isdigit():
                            # 尝试将字符串转换为整数
                            return {
                                "target": int(target_value),
                                "reason": str(data['reason']) if isinstance(data['reason'], str) else "刺杀理由"
                            }
            # 验证 讨论 类型的 JSON
            elif 'content' in prompt:
                if isinstance(data, dict):
                    # 检查是否包含必要字段
                    if 'content' in data and 'reason' in data:
                        # 验证 content 是字符串
                        if isinstance(data['content'], str):
                            return {
                                "content": data['content'],
                                "reason": str(data['reason']) if isinstance(data['reason'], str) else "讨论理由"
                            }
            # 如果验证通过,返回原始数据
            return data
        except Exception as e:
            log.error(f"JSON validation error: {e}")
            # 验证失败时返回 None,触发默认值机制
            return None

    @handle_error(exception_classes=(Exception,), default_return={"vote": True})
    async def generate(self, prompt: str) -> dict:
        """
        异步调用阿里云百炼 LLM
        返回 JSON 数据
        遇到错误时返回模拟数据
        """
        import time
        start_time = time.time()
        loop = asyncio.get_event_loop()
        try:
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7
                )
            )

            # 计算响应时长
            response_time = time.time() - start_time
            log.info(f"Model {self.model} response time: {response_time:.2f} seconds")

            # 提取 LLM 输出
            text = response.choices[0].message.content.strip()

            # 尝试解析 JSON
            import json
            import re
            try:
                # 1. 清理文本,移除前后空白和无关内容
                cleaned_text = text.strip()
                
                # 2. 尝试提取JSON部分（处理各种格式）
                # 处理Markdown格式的JSON
                if cleaned_text.startswith('```json') and cleaned_text.endswith('```'):
                    json_text = cleaned_text[7:-3].strip()
                # 处理代码块格式
                elif cleaned_text.startswith('```') and cleaned_text.endswith('```'):
                    json_text = cleaned_text[3:-3].strip()
                # 处理可能包含其他文本的情况
                else:
                    # 尝试提取第一个完整的JSON对象
                    # 使用更精确的正则表达式,确保匹配完整的JSON对象
                    json_match = re.search(r'\{[^{}]*((?:\{[^{}]*\}[^{}]*)*)\}', cleaned_text)
                    if json_match:
                        json_text = json_match.group(0)
                    else:
                        # 尝试提取第一个JSON数组
                        json_match = re.search(r'\[[^\[\]]*((?:\[[^\[\]]*\][^\[\]]*)*)\]', cleaned_text)
                        if json_match:
                            json_text = json_match.group(0)
                        else:
                            json_text = cleaned_text
                
                # 3. 修复可能的格式问题
                fixed_json_text = json_text
                # 修复布尔值大小写
                fixed_json_text = fixed_json_text.replace('True', 'true').replace('False', 'false')
                # 修复空值大小写
                fixed_json_text = fixed_json_text.replace('None', 'null')
                # 修复单引号为双引号
                # 更智能的单引号替换,避免替换字符串内部的单引号
                fixed_json_text = re.sub(r"([{,])\s*'([a-zA-Z_][a-zA-Z0-9_]*)'\s*:", r"\1 \"\2\":", fixed_json_text)
                fixed_json_text = re.sub(r":\s*'([^']*)'\s*([},])", r": \"\1\" \2", fixed_json_text)
                # 移除尾部逗号
                fixed_json_text = re.sub(r",\s*}(?=[^}]*$)", " }", fixed_json_text)
                fixed_json_text = re.sub(r",\s*](?=[^\]]*$)", " ]", fixed_json_text)
                # 修复未引用的键
                fixed_json_text = re.sub(r"([{,])\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:", r"\1 \"\2\":", fixed_json_text)
                # 修复转义字符
                fixed_json_text = fixed_json_text.replace('\\n', '\\\\n')
                fixed_json_text = fixed_json_text.replace('\\t', '\\\\t')
                # 修复嵌套引号
                fixed_json_text = re.sub(r'"([^"]*)"', lambda m: '"' + m.group(1).replace('"', '\\"') + '"', fixed_json_text)
                
                # 4. 尝试解析修复后的JSON
                try:
                    data = json.loads(fixed_json_text)
                    # 5. 验证JSON结构和字段类型
                    validated_data = self._validate_json_structure(data, prompt)
                    if validated_data:
                        return validated_data
                except json.JSONDecodeError as e:
                    # 6. 尝试更激进的修复
                    # 移除所有换行和多余空白
                    compact_json = re.sub(r'\s+', ' ', fixed_json_text)
                    try:
                        data = json.loads(compact_json)
                        validated_data = self._validate_json_structure(data, prompt)
                        if validated_data:
                            return validated_data
                    except json.JSONDecodeError:
                        # 7. 尝试使用更宽松的解析方法
                        # 移除所有非JSON字符,只保留基本结构
                        minimal_json = re.sub(r'[^\{\}\[\]\",:\s\w\d\.\-]', '', compact_json)
                        try:
                            data = json.loads(minimal_json)
                            validated_data = self._validate_json_structure(data, prompt)
                            if validated_data:
                                return validated_data
                        except json.JSONDecodeError:
                            # 8. 记录详细错误信息
                            log.error(f"JSON decode error after multiple attempts: {text}")
                            log.error(f"Extracted JSON: {json_text}")
                            log.error(f"Fixed JSON: {fixed_json_text}")
                            log.error(f"Compact JSON: {compact_json}")
                            log.error(f"Minimal JSON: {minimal_json}")
                            log.error(f"Error: {e}")
            except Exception as e:
                log.error(f"JSON processing error: {e}")
                log.error(f"Original text: {text}")
            
            # 9. 如果所有尝试都失败,返回默认值
            # 根据prompt类型返回相应的默认值
            if 'team_choice' in prompt:
                return {"team_choice": [1], "reason": "默认选择"}
            elif 'vote' in prompt:
                return {"vote": True, "reason": "默认投票"}
            elif 'target' in prompt:
                return {"target": 1, "reason": "默认刺杀"}
            else:
                return {"result": "默认结果"}

        except Exception as e:
            # 计算响应时长
            response_time = time.time() - start_time
            log.error(f"Model {self.model} API error after {response_time:.2f} seconds: {e}")
            # 返回默认值
            return {"vote": True}
