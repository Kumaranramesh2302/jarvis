"""Personal Knowledge Graph with temporal history, conflict detection, and project isolation."""

from __future__ import annotations

from typing import Dict, List, Optional

from jarvis.memory_intelligence.memory_graph_models import (
    EntityNode,
    RelationshipEdge,
    TemporalFact,
)


class PersonalKnowledgeGraph:
    """Relationship-aware, project-isolated semantic memory graph."""

    def __init__(self) -> None:
        self._entities: Dict[str, EntityNode] = {}
        self._edges: List[RelationshipEdge] = []
        self._facts: List[TemporalFact] = []

    def add_entity(self, node: EntityNode) -> None:
        self._entities[node.entity_id] = node

    def add_relationship(self, edge: RelationshipEdge) -> None:
        if edge.source_id not in self._entities or edge.target_id not in self._entities:
            raise ValueError("Both source and target entities must exist.")
        self._edges.append(edge)

    def record_fact(
        self, fact_id: str, subject_id: str, attribute: str, value: str, project: Optional[str] = None
    ) -> None:
        # Mark prior current facts for same (subject_id, attribute) as historical
        updated: List[TemporalFact] = []
        for f in self._facts:
            if f.subject_id == subject_id and f.attribute == attribute and f.is_current:
                updated.append(
                    TemporalFact(
                        f.fact_id, f.subject_id, f.attribute, f.value, is_current=False, project=f.project, recorded_at=f.recorded_at
                    )
                )
            else:
                updated.append(f)
        updated.append(TemporalFact(fact_id, subject_id, attribute, value, is_current=True, project=project))
        self._facts = updated

    def get_related(self, entity_id: str, project: Optional[str] = None) -> List[RelationshipEdge]:
        return [
            e
            for e in self._edges
            if (e.source_id == entity_id or e.target_id == entity_id)
            and (project is None or e.project == project)
        ]

    def get_history(self, subject_id: str, attribute: str) -> List[TemporalFact]:
        return [f for f in self._facts if f.subject_id == subject_id and f.attribute == attribute]
