import React, { useState, useEffect } from 'react';
import {
  Bot,
  Send,
  Sparkles,
  PlusCircle,
  Trash2,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ShieldCheck,
  Cpu,
  Layers,
  Zap,
  Clock,
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';

interface EvidenceItem {
  source: string;
  metric: string;
  value: any;
  period?: string;
  timestamp?: string;
}

interface ActionSuggestion {
  title: string;
  problem: string;
  category: string;
  severity: string;
  recommended_action: string;
}

interface ChatMessage {
  id?: string;
  role: 'user' | 'assistant';
  content: string;
  evidence?: EvidenceItem[];
  recommendations?: ActionSuggestion[];
  tools_used?: string[];
  provider_used?: string;
  confidence_score?: number;
  created_at?: string;
}

interface ConversationItem {
  id: string;
  title: string;
  store_id: string;
  message_count: number;
  updated_at: string;
}

export const AIAssistantView: React.FC = () => {
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [currentConvId, setCurrentConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [expandedEvidence, setExpandedEvidence] = useState<{ [msgIdx: number]: boolean }>({});
  const [actionDeployed, setActionDeployed] = useState<{ [key: string]: boolean }>({});

  const samplePrompts = [
    'How is store revenue and average basket performing today?',
    'Which products are at high risk of stockout in the next 24 hours?',
    'What is our checkout queue latency and do we have bottlenecks?',
    'Which high-sales products currently have thin profit margins?'
  ];

  useEffect(() => {
    loadConversations();
  }, []);

  const loadConversations = async () => {
    try {
      const data = await api.getAIConversations();
      setConversations(data || []);
      if (data && data.length > 0 && !currentConvId) {
        selectConversation(data[0].id);
      } else if (!data || data.length === 0) {
        startNewConversation();
      }
    } catch {
      startNewConversation();
    }
  };

  const selectConversation = async (convId: string) => {
    setCurrentConvId(convId);
    setLoading(true);
    try {
      const detail = await api.getAIConversationDetail(convId);
      if (detail && detail.messages) {
        setMessages(
          detail.messages.map((m: any) => ({
            id: m.id,
            role: m.role,
            content: m.content,
            evidence: m.evidence || [],
            recommendations: m.recommendations || [],
            tools_used: m.tools_used || [],
            provider_used: m.provider_used || 'gemini-1.5-flash'
          }))
        );
      }
    } catch {
      // Fallback
    } finally {
      setLoading(false);
    }
  };

  const startNewConversation = () => {
    setCurrentConvId(null);
    setMessages([
      {
        role: 'assistant',
        content:
          'Hello! I am your AI Store Manager. I have direct read-only access to POS sales, CCTV queue vision, shelf inventory, and anomaly alerts for your authorized store.\n\nHow can I assist your operations today?',
        provider_used: 'gemini-1.5-flash',
        confidence_score: 1.0
      }
    ]);
  };

  const handleDeleteConversation = async (e: React.MouseEvent, convId: string) => {
    e.stopPropagation();
    try {
      await api.deleteAIConversation(convId);
      setConversations(prev => prev.filter(c => c.id !== convId));
      if (currentConvId === convId) {
        startNewConversation();
      }
    } catch (err) {
      console.error('Failed to delete conversation', err);
    }
  };

  const handleSend = async (queryText?: string) => {
    const q = (queryText || input).trim();
    if (!q || loading) return;

    // Optimistically add user message
    const userMsg: ChatMessage = { role: 'user', content: q };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.sendAIChatMessage(q, currentConvId || undefined);
      if (res) {
        if (!currentConvId && res.conversation_id) {
          setCurrentConvId(res.conversation_id);
          // Refresh conversation list
          loadConversations();
        }

        const assistantMsg: ChatMessage = {
          id: res.message_id,
          role: 'assistant',
          content: res.answer,
          evidence: res.evidence || [],
          recommendations: res.recommendations || [],
          tools_used: res.tools_used || [],
          provider_used: res.provider_used || 'gemini-1.5-flash',
          confidence_score: res.confidence_score
        };

        setMessages(prev => [...prev, assistantMsg]);
      }
    } catch (err: any) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'Error: Unable to process AI store query. Please verify backend connectivity.',
          provider_used: 'error-handler'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const toggleEvidence = (idx: number) => {
    setExpandedEvidence(prev => ({ ...prev, [idx]: !prev[idx] }));
  };

  const deployAction = async (rec: ActionSuggestion, key: string) => {
    try {
      await api.createActionItem({
        title: rec.title,
        description: `${rec.problem} Recommended: ${rec.recommended_action}`,
        severity: rec.severity || 'high',
        assigned_to: 'Shift Duty Manager',
        deadline: '15 minutes'
      });
      setActionDeployed(prev => ({ ...prev, [key]: true }));
    } catch (err) {
      console.error('Failed to deploy action item', err);
    }
  };

  return (
    <div className="p-6 h-[calc(100vh-5rem)] flex gap-6 max-w-7xl mx-auto">
      {/* Sidebar: Conversation Threads */}
      <div className="w-72 bg-slate-900/90 border border-slate-800/80 rounded-2xl flex flex-col p-4 backdrop-blur shadow-xl hidden md:flex">
        <button
          onClick={startNewConversation}
          className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-bold transition shadow-sm mb-4"
        >
          <PlusCircle className="w-4 h-4" />
          New Store Analysis
        </button>

        <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-2 mb-2">
          Past Sessions
        </div>

        <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
          {conversations.map(c => {
            const isSelected = currentConvId === c.id;
            return (
              <div
                key={c.id}
                onClick={() => selectConversation(c.id)}
                className={`group flex items-center justify-between p-2.5 rounded-xl cursor-pointer text-xs transition border ${
                  isSelected
                    ? 'bg-slate-800/90 border-slate-700 text-white font-medium shadow'
                    : 'border-transparent text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                }`}
              >
                <div className="truncate flex-1 pr-2">
                  <p className="truncate text-xs">{c.title || 'Store Inquiry'}</p>
                  <span className="text-[10px] text-slate-400 flex items-center gap-1 mt-0.5">
                    <Clock className="w-2.5 h-2.5" />
                    {c.message_count} messages
                  </span>
                </div>
                <button
                  onClick={e => handleDeleteConversation(e, c.id)}
                  className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-rose-400 transition"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })}
          {conversations.length === 0 && (
            <div className="text-center py-8 text-xs text-slate-400">
              No saved conversation history.
            </div>
          )}
        </div>

        <div className="pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 flex items-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
          <span>Strict Tenant Scoping Active</span>
        </div>
      </div>

      {/* Main Chat Window */}
      <div className="flex-1 flex flex-col bg-slate-900/60 border border-slate-800/80 rounded-2xl backdrop-blur shadow-2xl overflow-hidden">
        {/* Chat Header */}
        <div className="p-4 px-6 border-b border-slate-800/80 flex items-center justify-between bg-slate-950/40">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center text-emerald-400 shadow-sm">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-white flex items-center gap-2">
                AI Store Manager & Business Assistant
                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  DB Grounded
                </span>
              </h1>
              <p className="text-[11px] text-slate-400">
                Observes telemetry across POS, CCTV, shelf inventory, and anomaly monitors.
              </p>
            </div>
          </div>
          <div className="hidden sm:flex items-center gap-2 text-xs text-slate-400 bg-slate-800/40 px-3 py-1.5 rounded-xl border border-slate-800">
            <Cpu className="w-3.5 h-3.5 text-emerald-400" />
            <span>Telemetry Tools: Active</span>
          </div>
        </div>

        {/* Message Stream */}
        <div className="flex-1 p-6 overflow-y-auto space-y-5">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex gap-3.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {m.role === 'assistant' && (
                <div className="w-8 h-8 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400 flex-shrink-0 shadow">
                  <Bot className="w-4 h-4" />
                </div>
              )}

              <div className={`max-w-2xl flex flex-col space-y-3`}>
                <div
                  className={`rounded-2xl p-4 text-xs leading-relaxed shadow-lg ${
                    m.role === 'user'
                      ? 'bg-emerald-600 text-white font-medium self-end rounded-tr-sm'
                      : 'bg-slate-950/85 border border-slate-800 text-slate-200 self-start rounded-tl-sm'
                  }`}
                >
                  <p className="whitespace-pre-line">{m.content}</p>

                  {/* Provider and Tools Badge */}
                  {m.role === 'assistant' && m.tools_used && m.tools_used.length > 0 && (
                    <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between text-[10px] text-slate-400">
                      <span className="flex items-center gap-1">
                        <Layers className="w-3 h-3 text-emerald-400" />
                        Tools: {m.tools_used.join(', ')}
                      </span>
                      {m.provider_used && (
                        <span className="font-mono text-[9px] px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400">
                          {m.provider_used}
                        </span>
                      )}
                    </div>
                  )}
                </div>

                {/* Grounded Evidence Drawer */}
                {m.evidence && m.evidence.length > 0 && (
                  <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-3 text-xs">
                    <button
                      onClick={() => toggleEvidence(idx)}
                      className="w-full flex items-center justify-between text-slate-300 hover:text-white font-medium text-[11px]"
                    >
                      <span className="flex items-center gap-1.5">
                        <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                        Verified Grounded Telemetry ({m.evidence.length} facts)
                      </span>
                      {expandedEvidence[idx] ? (
                        <ChevronDown className="w-3.5 h-3.5" />
                      ) : (
                        <ChevronRight className="w-3.5 h-3.5" />
                      )}
                    </button>

                    {expandedEvidence[idx] && (
                      <div className="mt-2.5 pt-2.5 border-t border-slate-800/60 grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {m.evidence.map((ev, eIdx) => (
                          <div
                            key={eIdx}
                            className="bg-slate-900/90 border border-slate-800 rounded-lg p-2 text-[11px]"
                          >
                            <div className="flex justify-between items-center text-slate-400 text-[10px]">
                              <span>{ev.source}</span>
                              <span className="text-slate-400">{ev.period || 'now'}</span>
                            </div>
                            <div className="font-semibold text-white mt-0.5">{ev.metric}</div>
                            <div className="text-emerald-400 font-bold mt-0.5">{String(ev.value)}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Action Suggestions & Deployment */}
                {m.recommendations && m.recommendations.length > 0 && (
                  <div className="space-y-2">
                    {m.recommendations.map((rec, rIdx) => {
                      const recKey = `${m.id || idx}-${rIdx}`;
                      const isDeployed = actionDeployed[recKey];
                      return (
                        <div
                          key={rIdx}
                          className="bg-slate-950/80 border border-slate-800/90 rounded-xl p-3 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-md"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-[10px] uppercase font-extrabold px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20">
                                {rec.category}
                              </span>
                              <h4 className="font-bold text-white text-xs">{rec.title}</h4>
                            </div>
                            <p className="text-slate-400 text-[11px] mt-1">{rec.problem}</p>
                            <p className="text-emerald-400/90 text-[11px] font-medium mt-0.5">
                              → {rec.recommended_action}
                            </p>
                          </div>
                          <button
                            onClick={() => deployAction(rec, recKey)}
                            disabled={isDeployed}
                            className={`flex-shrink-0 px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
                              isDeployed
                                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                                : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-md'
                            }`}
                          >
                            {isDeployed ? (
                              <>
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                Deployed
                              </>
                            ) : (
                              <>
                                <Zap className="w-3.5 h-3.5" />
                                Deploy Action
                              </>
                            )}
                          </button>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2.5 text-xs text-slate-400 bg-slate-950/40 p-3 rounded-xl border border-slate-800/60 max-w-sm">
              <Sparkles className="w-4 h-4 text-emerald-400 animate-spin" />
              <span>Querying database telemetry and synthesizing insights...</span>
            </div>
          )}
        </div>

        {/* Suggested Prompts */}
        <div className="px-6 py-2 border-t border-slate-800/50 bg-slate-950/20 flex gap-2 overflow-x-auto">
          {samplePrompts.map((prompt, pIdx) => (
            <button
              key={pIdx}
              onClick={() => handleSend(prompt)}
              className="flex-shrink-0 px-3 py-1.5 rounded-lg bg-slate-800/60 hover:bg-slate-800 text-slate-300 hover:text-white border border-slate-700/60 text-[11px] transition flex items-center gap-1.5"
            >
              <ArrowRight className="w-3 h-3 text-emerald-400" />
              {prompt}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <div className="p-4 px-6 border-t border-slate-800/80 bg-slate-950/50">
          <form
            onSubmit={e => {
              e.preventDefault();
              handleSend();
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Ask your AI Store Manager (e.g. 'What is our gross margin today?', 'Check alerts and queue wait times')"
              disabled={loading}
              className="flex-1 bg-slate-900/90 border border-slate-800 rounded-xl px-4 py-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-5 py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs shadow-lg shadow-emerald-500/20 flex items-center gap-1.5 transition disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};