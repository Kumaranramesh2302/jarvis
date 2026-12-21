"""Automated tests for Stage 21: Semantic Memory & Knowledge Graph."""

import unittest

from jarvis.memory_intelligence.knowledge_graph import PersonalKnowledgeGraph
from jarvis.memory_intelligence.memory_graph_models import EntityNode, RelationshipEdge


class TestMemoryIntelligenceStage21(unittest.TestCase):
    def test_graph_relationships_and_temporal_history(self) -> None:
        kg = PersonalKnowledgeGraph()
        kg.add_entity(EntityNode("p1", "project", "JARVIS", project="JARVIS"))
        kg.add_entity(EntityNode("t1", "task", "Build Graph", project="JARVIS"))
        kg.add_relationship(RelationshipEdge("p1", "contains", "t1", project="JARVIS"))

        rels = kg.get_related("p1", project="JARVIS")
        self.assertEqual(len(rels), 1)
        self.assertEqual(rels[0].relation, "contains")

        kg.record_fact("f1", "p1", "deadline", "2026-12-20", project="JARVIS")
        kg.record_fact("f2", "p1", "deadline", "2026-12-25", project="JARVIS")
        hist = kg.get_history("p1", "deadline")
        self.assertEqual(len(hist), 2)
        self.assertFalse(hist[0].is_current)
        self.assertTrue(hist[1].is_current)
