# tests/test_rule_engine.py

import unittest
from engine.rule_engine import RuleEngine


class TestRuleEngine(unittest.TestCase):
    """
    测试规则引擎
    """
    
    def setUp(self):
        """
        测试前的设置
        """
        self.rule_engine = RuleEngine()
    
    def test_assign_roles(self):
        """
        测试角色分配
        """
        # 测试5人局角色分配
        roles_5 = self.rule_engine.assign_roles(5)
        self.assertEqual(len(roles_5), 5)
        
        # 测试6人局角色分配
        roles_6 = self.rule_engine.assign_roles(6)
        self.assertEqual(len(roles_6), 6)
        
        # 测试7人局角色分配
        roles_7 = self.rule_engine.assign_roles(7)
        self.assertEqual(len(roles_7), 7)
    
    def test_get_team_size(self):
        """
        测试队伍大小获取
        """
        # 测试5人局各轮次队伍大小
        team_size_5_1 = self.rule_engine.get_team_size(5, 1)
        self.assertEqual(team_size_5_1, 2)
        
        team_size_5_2 = self.rule_engine.get_team_size(5, 2)
        self.assertEqual(team_size_5_2, 3)
        
        # 测试6人局各轮次队伍大小
        team_size_6_1 = self.rule_engine.get_team_size(6, 1)
        self.assertEqual(team_size_6_1, 2)
        
        team_size_6_3 = self.rule_engine.get_team_size(6, 3)
        self.assertEqual(team_size_6_3, 4)
    
    def test_check_vote_result(self):
        """
        测试投票结果检查
        """
        # 测试5人局投票
        votes_5_pass = {1: True, 2: True, 3: True, 4: False, 5: False}
        result_5_pass = self.rule_engine.check_vote_result(votes_5_pass, 5)
        self.assertTrue(result_5_pass)
        
        votes_5_fail = {1: True, 2: True, 3: False, 4: False, 5: False}
        result_5_fail = self.rule_engine.check_vote_result(votes_5_fail, 5)
        self.assertFalse(result_5_fail)
    
    def test_check_assassination_success(self):
        """
        测试刺杀成功检查
        """
        # 测试刺杀梅林成功
        roles = {1: "Merlin", 2: "Good", 3: "Assassin"}
        result_success = self.rule_engine.check_assassination_success(roles, 1)
        self.assertTrue(result_success)
        
        # 测试刺杀梅林失败
        result_fail = self.rule_engine.check_assassination_success(roles, 2)
        self.assertFalse(result_fail)


if __name__ == '__main__':
    unittest.main()
