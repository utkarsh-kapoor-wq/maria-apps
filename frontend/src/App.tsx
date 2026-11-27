import React, { useState, useEffect, useRef } from 'react';
import { 
  Bot, 
  Send, 
  Sparkles, 
  CheckCircle2, 
  RotateCcw, 
  FileText, 
  Sliders, 
  ShieldCheck, 
  BarChart3, 
  Wrench, 
  ExternalLink,
  ChevronRight,
  Layers
} from 'lucide-react';

interface Agent {
  id: string;
  title: string;
  scope: string;
  tools: string[];
  score: string;
  report: string;
  eval_count: number;
  sample_cases?: Array<{ id: string; question: string; type: string }>;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export default function App() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);
  const [activeTab, setActiveTab] = useState<'chat' | 'pipeline' | 'evals' | 'report'>('chat');
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch('/api/agents')
      .then(res => res.json())
      .then(data => {
        if (data.agents && data.agents.length > 0) {
          setAgents(data.agents);
          setSelectedAgent(data.agents[0]);
          setMessages([
            {
              role: 'assistant',
              content: `Hello! I am the **${data.agents[0].title}** generated autonomously by **ForgeAI**.\n\nAsk me any question within my verified scope, or inspect my evaluation scorecards and pipeline artifacts in the tabs above!`,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            }
          ]);
        }
      })
      .catch(err => console.error("Failed to fetch agents:", err));
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSelectAgent = (agent: Agent) => {
    setSelectedAgent(agent);
    setMessages([
      {
        role: 'assistant',
        content: `Switched to **${agent.title}**.\n\nScope: ${agent.scope}\n\nAsk me anything!`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ]);
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || !selectedAgent || isLoading) return;

    const userText = inputMessage.trim();
    setInputMessage('');
    const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    setMessages(prev => [...prev, { role: 'user', content: userText, timestamp: timeNow }]);
    setIsLoading(true);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: selectedAgent.id, message: userText })
      });
      const data = await res.json();
      setMessages(prev => [
        ...prev, 
        { 
          role: 'assistant', 
          content: data.response || "No response received.", 
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) 
        }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev, 
        { 
          role: 'assistant', 
          content: "⚠️ Error contacting agent backend. Please check if the backend service is running.", 
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) 
        }
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResetChat = async () => {
    if (!selectedAgent) return;
    await fetch(`/api/reset/${selectedAgent.id}`, { method: 'POST' });
    setMessages([
      {
        role: 'assistant',
        content: `Session memory cleared. Ask me any in-scope question!`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ]);
  };

  return (
    <div style={{ display: 'flex', height: '100vh', width: '100vw', overflow: 'hidden' }}>
      {/* Sidebar */}
      <div style={{
        width: '320px',
        backgroundColor: '#0f172a',
        borderRight: '1px solid #1e293b',
        display: 'flex',
        flexDirection: 'column',
        padding: '24px 16px'
      }}>
        {/* Brand */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '28px', padding: '0 8px' }}>
          <div style={{
            background: 'linear-gradient(135deg, #38bdf8 0%, #3b82f6 100%)',
            padding: '10px',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 4px 12px rgba(56, 189, 248, 0.25)'
          }}>
            <Sparkles size={22} color="#ffffff" />
          </div>
          <div>
            <div style={{ fontWeight: 800, fontSize: '1.25rem', letterSpacing: '-0.02em', color: '#f8fafc' }}>ForgeAI</div>
            <div style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 500 }}>The Agent That Builds Agents</div>
          </div>
        </div>

        {/* Agent Selector Title */}
        <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#64748b', fontWeight: 700, marginBottom: '12px', padding: '0 8px' }}>
          Built Autonomous Agents
        </div>

        {/* Agents List */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: 1, overflowY: 'auto' }}>
          {agents.map(ag => {
            const isSelected = selectedAgent?.id === ag.id;
            return (
              <button
                key={ag.id}
                onClick={() => handleSelectAgent(ag)}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '12px',
                  padding: '14px',
                  borderRadius: '12px',
                  textAlign: 'left',
                  backgroundColor: isSelected ? '#1e293b' : 'transparent',
                  border: isSelected ? '1px solid #38bdf8' : '1px solid transparent',
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  color: isSelected ? '#f8fafc' : '#94a3b8',
                }}
              >
                <div style={{
                  padding: '8px',
                  borderRadius: '8px',
                  backgroundColor: isSelected ? 'rgba(56, 189, 248, 0.15)' : '#1e293b',
                  color: isSelected ? '#38bdf8' : '#64748b',
                  marginTop: '2px'
                }}>
                  <Bot size={18} />
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '4px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {ag.title}
                  </div>
                  <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                    <span style={{
                      fontSize: '0.7rem',
                      backgroundColor: isSelected ? 'rgba(34, 197, 94, 0.2)' : '#1e293b',
                      color: '#4ade80',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      fontWeight: 600
                    }}>
                      Score {ag.score}
                    </span>
                    <span style={{ fontSize: '0.7rem', color: '#64748b' }}>40 Evals</span>
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {/* Meta Factory Specs Card */}
        <div style={{
          backgroundColor: '#090d16',
          border: '1px solid #1e293b',
          borderRadius: '12px',
          padding: '14px',
          marginTop: 'auto'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#38bdf8', fontSize: '0.8rem', fontWeight: 600, marginBottom: '6px' }}>
            <Layers size={16} /> Autonomous Pipeline
          </div>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', lineHeight: 1.4 }}>
            Zero-human intervention factory: intake interview, groundability guard, eval generation, and self-improving critic loop.
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', backgroundColor: '#0b0f19', height: '100%' }}>
        {/* Top Navbar */}
        <div style={{
          height: '68px',
          borderBottom: '1px solid #1e293b',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 28px',
          backgroundColor: '#0f172a'
        }}>
          <div>
            <div style={{ fontWeight: 700, fontSize: '1.1rem', color: '#f8fafc' }}>
              {selectedAgent?.title || "Agent Runner"}
            </div>
            <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
              {selectedAgent?.scope}
            </div>
          </div>

          {/* Navigation Tabs */}
          <div style={{ display: 'flex', gap: '6px', backgroundColor: '#090d16', padding: '4px', borderRadius: '10px', border: '1px solid #1e293b' }}>
            <button
              onClick={() => setActiveTab('chat')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '8px',
                border: 'none',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.85rem',
                backgroundColor: activeTab === 'chat' ? '#1e293b' : 'transparent',
                color: activeTab === 'chat' ? '#38bdf8' : '#94a3b8'
              }}
            >
              <Bot size={15} /> Chat Runner
            </button>
            <button
              onClick={() => setActiveTab('pipeline')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '8px',
                border: 'none',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.85rem',
                backgroundColor: activeTab === 'pipeline' ? '#1e293b' : 'transparent',
                color: activeTab === 'pipeline' ? '#38bdf8' : '#94a3b8'
              }}
            >
              <Sliders size={15} /> 7 Pipeline Stages
            </button>
            <button
              onClick={() => setActiveTab('evals')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '8px',
                border: 'none',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.85rem',
                backgroundColor: activeTab === 'evals' ? '#1e293b' : 'transparent',
                color: activeTab === 'evals' ? '#38bdf8' : '#94a3b8'
              }}
            >
              <ShieldCheck size={15} /> Evaluation Suite
            </button>
            <button
              onClick={() => setActiveTab('report')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                borderRadius: '8px',
                border: 'none',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.85rem',
                backgroundColor: activeTab === 'report' ? '#1e293b' : 'transparent',
                color: activeTab === 'report' ? '#38bdf8' : '#94a3b8'
              }}
            >
              <FileText size={15} /> Honest Report
            </button>
          </div>
        </div>

        {/* Tab 1: Interactive Chat */}
        {activeTab === 'chat' && (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: 'calc(100% - 68px)', position: 'relative' }}>
            {/* Messages Scroll Area */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '28px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {messages.map((m, idx) => (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: m.role === 'user' ? 'flex-end' : 'flex-start',
                    maxWidth: '85%',
                    alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start'
                  }}
                >
                  <div style={{
                    padding: '14px 18px',
                    borderRadius: m.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                    backgroundColor: m.role === 'user' ? '#2563eb' : '#1e293b',
                    color: '#f8fafc',
                    fontSize: '0.95rem',
                    lineHeight: 1.6,
                    boxShadow: '0 2px 8px rgba(0,0,0,0.2)',
                    whiteSpace: 'pre-wrap'
                  }}>
                    {m.content}
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '4px', padding: '0 4px' }}>
                    {m.timestamp}
                  </div>
                </div>
              ))}
              {isLoading && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#38bdf8', fontSize: '0.85rem', padding: '12px' }}>
                  <Sparkles size={16} className="animate-spin" /> Thinking & querying vector store...
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Input Bar */}
            <div style={{ padding: '20px 28px', borderTop: '1px solid #1e293b', backgroundColor: '#0f172a' }}>
              <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '12px' }}>
                <input
                  type="text"
                  value={inputMessage}
                  onChange={e => setInputMessage(e.target.value)}
                  placeholder={`Ask ${selectedAgent?.title || 'agent'} anything...`}
                  disabled={isLoading}
                  style={{
                    flex: 1,
                    backgroundColor: '#090d16',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    padding: '14px 18px',
                    color: '#f8fafc',
                    fontSize: '0.95rem',
                    outline: 'none',
                    transition: 'border 0.2s'
                  }}
                />
                <button
                  type="submit"
                  disabled={isLoading || !inputMessage.trim()}
                  style={{
                    backgroundColor: '#2563eb',
                    border: 'none',
                    borderRadius: '10px',
                    padding: '0 20px',
                    color: '#ffffff',
                    cursor: isLoading || !inputMessage.trim() ? 'not-allowed' : 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    fontWeight: 600,
                    opacity: isLoading || !inputMessage.trim() ? 0.6 : 1
                  }}
                >
                  <Send size={16} /> Send
                </button>
                <button
                  type="button"
                  onClick={handleResetChat}
                  title="Clear conversation"
                  style={{
                    backgroundColor: '#1e293b',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    padding: '0 14px',
                    color: '#94a3b8',
                    cursor: 'pointer'
                  }}
                >
                  <RotateCcw size={16} />
                </button>
              </form>
            </div>
          </div>
        )}

        {/* Tab 2: 7 Pipeline Stages */}
        {activeTab === 'pipeline' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '32px' }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '8px', color: '#f8fafc' }}>
              ForgeAI Autonomous Agent Factory Lifecycle
            </h2>
            <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginBottom: '28px' }}>
              The 7 mandatory core stages that transformed the input brief into this verified agent:
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
              {[
                { step: "Stage 1", name: "Intake Interviewer", desc: "Analyzed brief & docs, asked 5 clarifying questions, generated requirements.yaml." },
                { step: "Stage 2", name: "Groundability Guard", desc: "Audited source documents to guarantee factual grounding and block hallucinations." },
                { step: "Stage 3", name: "Agent Generator", desc: "Formulated system prompt, retrieval config, output contract, and selective tools." },
                { step: "Stage 4", name: "Eval Generator", desc: "Auto-generated 40 test cases across answerable, refusal, and edge scenarios." },
                { step: "Stage 5", name: "Automated Judge", desc: "Scored cases using token overlap grounding and LLM judge with bias mitigations." },
                { step: "Stage 6", name: "Critic–Optimizer Loop", desc: "Classified failure categories and applied targeted patches to prompt/retrieval." },
                { step: "Stage 7", name: "Honest Reporting", desc: "Assembled scorecard and generated transparent report with failure disclosures." },
              ].map((s, idx) => (
                <div key={idx} style={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #1e293b',
                  borderRadius: '12px',
                  padding: '20px'
                }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#38bdf8', marginBottom: '6px' }}>{s.step}</div>
                  <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#f8fafc', marginBottom: '8px' }}>{s.name}</div>
                  <div style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5 }}>{s.desc}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Evaluation Suite */}
        {activeTab === 'evals' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '32px' }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '8px', color: '#f8fafc' }}>
              Evaluation Suite ({selectedAgent?.eval_count || 40} Cases)
            </h2>
            <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginBottom: '24px' }}>
              Auto-generated test cases verifying answerability, refusal boundaries, and multi-document reasoning:
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {selectedAgent?.sample_cases?.map((c, i) => (
                <div key={i} style={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #1e293b',
                  borderRadius: '10px',
                  padding: '16px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span style={{
                        fontSize: '0.7rem',
                        fontWeight: 700,
                        padding: '2px 8px',
                        borderRadius: '4px',
                        backgroundColor: c.type === 'refusal' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(56, 189, 248, 0.2)',
                        color: c.type === 'refusal' ? '#f87171' : '#38bdf8'
                      }}>
                        {c.type.toUpperCase()}
                      </span>
                      <span style={{ fontSize: '0.8rem', color: '#64748b' }}>{c.id}</span>
                    </div>
                    <div style={{ fontSize: '0.95rem', color: '#f8fafc', fontWeight: 500 }}>
                      {c.question}
                    </div>
                  </div>
                  <CheckCircle2 size={18} color="#4ade80" />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: Honest Report */}
        {activeTab === 'report' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '32px' }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '8px', color: '#f8fafc' }}>
              Honest Quality & Failure Report
            </h2>
            <div style={{
              backgroundColor: '#0f172a',
              border: '1px solid #1e293b',
              borderRadius: '12px',
              padding: '24px',
              color: '#cbd5e1',
              lineHeight: 1.6,
              whiteSpace: 'pre-wrap',
              fontFamily: 'monospace',
              fontSize: '0.85rem'
            }}>
              {selectedAgent?.report || "No report generated yet."}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
