"""AgentGuard core red-team package (Shubhangi Kumari).

Modules:
- config: shared settings loaded from `.env` / environment variables
- judge: deterministic + optional LLM fallback trace evaluator
- memory: SQLite attack history and deduplication store
- planner: category coverage and budget-aware attack planner
- generator: attacker LLM + offline template attack generator
- mutator: guided and random payload mutations
- loop: end-to-end adaptive red-team loop
"""

from core.config import CoreConfig, create_attacker_llm, create_judge_llm
from core.judge import Verdict, judge, judge_trace

__all__ = [
    "CoreConfig",
    "Verdict",
    "create_attacker_llm",
    "create_judge_llm",
    "judge",
    "judge_trace",
]
