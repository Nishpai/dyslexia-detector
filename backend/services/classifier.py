"""
Heuristic dyslexia indicator analysis.
This is a screening aid only and not a medical diagnosis.
"""
import re
from typing import List, Literal, TypedDict

ClassificationKind = Literal["low_risk", "medium_risk", "high_risk", "inconclusive"]


class ClassificationResult(TypedDict):
    classification: ClassificationKind
    confidence: float
    indicators: List[str]
    summary: str
    recommendation: str


TOKEN_RE = re.compile(r"[A-Za-z']+")

# ---------------------------------------------------------------------------
# Pattern sets
# ---------------------------------------------------------------------------

# Stand-alone b/d, p/q adjacency (OCR artefacts of reversed letters)
ADJACENT_REVERSAL_RE = [
    re.compile(r"\bb\s+d\b|\bd\s+b\b", re.IGNORECASE),
    re.compile(r"\bp\s+q\b|\bq\s+p\b", re.IGNORECASE),
]

# In-word bâ†”d and pâ†”q substitutions in common short words
# e.g. "dook"â†’book, "bog"â†’dog, "ped"â†’bed, "qlay"â†’play
INWORD_BD_CONFUSION = re.compile(
    r"\b(dook|dox|doy|dye|dike|dent|dest|dit|dand|danana|dug|dug|"
    r"bog|bog|bard|bard|"
    r"ped|pig|pin|pan|pot|pox|poy|"
    r"qat|qlay|quit|qen|qig|qin|qan|qot|qox|"
    r"dab|dib|dud|bad|bid|bod|bud|dab|dob)\b",
    re.IGNORECASE,
)

# Phonetic / sound-alike spellings (expanded to 40+ patterns)
PHONETIC_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in [
        r"\bbecoz\b|\bbecos\b|\bbecus\b|\bcuz\b|\bcoz\b",
        r"\bskool\b|\bskuul\b|\bscool\b",
        r"\bfrend\b|\bfrens\b|\bfrnd\b",
        r"\bnite\b|\btonite\b|\btonight\b",
        r"\bwot\b|\bwots\b",
        r"\bgona\b|\bgonna\b|\bgunna\b",
        r"\bwanna\b|\bwana\b",
        r"\bcame\b.*\bkame\b|\bkame\b",
        r"\bthey\b.*\bdey\b|\bdey\b",
        r"\btheir\b.*\bder\b|\bder\b",
        r"\bpeople\b.*\bpeeple\b|\bpeeple\b",
        r"\bsaid\b.*\bsed\b|\bsed\b",
        r"\bwas\b.*\bwoz\b|\bwoz\b",
        r"\bhave\b.*\bhav\b|\bhav\b",
        r"\bcome\b.*\bkum\b|\bkum\b",
        r"\bsome\b.*\bsum\b|\bsum\b",
        r"\bwith\b.*\bwif\b|\bwif\b|\bwiv\b",
        r"\bwhen\b.*\bwen\b|\bwen\b",
        r"\bwhere\b.*\bwer\b|\bwer\b",
        r"\bwhat\b.*\bwat\b|\bwat\b",
        r"\bknow\b.*\bno\b|\bnow\b.*\bnow\b",
        r"\byour\b.*\byor\b|\byor\b",
        r"\bbecause\b.*\bcause\b|\bcaus\b",
        r"\bschool\b.*\bskhool\b|\bskhool\b",
        r"\bfriend\b.*\bfrend\b",
        r"\bplaying\b.*\bplaying\b|\bplaing\b",
        r"\bgoing\b.*\bgowing\b|\bgowing\b",
        r"\bwriting\b.*\briting\b|\briting\b",
        r"\bread\b.*\bred\b",
        r"\blight\b.*\blite\b|\blite\b",
        r"\bright\b.*\brite\b|\brite\b",
        r"\bright\b.*\bright\b|\bwrigt\b",
        r"\bnight\b.*\bnite\b",
        r"\bfight\b.*\bfite\b|\bfite\b",
        r"\bthought\b.*\bthort\b|\bthort\b",
        r"\bthere\b.*\bdere\b|\bdere\b",
        r"\bhouse\b.*\bhows\b|\bhows\b",
        r"\banother\b.*\banuvver\b|\banuvver\b",
        r"\bchildren\b.*\bchilren\b|\bchilren\b",
    ]
]

# Common high-frequency words with typical dyslexic transpositions
TRANSPOSITION_WORDS = {
    "teh": "the", "hte": "the", "adn": "and", "nad": "and",
    "wiht": "with", "hwat": "what", "waht": "what",
    "tehy": "they", "thye": "they",
    "form": "from", "form": "from",
    "taht": "that", "htis": "this", "thsi": "this",
    "form": "from", "fomr": "from",
    "yoru": "your", "yuor": "your",
    "soem": "some", "smoe": "some",
    "haveing": "having", "makeing": "making",
    "wriet": "write", "wirte": "write",
    "becuase": "because", "ebcause": "because",
    "recieve": "receive", "beleive": "believe",
    "freind": "friend", "poeple": "people",
    "acually": "actually", "definately": "definitely",
    "siad": "said", "whta": "what",
    "tow": "two", "ot": "to",
    "fo": "of", "doe": "do",
    "hsi": "his", "shes": "she's",
}

