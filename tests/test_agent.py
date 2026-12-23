import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import agent


class TestAgent(unittest.TestCase):
    def test_skills_exist(self):
        self.assertGreaterEqual(len(agent.list_skills()), 4)

    def test_knowledge_loaded(self):
        knowledge = agent.read_knowledge()
        self.assertIn("المثنى", knowledge)
        self.assertIn("لا إله إلا الله", knowledge)

    def test_offline_answer_from_files(self):
        reply = agent.search_knowledge("شنو قواعد الراية السوداء؟")
        self.assertIn("الراية", reply)

    def test_context_has_limits(self):
        context = agent.build_context()
        self.assertIn("لا تضع شيئًا على إنستغرام", context)


if __name__ == "__main__":
    unittest.main()
