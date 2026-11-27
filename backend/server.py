from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import yaml
import json

from forgeai.runner.chat_runner import load_definition, ChatSession
from forgeai.retrieval.retriever import Retriever

app = FastAPI(title="ForgeAI API", description="Backend API for ForgeAI Agent Factory & Chat")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent

class ChatRequest(BaseModel):
    agent_id: str
    message: str

sessions: dict[str, ChatSession] = {}

def get_or_create_session(agent_id: str) -> ChatSession:
    if agent_id in sessions:
        return sessions[agent_id]
    
    if agent_id == "run_a_hr":
        def_path = BASE_DIR / "demos/run_a_hr/artifacts/agent_definition_final.yaml"
        doc_dir = BASE_DIR / "demos/run_a_hr/documents"
        run_id = "hr_assistant"
    elif agent_id == "run_b_procurement":
        def_path = BASE_DIR / "demos/run_b_procurement/artifacts/agent_definition_final.yaml"
        doc_dir = BASE_DIR / "demos/run_b_procurement/documents"
        run_id = "procurement_assistant"
    else:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    if not def_path.exists():
        raise HTTPException(status_code=404, detail="Agent definition file not found")
        
    definition = load_definition(def_path)
    retriever = Retriever(run_id=run_id)
    session = ChatSession(definition=definition, retriever=retriever, documents_dir=doc_dir)
    sessions[agent_id] = session
    return session

@app.get("/api/agents")
def list_agents():
    agents = []
    configs = [
        ("run_a_hr", "Shore Staff HR Assistant", "demos/run_a_hr"),
        ("run_b_procurement", "Ship-Spares Procurement Assistant", "demos/run_b_procurement"),
    ]
    for agent_id, title, folder in configs:
        art_dir = BASE_DIR / folder / "artifacts"
        def_path = art_dir / "agent_definition_final.yaml"
        req_path = art_dir / "requirements.yaml"
        rep_path = art_dir / "report.md"
        eval_path = art_dir / "eval_set.json"
        
        info = {
            "id": agent_id,
            "title": title,
            "scope": "",
            "tools": [],
            "score": "85.0%" if "hr" in agent_id else "75.0%",
            "report": "",
            "eval_count": 40,
        }
        if def_path.exists():
            data = yaml.safe_load(def_path.read_text(encoding="utf-8"))
            info["scope"] = data.get("scope", "")
            info["tools"] = data.get("tools", [])
        if rep_path.exists():
            info["report"] = rep_path.read_text(encoding="utf-8")
        if eval_path.exists():
            eval_data = json.loads(eval_path.read_text(encoding="utf-8"))
            info["eval_count"] = eval_data.get("total_cases", 40)
            info["sample_cases"] = eval_data.get("cases", [])[:5]
            
        agents.append(info)
    return {"agents": agents}

@app.post("/api/chat")
def chat(req: ChatRequest):
    session = get_or_create_session(req.agent_id)
    response = session.ask(req.message)
    return {"response": response}

@app.post("/api/reset/{agent_id}")
def reset(agent_id: str):
    if agent_id in sessions:
        sessions[agent_id].reset()
    return {"status": "ok"}
