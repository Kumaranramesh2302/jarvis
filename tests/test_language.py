"""Tests for Tamil, English, and Tanglish language intelligence."""

import unittest

from jarvis.core.language import LanguageAnalyzer


class TestLanguageAnalyzer(unittest.TestCase):
    def setUp(self) -> None:
        self.analyzer = LanguageAnalyzer()

    def test_tanglish_greeting(self) -> None:
        res = self.analyzer.analyze("Vanakkam Jarvis, epdi irukka?")
        self.assertEqual(res.primary_language, "tanglish")
        self.assertEqual(res.response_language, "tanglish")
        self.assertTrue(res.is_code_switched)

    def test_pure_english(self) -> None:
        res = self.analyzer.analyze("What is artificial intelligence?")
        self.assertEqual(res.primary_language, "english")
        self.assertEqual(res.response_language, "english")
        self.assertFalse(res.is_code_switched)

    def test_tanglish_code_question(self) -> None:
        res = self.analyzer.analyze("Intha Python code la error irukka?")
        self.assertEqual(res.primary_language, "tanglish")
        self.assertEqual(res.response_language, "tanglish")
        self.assertTrue(res.is_code_switched)

    def test_english_requesting_tamil_response(self) -> None:
        res = self.analyzer.analyze("Explain quantum physics in simple Tamil.")
        self.assertEqual(res.primary_language, "english")
        self.assertEqual(res.response_language, "tamil")

    def test_tanglish_reminder(self) -> None:
        res = self.analyzer.analyze("Enakku tomorrow morning reminder set pannanum.")
        self.assertEqual(res.primary_language, "tanglish")
        self.assertEqual(res.response_language, "tanglish")
        self.assertTrue(res.is_code_switched)

    def test_unicode_tamil(self) -> None:
        res = self.analyzer.analyze("வணக்கம் ஜார்விஸ், இன்று வானிலை எப்படி உள்ளது?")
        self.assertEqual(res.primary_language, "tamil")
        self.assertEqual(res.response_language, "tamil")
        self.assertEqual(res.script, "tamil_unicode")
        self.assertGreater(res.tamil_char_ratio, 0.8)

    def test_mixed_script_tamil_english(self) -> None:
        res = self.analyzer.analyze("இந்த Python function-ஐ explain பண்ணுங்க.")
        self.assertEqual(res.script, "mixed")
        self.assertTrue(res.is_code_switched)