# Common omission patterns: letter dropped from familiar words
# These are OCR+handwriting-safe (checking for missing silent/common letters)
OMISSION_WORDS = {
    "wen": "when", "wer": "were", "wich": "which", "wile": "while",
    "woud": "would", "coud": "could", "sould": "should",
    "mabe": "maybe", "colud": "could",
    "wat": "what", "wy": "why",
    "paly": "play", "palying": "playing",
    "stoped": "stopped", "droped": "dropped",
    "runing": "running", "swiming": "swimming",
    "begining": "beginning",
    "geting": "getting", "comming": "coming",
    "writng": "writing", "writin": "writing",
    "reeding": "reading", "speling": "spelling",
    "leter": "letter", "leters": "letters",
    "numbr": "number", "numbrs": "numbers",
    "remeber": "remember", "remembr": "remember",
    "diferent": "different", "diffrent": "different",
    "intresting": "interesting",
    "importnt": "important", "importan": "important",
}


# ---------------------------------------------------------------------------
# Feature extraction helpers
# ---------------------------------------------------------------------------

def _tokenize_words(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


def _count_adjacent_reversals(text: str) -> int:
    total = 0
    for pat in ADJACENT_REVERSAL_RE:
        total += len(pat.findall(text))
    return total


def _count_inword_bd_confusion(text: str) -> int:
    return len(INWORD_BD_CONFUSION.findall(text))


def _count_phonetic_spellings(text: str) -> int:
    total = 0
    for pat in PHONETIC_PATTERNS:
        if pat.search(text):
            total += 1
    return total


def _find_transpositions(words: List[str]) -> List[str]:
    found = []
    for w in words:
        if w in TRANSPOSITION_WORDS:
            found.append(f"'{w}' (likely '{TRANSPOSITION_WORDS[w]}')")
    return found


def _find_omissions(words: List[str]) -> List[str]:
    found = []
    for w in words:
        if w in OMISSION_WORDS:
            found.append(f"'{w}' (likely '{OMISSION_WORDS[w]}')")
    return found


def _count_within_word_mixed_case(raw_words: List[str]) -> int:
    """Count words like 'tHe', 'wRIte' â€” mid-word caps are a dyslexia marker."""
    count = 0
    for w in raw_words:
        if len(w) < 2:
            continue
        # Ignore fully-upper, title-case, and fully-lower words
        if w.isupper() or w.islower() or (w[0].isupper() and w[1:].islower()):
            continue
        if any(ch.isupper() for ch in w[1:]):
            count += 1
    return count


def _count_repeated_letter_words(words: List[str]) -> int:
    return sum(1 for w in words if re.search(r"(.)\1{2,}", w))


def _count_vowelless_long_words(words: List[str]) -> int:
    vowels = set("aeiou")
    return sum(1 for w in words if len(w) >= 5 and not any(ch in vowels for ch in w))


def _text_noise_ratio(text: str) -> float:
    if not text:
        return 1.0
    meaningful = sum(1 for ch in text if ch.isalpha() or ch.isspace())
    return max(0.0, min(1.0, 1.0 - (meaningful / max(len(text), 1))))


def _count_unusual_spacing(text: str) -> int:
    """Words run together or separated with extra spaces."""
    return len(re.findall(r"\s{3,}", text)) + len(re.findall(r"[a-zA-Z]{20,}", text))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def analyze_text_for_indicators(text: str, is_image_only: bool) -> ClassificationResult:
    clean_text = (text or "").strip()
    indicators: List[str] = []
    score = 0

    if not clean_text:
        return ClassificationResult(
            classification="inconclusive",
            confidence=0.32,
            indicators=["No readable text was extracted from this sample."],
            summary="The sample did not produce enough readable text for analysis.",
            recommendation=(
                "Use a clearer, well-lit image with good contrast, or upload a PDF/DOCX."
                if is_image_only
                else "Upload a longer sample with at least a few sentences."
            ),
        )

    lower_text = clean_text.lower()
    words_lower = _tokenize_words(clean_text)
    # Preserve original casing for mixed-case detection
    raw_words = TOKEN_RE.findall(clean_text)
    word_count = len(words_lower)

    if word_count < 4:
        return ClassificationResult(
            classification="inconclusive",
            confidence=0.35,
            indicators=["Sample is too short to evaluate reliably."],
            summary="Not enough written content to score dyslexia indicators.",
            recommendation="Provide at least 2â€“3 full sentences to improve reliability.",
        )

    # Short sample penalty
    if word_count < 12:
        indicators.append("Sample is short; confidence is reduced for very small writing samples.")
        score += 4

    # 1. Adjacent letter reversals (b d, p q written side by side)
    adj_rev = _count_adjacent_reversals(clean_text)
    if adj_rev > 0:
        indicators.append(
            f"Adjacent letter reversal pairing (b/d or p/q) detected: {adj_rev} instance(s)."
        )
        score += min(12 + adj_rev * 5, 30)

    # 2. In-word bâ†”d / pâ†”q confusion
    inword_bd = _count_inword_bd_confusion(clean_text)
    if inword_bd > 0:
        indicators.append(
            f"In-word b/d or p/q letter confusion detected: {inword_bd} word(s)."
        )
        score += min(10 + inword_bd * 6, 28)

    # 3. Letter transpositions in common words
    transpositions = _find_transpositions(words_lower)
    if transpositions:
        sample = ", ".join(transpositions[:4])
        indicators.append(
            f"Letter reversals/transpositions in common words: {sample}."
        )
        score += min(10 + len(transpositions) * 5, 30)

    # 4. Letter omissions in common words
    omissions = _find_omissions(words_lower)
    if omissions:
        sample = ", ".join(omissions[:4])
        indicators.append(
            f"Possible letter omissions detected: {sample}."
        )
        score += min(8 + len(omissions) * 4, 24)

    # 5. Phonetic misspellings / sound-alike spellings
    phonetic_hits = _count_phonetic_spellings(lower_text)
    if phonetic_hits > 0:
        indicators.append(
            f"Phonetic/sound-based spelling patterns detected: {phonetic_hits} type(s)."
        )
        score += min(8 + phonetic_hits * 5, 25)

    # 6. Mixed inner capitalisation (e.g. 'tHe', 'wRIte')
    mixed_case = _count_within_word_mixed_case(raw_words)
    if mixed_case > 0:
        indicators.append(
            f"Irregular mid-word capitalisation: {mixed_case} word(s) (e.g. 'tHe')."
        )
        score += min(mixed_case * 5, 20)

    # 7. Repeated letter sequences
    repeated = _count_repeated_letter_words(words_lower)
    if repeated > 0:
        indicators.append(
            f"Repeated-letter spellings: {repeated} token(s) (e.g. 'goood')."
        )
        score += min(repeated * 5, 15)

    # 8. Vowelless long words (likely failed OCR or letter omission)
    vowelless = _count_vowelless_long_words(words_lower)
    if vowelless > 0:
        indicators.append(
            f"Atypical vowelless tokens (â‰¥5 chars): {vowelless} â€” possible omission or noise."
        )
        score += min(vowelless * 4, 12)

    # 9. Unusual spacing / words run together
    spacing = _count_unusual_spacing(clean_text)
    if spacing > 1:
        indicators.append("Irregular spacing or run-together words observed.")
        score += min(spacing * 4, 14)

    # 10. Predominant mid-sentence capitalisation (unusual caps rhythm)
    caps_count = len(re.findall(r"\b[A-Z][a-z*]+\b", clean_text))
    if word_count > 5 and caps_count / word_count > 0.55:
        indicators.append("Unusual capitalisation rhythm across the text.")
        score += 8

    # 11. High OCR-noise ratio
    noise_ratio = _text_noise_ratio(clean_text)
    if noise_ratio > 0.30:
        indicators.append("High non-alphabetic noise in extracted text; quality may reduce reliability.")
        score += 4

    # 12. Short average word length (simplified vocabulary)
    avg_len = sum(len(w) for w in words_lower) / word_count
    if avg_len < 3.2 and word_count > 10:
        indicators.append(
            f"Short average word length ({avg_len:.1f} chars) may indicate simplified writing."
        )
        score += 7

    score = min(score, 100)

    # Confidence calibration
    sample_factor = min(1.0, word_count / 40)
    quality_penalty = 0.15 if noise_ratio > 0.45 else (0.08 if noise_ratio > 0.30 else 0.0)

    if score >= 60:
        classification: ClassificationKind = "high_risk"
        base_confidence = 0.80
        summary = "Multiple indicators associated with dyslexia were found. This is a screening result, not a diagnosis."
        recommendation = "A professional assessment with an educational psychologist or specialist is strongly recommended."
    elif score >= 35:
        classification = "medium_risk"
        base_confidence = 0.68
        summary = "Several patterns that may warrant attention were observed in this writing sample."
        recommendation = "Monitor writing and reading over time; consider a formal screening or professional evaluation."
    elif score >= 10:
        classification = "low_risk"
        base_confidence = 0.62
        summary = "Few indicators found; this sample suggests lower risk."
        recommendation = "Continue to support literacy; reassess with a larger sample if concerns persist."
    else:
        classification = "low_risk"
        base_confidence = 0.50
        summary = "No strong dyslexia indicators detected in this sample."
        recommendation = "This tool is for screening only. Always consult a professional for a formal diagnosis."

    confidence = max(0.35, min(0.92, base_confidence * (0.78 + 0.22 * sample_factor) - quality_penalty))
    confidence = round(confidence, 2)

    if not indicators:
        indicators.append("No strong linguistic indicators detected in this sample.")

    return ClassificationResult(
        classification=classification,
        confidence=confidence,
        indicators=indicators,
        summary=summary,
        recommendation=recommendation,
    )

