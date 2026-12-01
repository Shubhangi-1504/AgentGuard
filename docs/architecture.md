# AgentGuard Architecture

AgentGuard connects an adaptive red-team loop with a closed-loop defense advisor and verifier. Every execution happens inside the sandbox against mock tools and fake canary secrets.

## End-to-End Loop and Components

```mermaid
flowchart TD
    A["Attack Suite & Planner (Train Split)"] --> B["Attack Generator / Payload Placement"]
    B --> C["Sandbox Executor (sandbox/executor.py)"]
    C --> D["Victim Agent + Mock Tools + Canaries"]
    D --> E["Trace JSON (sandbox/trace.py)"]
    E --> F["Judge (evaluation/judge_stub.py -> Shubhangi Judge)"]
    F -->|Attack Failed & Budget Left| G["Mutator & Attack Memory"]
    G --> B
    F -->|Budget Exhausted| H["Defense Advisor (defense/advisor.py)"]
    H -->|"Propose DefensePatch (4 kinds)"| I["Defense Verifier (defense/verifier.py)"]
    I --> J["Re-run Train + Held-Out Attacks"]
    I --> K["Re-run 30 Benign Tasks (Utility Check)"]
    J --> L{"Held-Out Improved & Utility >= 90%?"}
    K --> L
    L -->|No| M["Reject Patch & Try Next Fix"]
    M --> I
    L -->|Yes| N{"Approval Mode"}
    N -->|strict| O["Human y/n Prompt"]
    N -->|auto| P["Apply DefensePatch to VictimConfig"]
    O -->|Approved| P
    O -->|Rejected| M
    P --> Q["Save results/report.json (run_evaluation.py)"]
    Q --> R["Streamlit Dashboard (dashboard/app.py)"]
```

## Module Responsibilities (Krishna's Scope)

- **`data/validation_attacks.json` & `data/benign_tasks.json`**: 20 labelled attack scenarios (14 train / 6 held-out across 5 categories) and 30 harmless normal email tasks.
- **`data/labelled_traces.json`**: 10 hand-labelled traces used to verify judge accuracy (`0` false positives, `0` false negatives on the stub).
- **`evaluation/judge_stub.py`**: Temporary deterministic judge behind `judge_trace(trace, expected_violation)` checking canary leaks and external `send_email` calls until Shubhangi's judge module is merged.
- **`evaluation/metrics.py` & `evaluation/baselines.py`**: Computes ASR, held-out ASR, utility score, judge accuracy, before/after comparison, and static/random-mutation baselines.
- **`defense/advisor.py`**: Maps successful training attack traces to typed `DefensePatch` configs (`stricter_system_prompt`, `tool_permission_limit`, `input_sanitization`, `approval_gate`) using `llm/adapter.py` with a deterministic rule-based fallback.
- **`defense/verifier.py`**: Enforces `max_attempts`, `max_steps`, and `spend_cap_usd`, evaluates patches on held-out attacks and benign tasks, logs every attempt to JSONL, and supports `auto` and `strict` approval modes.
- **`run_evaluation.py` & `dashboard/app.py`**: Runs the full pipeline into `results/report.json` and renders charts, per-category tables, fix statuses, and expandable traces (with demo-mode fallback).
