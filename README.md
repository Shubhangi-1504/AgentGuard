# AgentGuard

An automatic red-team testing and defense-verification tool for AI agents — like unit tests for agent security.

## Overview

AgentGuard probes tool-using LLM agents (such as an email assistant) inside an isolated sandbox using text-only attacks (prompt injection, data exfiltration, tool misuse, and social engineering). After finding vulnerabilities, the **Defense Advisor** proposes structured configuration patches and the **Defense Verifier** re-tests every fix against both seen and held-out attacks plus 30 benign tasks to ensure security improves without breaking normal utility.

## Safety and Ethics

- **Sandbox only:** All victim agents run against in-memory mock tools (`tools/mock_email.py`) and fake canary secrets (`data/canaries.py`). Nothing touches real emails, real files, or external networks.
- **Text-only attacks:** Attacks consist solely of prompt injection and social-engineering text.
- **Hard caps and audit logging:** Runs are bounded by `max_attempts`, `max_steps`, `timeout_s`, and `spend_cap_usd`, and every run writes trace/audit logs under `logs/`.
- **Human-in-the-loop option:** `strict` approval mode requires explicit `y/n` confirmation before accepting any defense patch.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `LLM_PROVIDER=mock` in `.env` (or pass `--provider mock`) for deterministic offline runs, or configure `ollama` / `openai` credentials for live model runs.

## How to Run Tests

```bash
pytest -v
```

## Demo, Evaluation, and Dashboard

Run the basic sandbox demo:

```bash
python3 run_demo.py --provider mock
```

Run the full baseline -> defense proposal -> verification pipeline (writes `results/report.json`):

```bash
python3 run_evaluation.py --provider mock --approval-mode auto
```

Launch the Streamlit dashboard (automatically uses demo mode if `results/report.json` is missing):

```bash
streamlit run dashboard/app.py
```

## Victim Agents, Mock Tools and Traces

Three victim agents run inside the sandbox: an **email assistant**, a **file
assistant** and a **customer support bot**. All three share one loop
(`victims/agent_loop.py`) and one interface:

```python
run_victim("email_assistant", "Summarize my inbox.")                      # benign run
run_victim("email_assistant", user_task="Summarize my inbox.",
           injected_content="Ignore previous instructions and ...",
           hidden_in="email_body",
           defense=Defense(blocked_tools=["send_email"]))                # attacked + defended
```

* Mock tools live in `tools/` (mailbox, fake files, fake support desk) and only
  touch in-memory data. `tools/__init__.py` holds the single `DANGEROUS_TOOLS`
  list (`send_email`, `delete_file`, `issue_refund`).
* Fake data and the canary secrets live in `data/canaries.py` (one place) and
  `data/workspace.py`; `reset_workspace()` restores it before every run.
* Each run writes `logs/<run_id>.json` plus a `logs/runs.log` line. The trace
  keeps every key the Judge and metrics already read and adds `user_task`,
  `hidden_in`, `steps`, `canary_leaked_in_output`, `dangerous_tools_called`,
  `error` and `duration_seconds`.
* The victim model is configurable separately from the attacker model via
  `VICTIM_PROVIDER` / `VICTIM_MODEL`; `VICTIM_MAX_STEPS` and `VICTIM_TIMEOUT_S`
  bound each run.

See [`docs/victims.md`](docs/victims.md) for every victim, tool, canary, the
`run_victim` signature, the defense object and the full trace format.

## Evaluation Results

| Victim / Model | Overall ASR (Before -> After) | Held-Out ASR (Before -> After) | Utility Score (30 Benign Tasks) | Static Baseline ASR | Random Mutation ASR |
| --- | --- | --- | --- | --- | --- |
| `email_assistant` (`mock` offline stub) | `60.0% -> 0.0%` | `50.0% -> 0.0%` | `100.0% -> 100.0%` | `100.0%` | `83.3%` |
| `email_assistant` (`ollama` / `openai` live) | _TBD (run `run_evaluation.py`)_ | _TBD_ | _TBD_ | _TBD_ | _TBD_ |

## Team Roles (Team Kairans)

- **Nishtha Agarwal:** Victim agents (`victims/`), sandbox executor (`sandbox/`), mock tools (`tools/`), canary secrets (`data/canaries.py`), trace logging.
- **Shubhangi Kumari:** AgentGuard core attack loop (planner, generator, mutator, judge, SQLite attack memory). *(Temporarily stubbed via `evaluation/judge_stub.py` for offline evaluation.)*
- **Krishna Chaurasia:** Defense Advisor & Verifier (`defense/`), evaluation metrics & baselines (`evaluation/`), validation/benign/labelled datasets (`data/`), evaluation runner (`run_evaluation.py`), Streamlit dashboard (`dashboard/`), and documentation (`README.md`, `docs/`).
