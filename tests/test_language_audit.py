"""Independent Stage 1 language and foundation audit tests."""

import unittest

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.core.language import LanguageAnalyzer
from jarvis.intelligence.cloud_provider import CloudProvider
from jarvis.intelligence.local_provider import LocalProvider
from jarvis.intelligence.provider import MissingCredentialsError, ProviderError

# 10 Tamil, 10 English, 10 Tanglish realistic test cases
TAMIL_CASES = [
    "வணக்கம் ஜார்விஸ், எப்படி இருக்கீங்க?",
    "இன்று வானிலை எப்படி உள்ளது?",
    "பைதான் நிரலாக்கத்தில் list மற்றும் tuple வித்தியாசம் என்ன?",
    "எனக்கு நாளை காலை ஏழு மணிக்கு நினைவூட்டல் அமைக்கவும்.",
    "இந்த பிழையை எப்படி சரிசெய்வது?",
    "செயற்கை நுண்ணறிவு என்றால் என்ன?",
    "தமிழில் ஒரு சிறிய கவிதை சொல்லுங்கள்.",
    "என் கணினியில் நினைவகம் எவ்வளவு உள்ளது?",
    "நன்றி, மிகவும் உதவியாக இருந்தது.",
    "புதிய கோப்பு ஒன்றை உருவாக்க வழி சொல்லுங்கள்.",
]

ENGLISH_CASES = [
    "What is the difference between a process and a thread?",
    "Summarize the key principles of clean software architecture.",
    "How do I create a virtual environment in Python on Windows?",
    "Write a concise docstring for an async HTTP client.",
    "Why is my unit test failing with a TimeoutError?",
    "Explain dependency injection in simple terms.",
    "List three ways to optimize memory usage in Python.",
    "Can you check if this JSON payload is valid?",
    "What are the benefits of asynchronous I/O?",
    "Good morning, let's review the project structure.",
]

TANGLISH_CASES = [
    # Informal Chennai Tamil, spelling variations, technical instructions, questions
    "Dei machan, intha bug epdi fix panrathu?",
    "Anna, Python script run aagala, enna problem nu paaru.",
    "Nalaiku morning 9 mani ku meeting irukku, marakkama sollu.",
    "Romba thanks da, super ah explain panna.",
    "Intha API response romba slow ah varuthu, optimize pannalama?",
    "Enaku Git merge conflict resolve panna theriyala, konjam help pannu.",
    "Sema weather pa inniku Chennai la!",
    "Server down aayiducha illa network issue ah?",
    "Bro, indha SQL query la syntax error iruka check pannunga.",
    "Naan ippo office kelamburen, evening pesalam.",
]


class TestLanguageAudit(unittest.TestCase):
    def setUp(self) -> None:
        self.analyzer = LanguageAnalyzer()

    def test_tamil_10_cases(self) -> None:
        for text in TAMIL_CASES:
            with self.subTest(text=text):
                res = self.analyzer.analyze(text)
                self.assertEqual(res.primary_language, "tamil", f"Failed on: {text}")
                self.assertEqual(res.response_language, "tamil")

    def test_english_10_cases(self) -> None:
        for text in ENGLISH_CASES:
            with self.subTest(text=text):
                res = self.analyzer.analyze(text)
                self.assertEqual(res.primary_language, "english", f"Failed on: {text}")
                self.assertEqual(res.response_language, "english")

    def test_tanglish_10_cases(self) -> None:
        for text in TANGLISH_CASES:
            with self.subTest(text=text):
                res = self.analyzer.analyze(text)
                self.assertEqual(res.primary_language, "tanglish", f"Failed on: {text}")
                self.assertEqual(res.response_language, "tanglish")


class TestFoundationAudit(unittest.IsolatedAsyncioTestCase):
    async def test_multi_turn_context_retention(self) -> None:
        cfg = JarvisConfig(provider_type="mock", max_context_turns=4)
        brain = JarvisBrain(config=cfg)
        await brain.respond("Vanakkam Jarvis")
        await brain.respond("What is Python?")
        await brain.respond("இதை தமிழில் சொல்லுங்கள்.")
        self.assertEqual(brain.turn_count(), 6)

    async def test_explicit_language_switching(self) -> None:
        cfg = JarvisConfig(provider_type="mock")
        brain = JarvisBrain(config=cfg)

        r1 = await brain.respond("Explain recursion in simple Tamil.")
        self.assertEqual(r1.analysis.response_language, "tamil")
        self.assertIn("வணக்கம்", r1.text)

        brain.set_preferred_language("tanglish")
        r2 = await brain.respond("What is a class?")
        self.assertEqual(r2.analysis.response_language, "tanglish")
        self.assertIn("Vanakkam", r2.text)

    async def test_unicode_tamil_input_and_output(self) -> None:
        cfg = JarvisConfig(provider_type="mock")
        brain = JarvisBrain(config=cfg)
        prompt = "தமிழ் மொழி மிகவும் இனிமையானது."
        reply = await brain.respond(prompt)
        self.assertIsNone(reply.error)
        self.assertIn(prompt, reply.text)
        self.assertEqual(reply.analysis.script, "tamil_unicode")

    async def test_missing_cloud_credentials(self) -> None:
        provider = CloudProvider(api_key="")
        with self.assertRaises(MissingCredentialsError):
            await provider.generate([{"role": "user", "content": "hi"}])

    async def test_local_provider_unavailable(self) -> None:
        provider = LocalProvider(base_url="http://127.0.0.1:59998", timeout=0.5)
        with self.assertRaises(ProviderError):
            await provider.generate([{"role": "user", "content": "hi"}])
