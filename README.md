# ForgeAI — Monorepo Architecture
**"The Agent That Builds Agents" · OceanAI Recruitment Assessment**

ForgeAI is organized as an enterprise-grade monorepo containing a high-performance **Python AI Agent Factory Backend** and a modern **React + TypeScript Web UI**.

---

## 📁 Repository Structure

```
maria-apps/
├── backend/                       # Python Agent Factory & FastAPI Server
│   ├── forgeai/                   # Core meta-agent package
│   │   ├── pipeline/              # 7 autonomous pipeline stages
│   │   ├── retrieval/             # Chunker, embedder, vector retriever
│   │   ├── tools/                 # Tool registry & built-ins (calculator, csv, date, weather)
│   │   ├── runner/                # Chat runner engine
│   │   └── utils/                 # LLM client & meta-prompts
│   ├── demos/                     # Full demonstration runs (Run A & Run B)
│   ├── tests/                     # Automated unit test suite (10/10 passing)
│   ├── server.py                  # FastAPI server connecting agents to web UI
│   └── pyproject.toml             # Python package definition
│
├── frontend/                      # React 19 + TypeScript + Vite UI
│   ├── src/
│   │   ├── App.tsx                # Interactive chat, scorecards, pipeline viewer
│   │   ├── main.tsx
│   │   └── index.css
│   ├── package.json
│   └── vite.config.ts
│
├── package.json                   # Root monorepo scripts
└── README.md
```

---

## ⚡ Quick Start (Monorepo)

### 1. Launch the Backend API
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --reload --port 8000
```

### 2. Launch the Frontend UI
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser to interact with the web interface.

---

## 🌟 Web UI Features
- **Live Chat Runner**: Directly message the autonomously generated agents with multi-turn memory and source citations.
- **Agent Switcher**: Toggle seamlessly between **Run A (Shore Staff HR Assistant)** and **Run B (Ship Spares Procurement Assistant)**.
- **Pipeline Stage Visualizer**: Inspect the 7 autonomous factory stages from intake interview to self-optimizing feedback loop.
- **Evaluation Suite Inspector**: Browse the 40 auto-generated test cases per agent (answerable, refusal, edge scenarios).
- **Honest Quality Reports**: View transparent scorecards disclosing remaining failure reasons.

---

## 🧪 Testing Backend
Run the automated unit tests:
```bash
cd backend
.venv/bin/pytest tests/unit/ -v
```
