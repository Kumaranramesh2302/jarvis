"""Tests for session conversation context."""

import unittest

from jarvis.memory.context import ConversationContext


class TestConversationContext(unittest.TestCase):
    def test_add_and_retrieve_messages(self) -> None:
        ctx = ConversationContext(max_turns=3)
        ctx.add_user_message("Hello", language="english")
        ctx.add_assistant_message("Hi there!", language="english")
        msgs = ctx.get_messages()
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["role"], "user")
        self.assertEqual(msgs[1]["role"], "assistant")

    def test_sliding_window_bounds(self) -> None:
        ctx = ConversationContext(max_turns=2)
        for i in range(4):
            ctx.add_user_message(f"u{i}")
            ctx.add_assistant_message(f"a{i}")
        msgs = ctx.get_messages()
        self.assertEqual(len(msgs), 4)
        self.assertEqual(msgs[0]["content"], "u2")
        self.assertEqual(msgs[-1]["content"], "a3")

    def test_clear(self) -> None:
        ctx = ConversationContext(max_turns=2)
        ctx.add_user_message("Vanakkam")
        ctx.clear()
        self.assertEqual(len(ctx), 0)
