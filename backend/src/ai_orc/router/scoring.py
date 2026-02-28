"""Request scoring engine for intelligent LLM model selection.

Analyzes requests across multiple dimensions to determine the optimal
model tier (HEAVY/MEDIUM/LIGHT) for each request.
"""

import re
from dataclasses import dataclass

from ai_orc.router.providers.base import ModelTier


@dataclass
class RequestScore:
    token_estimate: float = 0.0
    reasoning_complexity: float = 0.0
    code_density: float = 0.0
    domain_specificity: float = 0.0
    creativity_required: float = 0.0
    precision_required: float = 0.0
    context_dependency: float = 0.0
    multi_step: float = 0.0
    structured_output: float = 0.0
    language_complexity: float = 0.0

    @property
    def total(self) -> float:
        weights = {
            "token_estimate": 0.05,
            "reasoning_complexity": 0.20,
            "code_density": 0.10,
            "domain_specificity": 0.10,
            "creativity_required": 0.10,
            "precision_required": 0.15,
            "context_dependency": 0.05,
            "multi_step": 0.10,
            "structured_output": 0.05,
            "language_complexity": 0.10,
        }
        return sum(getattr(self, k) * v for k, v in weights.items())

    @property
    def recommended_tier(self) -> ModelTier:
        score = self.total
        if score >= 0.65:
            return ModelTier.HEAVY
        if score >= 0.35:
            return ModelTier.MEDIUM
        return ModelTier.LIGHT


REASONING_KEYWORDS = [
    "analyze", "evaluate", "compare", "synthesize", "design", "architect",
    "strategy", "optimize", "trade-off", "implications", "recommend",
    "prioritize", "diagnose", "investigate", "hypothesize",
]

CODE_PATTERNS = [
    r"```\w*\n",
    r"def \w+\(",
    r"class \w+[:\(]",
    r"import \w+",
    r"function\s+\w+",
    r"const\s+\w+\s*=",
]

MULTI_STEP_INDICATORS = [
    "step by step", "first.*then", "break down", "decompose",
    "plan", "workflow", "pipeline", "sequence", "phases",
]


def score_request(prompt: str, system_prompt: str | None = None) -> RequestScore:
    """Analyze a request and produce a multi-dimensional score."""
    text = f"{system_prompt or ''} {prompt}".lower()
    score = RequestScore()

    words = text.split()
    word_count = len(words)
    char_count = len(text)
    token_estimate = char_count / 4

    score.token_estimate = min(token_estimate / 5000, 1.0)

    reasoning_hits = sum(1 for kw in REASONING_KEYWORDS if kw in text)
    score.reasoning_complexity = min(reasoning_hits / 5, 1.0)

    code_hits = sum(1 for pattern in CODE_PATTERNS if re.search(pattern, text))
    score.code_density = min(code_hits / 3, 1.0)

    question_marks = text.count("?")
    technical_words = sum(1 for w in words if len(w) > 10)
    score.domain_specificity = min((technical_words + question_marks * 2) / 15, 1.0)

    creative_words = ["creative", "novel", "innovative", "brainstorm", "imagine", "generate"]
    creative_hits = sum(1 for w in creative_words if w in text)
    score.creativity_required = min(creative_hits / 3, 1.0)

    precision_words = ["exact", "precise", "accurate", "specific", "correct", "verify", "validate"]
    precision_hits = sum(1 for w in precision_words if w in text)
    score.precision_required = min(precision_hits / 3, 1.0)

    if word_count > 500:
        score.context_dependency = min(word_count / 2000, 1.0)

    multi_hits = sum(1 for indicator in MULTI_STEP_INDICATORS if indicator in text)
    score.multi_step = min(multi_hits / 3, 1.0)

    json_indicators = ["json", "yaml", "xml", "csv", "table", "format", "schema", "structured"]
    struct_hits = sum(1 for w in json_indicators if w in text)
    score.structured_output = min(struct_hits / 3, 1.0)

    avg_word_len = sum(len(w) for w in words) / max(word_count, 1)
    sentence_count = max(text.count(".") + text.count("!") + text.count("?"), 1)
    avg_sentence_len = word_count / sentence_count
    score.language_complexity = min((avg_word_len / 8 + avg_sentence_len / 30) / 2, 1.0)

    return score
