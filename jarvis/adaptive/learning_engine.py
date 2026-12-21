"""Unified LearningEngine coordinating all Stage 15 adaptive components."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from jarvis.adaptive.adaptation_manager import AdaptationManager
from jarvis.adaptive.experience_store import ExperienceStore
from jarvis.adaptive.feedback_collector import FeedbackCollector
from jarvis.adaptive.outcome_evaluator import OutcomeEvaluator
from jarvis.adaptive.pattern_analyzer import PatternAnalyzer
from jarvis.adaptive.preference_learner import PreferenceLearner
from jarvis.adaptive.recommendation_engine import RecommendationEngine


class LearningEngine:
    """Single entry point for controlled, offline-first learning."""

    def __init__(self, db_path: str | Path = "data/jarvis_adaptive.db") -> None:
        self.store = ExperienceStore(db_path=db_path)
        self.collector = FeedbackCollector()
        self.analyzer = PatternAnalyzer(min_evidence=2)
        self.preferences = PreferenceLearner()
        self.evaluator = OutcomeEvaluator()
        self.recommendations = RecommendationEngine()
        self.adaptations = AdaptationManager(self.preferences)
