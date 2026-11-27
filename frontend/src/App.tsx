import React, { useState, useEffect, useRef } from 'react';
import { 
  ArrowUpRight, 
  RotateCcw, 
  Terminal, 
  Check, 
  SlidersHorizontal, 
  Shield, 
  FileText, 
  MessageSquare,
  CornerDownLeft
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
              content: `Autonomous agent **${data.agents[0].title}** initialized.\n\nVerified scope: ${data.agents[0].scope}\n\nYou may present inquiries regarding documented policies, entitlements, operational regulations, or spare equipment technical records.`,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            }
          ]);
        }
      })
      .catch(err => console.error("Failed to fetch agents:", err));
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'auto' });
  }, [messages]);

  const handleSelectAgent = (agent: Agent) => {
    setSelectedAgent(agent);
    setMessages([
      {
        role: 'assistant',
        content: `Target agent switched to **${agent.title}**.\n\nScope: ${agent.scope}\n\nAwaiting prompt.`,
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
          content: data.response || "No response generated.", 
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) 
        }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev, 
        { 
          role: 'assistant', 
          content: "System connection failure. Verify backend daemon status.", 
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
        content: "Dialogue session reset. Context buffer cleared.",
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ]);
  };

  return (
    <div style={{ display: 'flex', height: '100vh', width: '100vw', overflow: 'hidden', backgroundColor: '#000000', color: '#e5e5e5' }}>
      
      {/* Sidebar: Monolithic Minimal Pitch Black */}
      <div style={{
        width: '340px',
        backgroundColor: '#000000',
        borderRight: '1px solid #1a1a1a',
        display: 'flex',
        flexDirection: 'column',
        padding: '32px 24px'
      }}>
        {/* Monogram & Title */}
        <div style={{ marginBottom: '40px' }}>
          <div style={{ 
            fontFamily: "'Cinzel', serif", 
            fontSize: '1.15rem', 
            fontWeight: 700, 
            letterSpacing: '0.14em', 
            color: '#d4af37',
            marginBottom: '4px'
          }}>
            FORGE·AI
          </div>
          <div style={{ 
            fontFamily: "'Newsreader', serif", 
            fontStyle: 'italic', 
            fontSize: '0.9rem', 
            color: '#737373' 
          }}>
            Autonomous Agent Architect
          </div>
        </div>

        {/* Section Heading */}
        <div style={{ 
          fontSize: '0.68rem', 
          fontFamily: "'Space Grotesk', sans-serif",
          textTransform: 'uppercase', 
          letterSpacing: '0.12em', 
          color: '#525252', 
          fontWeight: 600, 
          marginBottom: '16px' 
        }}>
          Manufactured Agents
        </div>

        {/* Agent Cards */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: 1, overflowY: 'auto' }}>
          {agents.map(ag => {
            const isSelected = selectedAgent?.id === ag.id;
            return (
              <button
                key={ag.id}
                onClick={() => handleSelectAgent(ag)}
                style={{
                  padding: '18px 16px',
                  borderRadius: '2px',
                  textAlign: 'left',
                  backgroundColor: isSelected ? '#0a0a0a' : 'transparent',
                  border: isSelected ? '1px solid #333333' : '1px solid transparent',
                  borderLeft: isSelected ? '2px solid #d4af37' : '1px solid transparent',
                  cursor: 'pointer',
                  color: isSelected ? '#ffffff' : '#737373',
                  transition: 'background-color 0.15s ease'
                }}
              >
                <div style={{ 
                  fontFamily: "'Space Grotesk', sans-serif",
                  fontWeight: 600, 
                  fontSize: '0.88rem', 
                  marginBottom: '8px',
                  color: isSelected ? '#ffffff' : '#a3a3a3'
                }}>
                  {ag.title}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: '0.72rem',
                    color: isSelected ? '#d4af37' : '#525252'
                  }}>
                    EVAL SCORE {ag.score}
                  </span>
                  <span style={{ 
                    fontFamily: "'JetBrains Mono', monospace", 
                    fontSize: '0.7rem', 
                    color: '#404040' 
                  }}>
                    40 CASES
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {/* Bottom Specs Note */}
        <div style={{
          borderTop: '1px solid #171717',
          paddingTop: '20px',
          marginTop: 'auto'
        }}>
          <div style={{ 
            fontFamily: "'JetBrains Mono', monospace", 
            fontSize: '0.7rem', 
            color: '#737373', 
            marginBottom: '4px',
            letterSpacing: '0.04em'
          }}>
            VERIFIED ENGINE
          </div>
          <div style={{ 
            fontFamily: "'Newsreader', serif",
            fontStyle: 'italic', 
            fontSize: '0.85rem', 
            color: '#525252', 
            lineHeight: 1.4 
          }}>
            Zero manual crafting. Deterministic grounding & multi-iteration prompt refinement.
          </div>
        </div>
      </div>

      {/* Main Stage */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', backgroundColor: '#000000', height: '100%' }}>
        
        {/* Header Bar */}
        <div style={{
          height: '72px',
          borderBottom: '1px solid #1a1a1a',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 36px',
          backgroundColor: '#000000'
        }}>
          <div>
            <div style={{ 
              fontFamily: "'Newsreader', serif", 
              fontSize: '1.25rem', 
              fontWeight: 500, 
              color: '#ffffff',
              letterSpacing: '-0.01em'
            }}>
              {selectedAgent?.title || "Agent Runner"}
            </div>
            <div style={{ 
              fontFamily: "'Space Grotesk', sans-serif",
              fontSize: '0.75rem', 
              color: '#737373',
              maxWidth: '550px',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis'
            }}>
              {selectedAgent?.scope}
            </div>
          </div>

          {/* Minimalist Tab Switcher */}
          <div style={{ display: 'flex', gap: '2px', border: '1px solid #1f1f1f', borderRadius: '2px', backgroundColor: '#050505' }}>
            {[
              { id: 'chat', label: 'Console', icon: MessageSquare },
              { id: 'pipeline', label: '7 Stages', icon: SlidersHorizontal },
              { id: 'evals', label: 'Evaluation Suite', icon: Shield },
              { id: 'report', label: 'Audit Report', icon: FileText },
            ].map(tab => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '8px 16px',
                    borderRadius: '0px',
                    border: 'none',
                    cursor: 'pointer',
                    fontFamily: "'Space Grotesk', sans-serif",
                    fontWeight: 500,
                    fontSize: '0.78rem',
                    letterSpacing: '0.02em',
                    backgroundColor: isActive ? '#141414' : 'transparent',
                    color: isActive ? '#d4af37' : '#737373',
                    borderBottom: isActive ? '1px solid #d4af37' : '1px solid transparent',
                    transition: 'color 0.15s ease'
                  }}
                >
                  <Icon size={13} /> {tab.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Tab 1: Terminal Style Dialogue Runner */}
        {activeTab === 'chat' && (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: 'calc(100% - 72px)' }}>
            
            {/* Scrollable Conversation */}
            <div style={{ 
              flex: 1, 
              overflowY: 'auto', 
              padding: '36px 44px', 
              display: 'flex', 
              flexDirection: 'column', 
              gap: '24px' 
            }}>
              {messages.map((m, idx) => (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: m.role === 'user' ? 'flex-end' : 'flex-start',
                    maxWidth: m.role === 'user' ? '70%' : '80%',
                    alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start'
                  }}
                >
                  {/* Meta Label */}
                  <div style={{
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: '0.65rem',
                    color: '#525252',
                    marginBottom: '6px',
                    textTransform: 'uppercase',
                    letterSpacing: '0.08em'
                  }}>
                    {m.role === 'user' ? 'REQUESTER' : selectedAgent?.title.toUpperCase()} · {m.timestamp}
                  </div>

                  {/* Body Content */}
                  <div style={{
                    padding: '16px 20px',
                    borderRadius: '2px',
                    backgroundColor: m.role === 'user' ? '#111111' : '#080808',
                    border: m.role === 'user' ? '1px solid #262626' : '1px solid #1a1a1a',
                    borderLeft: m.role === 'assistant' ? '2px solid #d4af37' : '1px solid #262626',
                    color: m.role === 'user' ? '#f5f5f5' : '#d4d4d4',
                    fontSize: '0.92rem',
                    lineHeight: 1.65,
                    whiteSpace: 'pre-wrap',
                    fontFamily: m.content.includes("Source:") ? "'Space Grotesk', sans-serif" : "'Space Grotesk', sans-serif"
                  }}>
                    {m.content}
                  </div>
                </div>
              ))}

              {isLoading && (
                <div style={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '10px', 
                  fontFamily: "'JetBrains Mono', monospace", 
                  color: '#d4af37', 
                  fontSize: '0.78rem',
                  padding: '8px 0'
                }}>
                  <span>▶</span> Index search & factual synthesis in progress...
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Input Dock */}
            <div style={{ 
              padding: '24px 44px', 
              borderTop: '1px solid #171717', 
              backgroundColor: '#000000' 
            }}>
              <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                <div style={{
                  flex: 1,
                  display: 'flex',
                  alignItems: 'center',
                  backgroundColor: '#080808',
                  border: '1px solid #222222',
                  borderRadius: '2px',
                  padding: '0 16px'
                }}>
                  <span style={{ 
                    fontFamily: "'JetBrains Mono', monospace", 
                    color: '#d4af37', 
                    fontSize: '0.9rem', 
                    marginRight: '12px' 
                  }}>
                    ❯
                  </span>
                  <input
                    type="text"
                    value={inputMessage}
                    onChange={e => setInputMessage(e.target.value)}
                    placeholder={`Query ${selectedAgent?.title || 'agent'} on policies or inventory records...`}
                    disabled={isLoading}
                    style={{
                      flex: 1,
                      backgroundColor: 'transparent',
                      border: 'none',
                      padding: '16px 0',
                      color: '#ffffff',
                      fontSize: '0.92rem',
                      fontFamily: "'Space Grotesk', sans-serif",
                      outline: 'none'
                    }}
                  />
                </div>

                <button
                  type="submit"
                  disabled={isLoading || !inputMessage.trim()}
                  style={{
                    backgroundColor: '#171717',
                    border: '1px solid #333333',
                    borderRadius: '2px',
                    padding: '16px 24px',
                    color: '#d4af37',
                    cursor: isLoading || !inputMessage.trim() ? 'not-allowed' : 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontFamily: "'Space Grotesk', sans-serif",
                    fontWeight: 600,
                    fontSize: '0.82rem',
                    letterSpacing: '0.04em',
                    opacity: isLoading || !inputMessage.trim() ? 0.4 : 1
                  }}
                >
                  TRANSMIT <CornerDownLeft size={13} />
                </button>

                <button
                  type="button"
                  onClick={handleResetChat}
                  title="Reset context"
                  style={{
                    backgroundColor: '#080808',
                    border: '1px solid #222222',
                    borderRadius: '2px',
                    padding: '16px',
                    color: '#737373',
                    cursor: 'pointer'
                  }}
                >
                  <RotateCcw size={15} />
                </button>
              </form>
            </div>
          </div>
        )}

        {/* Tab 2: 7 Stages Editorial Overview */}
        {activeTab === 'pipeline' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '44px' }}>
            <div style={{ 
              fontFamily: "'Cinzel', serif", 
              fontSize: '0.85rem', 
              color: '#d4af37', 
              letterSpacing: '0.12em',
              marginBottom: '6px'
            }}>
              FACTORY BLUEPRINT
            </div>
            <h2 style={{ 
              fontFamily: "'Newsreader', serif", 
              fontSize: '2rem', 
              fontWeight: 400, 
              color: '#ffffff',
              margin: '0 0 12px 0' 
            }}>
              Autonomous Manufacture Pipeline
            </h2>
            <p style={{ 
              fontFamily: "'Newsreader', serif",
              fontStyle: 'italic',
              color: '#737373', 
              fontSize: '1rem', 
              marginBottom: '36px' 
            }}>
              The seven systematic stages orchestrating unstructured briefs into verified declarative agents:
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '1px', backgroundColor: '#1a1a1a' }}>
              {[
                { stage: "01", name: "Intake Interviewer", role: "Autonomous Requirements Elicitation", desc: "Analyzed brief & documents. Produced structured scope, audience definitions, tone, and must-answer/must-refuse topic constraints." },
                { stage: "02", name: "Groundability Guard", role: "Proactive Hallucination Prevention", desc: "Audited source documents using cosine vector retrieval. Confirmed factual foundation prior to code synthesis." },
                { stage: "03", name: "Agent Generator", role: "Declarative Spec Synthesis", desc: "Formulated system prompt, retrieval hyperparameters, output contracts, and disciplined tool attachment." },
                { stage: "04", name: "Eval Generator", role: "Autonomous Test Suite Engineering", desc: "Auto-generated 40 test cases across answerable questions, negative refusal boundaries, and multi-document edge cases." },
                { stage: "05", name: "Automated Judge", role: "Mitigated Objective Evaluation", desc: "Evaluated responses with deterministic token-overlap grounding and unbiased judge personas resisting verbosity bias." },
                { stage: "06", name: "Critic–Optimizer Loop", role: "Targeted Prompt Refinement", desc: "Classified failure diagnostics and patched prompt sections iteratively rather than executing blind full regeneration." },
                { stage: "07", name: "Honest Reporting", role: "Transparent Audit & Disclosures", desc: "Documented scorecard metrics, per-iteration improvement deltas, and itemized accounts of remaining failure edge cases." },
              ].map((s, idx) => (
                <div key={idx} style={{
                  backgroundColor: '#050505',
                  padding: '24px 28px',
                  display: 'flex',
                  alignItems: 'baseline',
                  gap: '32px'
                }}>
                  <div style={{ 
                    fontFamily: "'JetBrains Mono', monospace", 
                    fontSize: '1.2rem', 
                    fontWeight: 600, 
                    color: '#d4af37',
                    width: '32px'
                  }}>
                    {s.stage}
                  </div>
                  <div style={{ width: '260px' }}>
                    <div style={{ 
                      fontFamily: "'Space Grotesk', sans-serif", 
                      fontSize: '1rem', 
                      fontWeight: 600, 
                      color: '#ffffff' 
                    }}>
                      {s.name}
                    </div>
                    <div style={{ 
                      fontFamily: "'Newsreader', serif",
                      fontStyle: 'italic', 
                      fontSize: '0.85rem', 
                      color: '#737373' 
                    }}>
                      {s.role}
                    </div>
                  </div>
                  <div style={{ 
                    flex: 1, 
                    fontSize: '0.88rem', 
                    color: '#a3a3a3', 
                    lineHeight: 1.5 
                  }}>
                    {s.desc}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Evaluation Suite Minimal Table */}
        {activeTab === 'evals' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '44px' }}>
            <div style={{ 
              fontFamily: "'Cinzel', serif", 
              fontSize: '0.85rem', 
              color: '#d4af37', 
              letterSpacing: '0.12em',
              marginBottom: '6px'
            }}>
              VERIFICATION SET
            </div>
            <h2 style={{ 
              fontFamily: "'Newsreader', serif", 
              fontSize: '2rem', 
              fontWeight: 400, 
              color: '#ffffff',
              margin: '0 0 12px 0' 
            }}>
              Automated Evaluation Cases ({selectedAgent?.eval_count || 40} Cases)
            </h2>
            <p style={{ 
              fontFamily: "'Newsreader', serif", 
              fontStyle: 'italic',
              color: '#737373', 
              fontSize: '1rem', 
              marginBottom: '32px' 
            }}>
              Independently synthesized from source literature to verify grounding and negative boundary enforcement:
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', border: '1px solid #1a1a1a', backgroundColor: '#050505' }}>
              {selectedAgent?.sample_cases?.map((c, i) => (
                <div key={i} style={{
                  padding: '18px 24px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  borderBottom: i < (selectedAgent.sample_cases?.length || 0) - 1 ? '1px solid #141414' : 'none'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
                    <span style={{ 
                      fontFamily: "'JetBrains Mono', monospace", 
                      fontSize: '0.72rem', 
                      color: '#525252' 
                    }}>
                      {c.id}
                    </span>
                    <span style={{
                      fontFamily: "'JetBrains Mono', monospace",
                      fontSize: '0.68rem',
                      letterSpacing: '0.06em',
                      padding: '3px 8px',
                      borderRadius: '1px',
                      backgroundColor: c.type === 'refusal' ? '#1c1010' : '#0c1713',
                      color: c.type === 'refusal' ? '#ef4444' : '#22c55e',
                      border: c.type === 'refusal' ? '1px solid #331515' : '1px solid #122c1e'
                    }}>
                      {c.type.toUpperCase()}
                    </span>
                    <span style={{ fontSize: '0.9rem', color: '#e5e5e5' }}>
                      {c.question}
                    </span>
                  </div>
                  <Check size={16} color="#d4af37" />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: Editorial Quality Report */}
        {activeTab === 'report' && (
          <div style={{ flex: 1, overflowY: 'auto', padding: '44px' }}>
            <div style={{ 
              fontFamily: "'Cinzel', serif", 
              fontSize: '0.85rem', 
              color: '#d4af37', 
              letterSpacing: '0.12em',
              marginBottom: '6px'
            }}>
              AUDIT CERTIFICATION
            </div>
            <h2 style={{ 
              fontFamily: "'Newsreader', serif", 
              fontSize: '2rem', 
              fontWeight: 400, 
              color: '#ffffff',
              margin: '0 0 12px 0' 
            }}>
              Transparent Audit & Quality Report
            </h2>
            <div style={{
              backgroundColor: '#050505',
              border: '1px solid #1a1a1a',
              padding: '32px',
              color: '#b5b5b5',
              lineHeight: 1.7,
              whiteSpace: 'pre-wrap',
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: '0.82rem'
            }}>
              {selectedAgent?.report || "No evaluation report found on filesystem."}
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
