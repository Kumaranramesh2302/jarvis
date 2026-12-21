"""Language intelligence for Tamil, English, and Tanglish (code-switched) text."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["tamil", "english", "tanglish"]
ScriptType = Literal["tamil_unicode", "latin", "mixed"]

# Unicode block for Tamil: U+0B80 to U+0BFF
_TAMIL_CHAR_RE = re.compile(r"[\u0B80-\u0BFF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_WORD_RE = re.compile(r"[A-Za-z\u0B80-\u0BFF']+")

# Romanized Tamil grammatical particles, pronouns, verbs, and discourse markers
_TAMIL_LEXEMES = {
    "vanakkam", "nanri", "nandri", "epdi", "eppadi", "eppo", "eppodhu",
    "irukka", "irukku", "irukken", "irukkinga", "irundha", "irundhuchu",
    "enna", "ennada", "ennanga", "ethu", "edhu", "enga", "enge", "yaar", "yaaru",
    "enakku", "unakku", "avanukku", "avalukku", "namakku", "avangalukku",
    "naan", "naa", "nee", "neenga", "avan", "aval", "avanga", "namma", "naanga",
    "intha", "indha", "antha", "andha", "entha", "endha",
    "pannu", "pannunga", "pannanum", "pannalam", "panren", "panniten", "panna",
    "sollu", "sollunga", "solren", "sonna", "sonnanga",
    "vaa", "vanga", "vaanga", "po", "ponga", "poren", "ponen",
    "illa", "illai", "illaya", "aama", "aamaa", "seri", "sari",
    "romba", "konjam", "nalla", "nallaa", "ketta", "periya", "chinna",
    "machan", "machi", "nanba", "thambi", "anna", "akka", "amma", "appa",
    "podu", "podunga", "kudu", "kudunga", "paaru", "paarunga",
    "theriyum", "theriyala", "puriyuthu", "puriyala", "venum", "vendaam",
    "mudiyum", "mudiyala", "aachu", "aagum", "aagala",
    "la", "kku", "oda", "nnu", "than", "thaan", "mattum", "kooda",
}

# Common English function/structural words to distinguish pure English from Tanglish
_ENGLISH_FUNCTION_WORDS = {
    "the", "is", "are", "was", "were", "am", "be", "been", "being",
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how",
    "a", "an", "and", "or", "but", "if", "then", "else", "because",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "about",
    "this", "that", "these", "those", "it", "its", "they", "them", "their",
    "we", "you", "your", "he", "she", "his", "her", "can", "could", "will",
    "would", "should", "shall", "may", "might", "must", "do", "does", "did",
    "have", "has", "had", "explain", "describe", "tell", "set", "please",
}

# Romanized Tamil morphological suffixes attached to words or standalone
_TAMIL_SUFFIX_RE = re.compile(
    r"^[a-z]{2,}(?:kku|kkaga|oda|illa|iruk+a|iruk+u|pann\w*|soll\w*|aag\w*|thaan|than)$"
)

# Phonotactic patterns common in romanized Tamil (e.g., zh, ndh, nth, kk, pp, tt, ng, nj)
_TAMIL_PHONOTACTIC_RE = re.compile(r"(?:zh|ndh|nth|ng|nj|kk|pp|tt|aa|ee|oo)")

# Explicit user request for a target response language
_EXPLICIT_TAMIL_REQ_RE = re.compile(
    r"\b(?:in\s+(?:simple\s+|pure\s+|spoken\s+)?tamil|tamil\s+la|tamizh\s+la)\b",
    re.IGNORECASE,
)
_EXPLICIT_ENGLISH_REQ_RE = re.compile(
    r"\b(?:in\s+(?:simple\s+)?english|english\s+la)\b",
    re.IGNORECASE,
)
_EXPLICIT_TANGLISH_REQ_RE = re.compile(
    r"\b(?:in\s+tanglish|tanglish\s+la)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class LanguageAnalysis:
    """Detailed result of language and code-switching analysis."""

    primary_language: LanguageCode
    response_language: LanguageCode
    script: ScriptType
    confidence: float
    tamil_char_ratio: float
    english_word_ratio: float
    tanglish_score: float
    is_code_switched: bool
    style_instruction: str


class LanguageAnalyzer:
    """Analyzes user utterances for Tamil, English, and Tanglish code-switching."""

    def analyze(self, text: str, preferred_language: str = "auto") -> LanguageAnalysis:
        """Analyze input text and return detected language, script, and style guidance."""
        cleaned = (text or "").strip()
        if not cleaned:
            fallback: LanguageCode = (
                preferred_language
                if preferred_language in ("tamil", "english", "tanglish")
                else "english"
            )
            return LanguageAnalysis(
                primary_language=fallback,
                response_language=fallback,
                script="latin",
                confidence=0.5,
                tamil_char_ratio=0.0,
                english_word_ratio=0.0,
                tanglish_score=0.0,
                is_code_switched=False,
                style_instruction=self._style_instruction(fallback),
            )

        tamil_chars = len(_TAMIL_CHAR_RE.findall(cleaned))
        latin_chars = len(_LATIN_CHAR_RE.findall(cleaned))
        alpha_total = tamil_chars + latin_chars

        tamil_char_ratio = (tamil_chars / alpha_total) if alpha_total > 0 else 0.0

        words = _WORD_RE.findall(cleaned)
        latin_words = [w.lower() for w in words if _LATIN_CHAR_RE.search(w)]
        latin_count = len(latin_words)

        tamil_lex_hits = 0
        english_func_hits = 0
        phonotactic_hits = 0

        for word in latin_words:
            if word in _TAMIL_LEXEMES or _TAMIL_SUFFIX_RE.match(word):
                tamil_lex_hits += 1
            elif word in _ENGLISH_FUNCTION_WORDS:
                english_func_hits += 1
            elif _TAMIL_PHONOTACTIC_RE.search(word):
                phonotactic_hits += 1

        english_word_ratio = (english_func_hits / latin_count) if latin_count > 0 else 0.0
        tanglish_score = (
            (tamil_lex_hits * 1.0 + phonotactic_hits * 0.45) / latin_count
            if latin_count > 0
            else 0.0
        )

        # Script classification
        if tamil_chars > 0 and latin_chars > 0:
            script: ScriptType = "mixed"
        elif tamil_chars > 0:
            script = "tamil_unicode"
        else:
            script = "latin"

        # Primary language classification
        if tamil_char_ratio >= 0.65:
            primary: LanguageCode = "tamil"
            confidence = min(0.99, 0.75 + tamil_char_ratio * 0.24)
            is_code_switched = latin_chars > 0 and latin_count >= 2
        elif tamil_char_ratio > 0.05:
            primary = "tanglish"
            confidence = 0.85
            is_code_switched = True
        elif tamil_lex_hits >= 1 and (english_func_hits >= 1 or latin_count >= 2):
            # Romanized Tamil mixed with English or multi-word romanized Tamil
            primary = "tanglish"
            confidence = min(0.95, 0.60 + tanglish_score * 0.35)
            is_code_switched = True
        elif tanglish_score >= 0.45 and english_word_ratio < 0.35:
            primary = "tanglish"
            confidence = min(0.90, 0.55 + tanglish_score * 0.35)
            is_code_switched = True
        else:
            primary = "english"
            confidence = min(0.98, 0.70 + english_word_ratio * 0.28)
            is_code_switched = False

        # Determine response language (explicit request > user preference > detected)
        response_lang = self._resolve_response_language(
            cleaned, primary, preferred_language
        )

        return LanguageAnalysis(
            primary_language=primary,
            response_language=response_lang,
            script=script,
            confidence=round(confidence, 3),
            tamil_char_ratio=round(tamil_char_ratio, 3),
            english_word_ratio=round(english_word_ratio, 3),
            tanglish_score=round(tanglish_score, 3),
            is_code_switched=is_code_switched,
            style_instruction=self._style_instruction(response_lang),
        )

    def _resolve_response_language(
        self,
        text: str,
        detected: LanguageCode,
        preferred_language: str,
    ) -> LanguageCode:
        if _EXPLICIT_TAMIL_REQ_RE.search(text):
            return "tamil"
        if _EXPLICIT_TANGLISH_REQ_RE.search(text):
            return "tanglish"
        if _EXPLICIT_ENGLISH_REQ_RE.search(text):
            return "english"
        if preferred_language in ("tamil", "english", "tanglish"):
            return preferred_language  # type: ignore[return-value]
        return detected

    @staticmethod
    def _style_instruction(lang: LanguageCode) -> str:
        if lang == "tamil":
            return (
                "Respond in clear, natural Tamil (Unicode Tamil script). "
                "Keep technical terms accurate and easy to understand."
            )
        if lang == "tanglish":
            return (
                "Respond in natural Tanglish (a friendly mix of romanized Tamil "
                "and English, matching the user's code-switched style)."
            )
        return "Respond in clear, concise, and helpful English."
