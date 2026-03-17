# tests/test_llm_factory.py

import unittest
from llm.llm_factory import LLMFactory
from llm.base_llm import BaseLLM
from llm.aliyun_llm import AliyunLLM
from llm.fake_llm import FakeLLM


class TestLLMFactory(unittest.TestCase):
    """
    测试LLM工厂
    """
    
    def test_create_aliyun_llm(self):
        """
        测试创建阿里云LLM
        """
        config = {
            "type": "aliyun",
            "model": "qwen-plus"
        }
        llm = LLMFactory.create_llm("test_aliyun", config)
        self.assertIsInstance(llm, BaseLLM)
        self.assertIsInstance(llm, AliyunLLM)
        self.assertEqual(llm.get_name(), "test_aliyun")
        self.assertEqual(llm.get_model(), "qwen-plus")
    
    def test_create_fake_llm(self):
        """
        测试创建模拟LLM
        """
        config = {
            "type": "fake",
            "model_name": "test_model"
        }
        llm = LLMFactory.create_llm("test_fake", config)
        self.assertIsInstance(llm, BaseLLM)
        self.assertIsInstance(llm, FakeLLM)
        self.assertEqual(llm.get_name(), "fake_llm")
        self.assertEqual(llm.get_model(), "test_model")
    
    def test_create_default_llm(self):
        """
        测试创建默认LLM
        """
        # 不指定类型，应该默认创建阿里云LLM
        config = {
            "model": "qwen-plus"
        }
        llm = LLMFactory.create_llm("test_default", config)
        self.assertIsInstance(llm, BaseLLM)
        self.assertIsInstance(llm, AliyunLLM)


if __name__ == '__main__':
    unittest.main()
