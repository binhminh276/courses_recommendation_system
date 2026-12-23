import unittest
from bilingual_normalizer import clean_to_canonical_key
from skill_id_generator import SkillIDGenerator
from alias_resolver import MasterSkillRegistry

class TestRegistryFoundation(unittest.TestCase):
    def setUp(self):
        self.id_gen = SkillIDGenerator()
        self.registry = MasterSkillRegistry(self.id_gen)

    def test_bilingual_rule_filter(self):
        self.assertEqual(clean_to_canonical_key("Lập trình Python"), "python")
        self.assertEqual(clean_to_canonical_key("Ngôn ngữ Java"), "java")
        self.assertEqual(clean_to_canonical_key("Python Programming"), "python")
        self.assertEqual(clean_to_canonical_key("Web Development"), "web")

    def test_tech_symbol_protection(self):
        self.assertEqual(clean_to_canonical_key("Lập trình C# cơ bản"), "c#")
        self.assertEqual(clean_to_canonical_key("C++ Development"), "c++")
        self.assertEqual(clean_to_canonical_key("Nền tảng .NET Core"), ".net core")
        self.assertEqual(clean_to_canonical_key("Node.js Backend"), "node.js backend")

    def test_id_determinism(self):
        id1 = self.id_gen.generate_id("python")
        id2 = self.id_gen.generate_id("python")
        self.assertEqual(id1, id2)
        self.assertTrue(id1.startswith("sk_"))
        self.assertEqual(len(id1), 13)

    def test_alias_matching(self):
        id_python = self.registry.resolve_skill("Python")
        id_python_vi = self.registry.resolve_skill("Lập trình Python")
        id_python_en = self.registry.resolve_skill("Python Programming")
        self.assertEqual(id_python, id_python_vi)
        self.assertEqual(id_python, id_python_en)

    def test_collision_rate(self):
        for term in ["python", "java", "c#", "c++", ".net", "docker", "kubernetes"]:
            self.id_gen.generate_id(term)
        self.assertEqual(self.id_gen.get_collision_rate(), 0.0)

if __name__ == '__main__':
    unittest.main()

