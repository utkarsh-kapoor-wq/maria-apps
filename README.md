# ForgeAI — The Agent That Builds Agents
**OceanAI · Campus Recruitment Assessment**

ForgeAI is an autonomous meta-agent system. Given a one-paragraph natural language brief and a folder of documents, ForgeAI interviews the requester, drafts an agent definition, verifies groundability against source material, generates a comprehensive evaluation suite, evaluates the agent using an unbiased LLM-as-a-judge with deterministic fallbacks, and executes a self-improving critic-optimizer loop until evaluation criteria are satisfied or iteration budgets expire.

---

## 🌟 Core Architecture & Pipeline

ForgeAI runs in 7 sequential stages followed by a runnable product:

```
Brief + Documents
       │
       ▼
 [Stage 1] Intake Interviewer ──────────► requirements.yaml
       │
       ▼
 [Stage 2] Groundability Guard ─────────► groundability.yaml (Hard stop on ungrounded topics)
       │
       ▼
 [Stage 3] Agent Generator ─────────────► agent_definition.yaml / .json (Declarative agent spec)
       │
       ▼
 [Stage 4] Eval Generator ──────────────► eval_set.json (≥20 cases: answerable, refusal, edge)
       │
       ▼
 [Stage 5] Automated Judge ─────────────► scorecard_iter_N.json (Grounded + Correct + Refusal)
       │
       ▼
 [Stage 6] Critic–Optimizer Loop ───────► iteration_log.json (Targeted fixes, max 3 iterations)
       │
       ▼
 [Stage 7] Honest Reporting ────────────► report.md (Discloses remaining failures and explanations)
       │
       ▼
 [Stage 8] Runnable Chat Product ───────► forge-run (Interactive terminal CLI session)
```

---

## 🚀 Quick Start

### 1. Installation

```bash
git clone https://github.com/utkarsh-kapoor-wq/maria-apps.git
cd maria-apps
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and set your Groq API key:

```bash
cp .env.example .env
# Edit .env and insert:
# GROQ_API_KEY=your_key_here
```

### 3. Run the Factory

To build an agent unattended from a brief and document folder:

```bash
# Example: Run A (Maritime HR Assistant)
python3 -m forgeai.main forge --brief demos/run_a_hr/brief.txt --documents demos/run_a_hr/documents/ --output demos/run_a_hr --name hr_agent --yes

# Example: Run B (Ship Spares Procurement Assistant)
python3 -m forgeai.main forge --brief demos/run_b_procurement/brief.txt --documents demos/run_b_procurement/documents/ --output demos/run_b_procurement/name procurement_agent --yes
```

### 4. Chat with the Produced Agent

```bash
python3 -m forgeai.main forge-run --definition demos/run_a_hr/artifacts/agent_definition_final.yaml --documents demos/run_a_hr/documents/
```

---

## 🛠️ Tool Registry

ForgeAI ships with an extensible tool registry with selective attachment:
- **`csv_lookup`**: Tabular search for structured inventory catalogues and parts lists.
- **`calculator`**: Safe AST-based mathematical evaluation (no `eval()`).
- **`current_date`**: ISO timestamp and calendar calculations for date-relative queries.
- **`weather`**: Keyless Open-Meteo API (only attached if explicitly required by brief).

*Part of the factory verification is that an HR agent will never have a weather or catalogue tool attached, preserving strict tool discipline.*

---

## ⚖️ Judge & Bias Mitigations

The LLM-as-a-judge system defends against well-documented LLM evaluation failure modes:
1. **Position Bias**: Agent response and reference evidence follow fixed presentation order.
2. **Self-Preference Bias**: The judge model (`mixtral-8x7b-32768`) is structurally distinct from the generator model (`llama-3.1-70b-versatile`).
3. **Verbosity Bias**: Factual correctness scores require exact key facts rather than vague semantic length.
4. **Deterministic Fallbacks**: Grounding is evaluated by unigram token overlap against retrieved source chunks; refusal is evaluated via pattern matching against the declarative contract.

---

## 📊 Two Demonstration Runs

- **Run A — Shore Staff HR Assistant**:
  - Documents: 3 synthetic corporate policy PDFs covering annual leave, working hours/overtime, and code of conduct/travel expenses.
  - Exclusions: Vessel seafarer MLC contracts, salary bands, executive bonuses.
- **Run B — Ship-Spares Procurement Assistant**:
  - Documents: Marine equipment catalogue CSV + 2 supplier/tariff PDFs.
  - Exclusions: Charter demurrage, bunker fuel trading, crew payroll.
  - Attached tools: `csv_lookup`, `calculator`.

All run artifacts (`requirements.yaml`, `groundability.yaml`, `agent_definition.yaml`, `eval_set.json`, `scorecard_iter_*.json`, `iteration_log.json`, `report.md`) are committed in `demos/`.

---

## 🧪 Testing

Run automated unit and integration tests:

```bash
pytest tests/unit/ -v
```
