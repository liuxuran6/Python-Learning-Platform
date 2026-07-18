'use client';

import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Bot, Send, User, ChevronRight } from './Icons';
import { markdownComponents } from '@/lib/markdown-components';

interface TraceEvent {
  agent: string;
  icon: string;
  action: string;
  detail: string;
  ts: number;
}

interface InteractivePayload {
  type: 'choice';
  question_id?: number;
  options: string[];
}

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  traces?: TraceEvent[];
  streaming?: boolean;
  traceCollapsed?: boolean;
  interactive?: InteractivePayload | null;
  selectedIndex?: number;  // 用户点了哪个选项（0-3），有值后按钮置灰
}

interface AIChatBoxProps {
  welcomeMessage?: string;
  placeholder?: string;
  onSendMessage?: (message: string) => void;
}

const API_BASE = 'http://localhost:8000/api';

// 客户端节流：连续到达的事件至少间隔 400ms 才显示，保证视觉可读
const MIN_TRACE_INTERVAL_MS = 400;

export default function AIChatBox({
  welcomeMessage = '你好！我是你的AI辅导员，随时为你解答Python学习中的问题！',
  placeholder = '有问题？问问我吧...',
  onSendMessage,
}: AIChatBoxProps) {
  const [messages, setMessages] = useState<Message[]>([
    { id: 0, role: 'assistant', content: welcomeMessage },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async (overrideText?: string) => {
    const trimmed = (overrideText ?? input).trim();
    if (!trimmed || isLoading) return;

    const userMsg: Message = {
      id: Date.now(),
      role: 'user',
      content: trimmed,
    };
    const assistantId = Date.now() + 1;
    const assistantMsg: Message = {
      id: assistantId,
      role: 'assistant',
      content: '',
      traces: [],
      streaming: true,
      traceCollapsed: false,
    };
    setMessages(prev => [...prev, userMsg, assistantMsg]);
    if (!overrideText) setInput('');
    setIsLoading(true);
    onSendMessage?.(trimmed);

    // 节流：记录上一次显示 trace 的时间戳
    let lastShownAt = 0;

    const appendTrace = async (ev: TraceEvent) => {
      const now = Date.now();
      const wait = Math.max(0, MIN_TRACE_INTERVAL_MS - (now - lastShownAt));
      if (wait > 0) {
        await new Promise((r) => setTimeout(r, wait));
      }
      lastShownAt = Date.now();
      setMessages(prev => prev.map(m => {
        if (m.id !== assistantId) return m;
        return { ...m, traces: [...(m.traces || []), { ...ev, ts: Date.now() }] };
      }));
    };

    try {
      const resp = await fetch(`${API_BASE}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ student_id: 1, message: trimmed }),
      });

      if (!resp.ok || !resp.body) {
        throw new Error(`HTTP ${resp.status}`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let finalResponse = '';
      let finalInteractive: InteractivePayload | null = null;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // 按 SSE 事件分块（两个换行分隔）
        let idx: number;
        while ((idx = buffer.indexOf('\n\n')) !== -1) {
          const chunk = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);

          const lines = chunk.split('\n');
          let event = 'message';
          let data = '';
          for (const line of lines) {
            if (line.startsWith('event:')) event = line.slice(6).trim();
            else if (line.startsWith('data:')) data += line.slice(5).trim();
          }
          if (!data) continue;

          try {
            const parsed = JSON.parse(data);
            if (event === 'trace') {
              await appendTrace(parsed as TraceEvent);
            } else if (event === 'final') {
              finalResponse = parsed.response || '';
              finalInteractive = parsed.interactive || null;
            } else if (event === 'error') {
              finalResponse = '（后端返回错误）';
            }
          } catch {
            // 忽略解析失败
          }
        }
      }

      // 收尾：把 response 写入消息，并自动折叠 trace
      setMessages(prev => prev.map(m => {
        if (m.id !== assistantId) return m;
        return {
          ...m,
          content: finalResponse || '（收到空回复）',
          streaming: false,
          traceCollapsed: true,
          interactive: finalInteractive,
        };
      }));
    } catch (err) {
      console.error('[chat] SSE 失败:', err);
      setMessages(prev => prev.map(m => {
        if (m.id !== assistantId) return m;
        return {
          ...m,
          content: '抱歉，后端服务暂时不可用。请确认后端是否已启动。',
          streaming: false,
          traceCollapsed: true,
        };
      }));
    } finally {
      setIsLoading(false);
    }
  };

  const toggleTrace = (id: number) => {
    setMessages(prev => prev.map(m =>
      m.id === id ? { ...m, traceCollapsed: !m.traceCollapsed } : m
    ));
  };

  const handleOptionClick = (msgId: number, optionIndex: number) => {
    // 找到目标消息，标记 selectedIndex（按钮置灰）
    setMessages(prev => prev.map(m =>
      m.id === msgId ? { ...m, selectedIndex: optionIndex } : m
    ));
    // 发送对应字母（A/B/C/D）走一遍完整的 chat/stream 流程
    const letter = String.fromCharCode(65 + optionIndex);
    handleSend(letter);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-2xl shadow-[var(--shadow-sm)] overflow-hidden">
      <div className="p-4 border-b border-[var(--border-neutral-l1)] flex items-center gap-2">
        <Bot className="w-5 h-5 text-[var(--text-brand)]" />
        <h3 className="font-semibold text-[var(--text-default)]">AI 辅导员</h3>
        <span className="text-xs text-[var(--text-tertiary)] ml-auto">6 智能体协同</span>
      </div>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin"
      >
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {msg.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-[var(--bg-brand-popup)] flex items-center justify-center flex-shrink-0">
                <Bot className="w-4 h-4 text-[var(--text-brand)]" />
              </div>
            )}
            <div className={`max-w-[85%] flex flex-col gap-2 ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              {/* 智能体协同 trace 卡片 */}
              {msg.role === 'assistant' && msg.traces && msg.traces.length > 0 && (
                <div className="w-full rounded-xl border border-[#4B3FE3]/20 bg-gradient-to-br from-[#4B3FE3]/5 to-[#6A6FFF]/5 overflow-hidden">
                  <button
                    onClick={() => toggleTrace(msg.id)}
                    className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-[#4B3FE3] hover:bg-[#4B3FE3]/5 transition-colors"
                  >
                    <ChevronRight
                      className={`w-3.5 h-3.5 transition-transform ${msg.traceCollapsed ? '' : 'rotate-90'}`}
                    />
                    <span>🧩 智能体协同过程 · {msg.traces.length} 步{msg.streaming ? '（进行中…）' : ''}</span>
                  </button>
                  {!msg.traceCollapsed && (
                    <div className="px-3 pb-2 space-y-1.5">
                      {msg.traces.map((t, i) => (
                        <div
                          key={i}
                          className="flex items-start gap-2 text-xs animate-fade-in"
                          style={{ animation: 'slideInLeft 0.3s ease-out' }}
                        >
                          <span className="flex-shrink-0 w-5 h-5 rounded-full bg-white flex items-center justify-center text-[11px]" title={t.agent}>
                            {t.icon}
                          </span>
                          <div className="flex-1 min-w-0 pt-0.5">
                            <span className="font-semibold text-[#4B3FE3]">{t.agent}</span>
                            <span className="mx-1.5 text-[var(--text-tertiary)]">·</span>
                            <span className="text-[var(--text-default)]">{t.action}</span>
                            {t.detail && (
                              <div className="text-[var(--text-tertiary)] mt-0.5 leading-relaxed">{t.detail}</div>
                            )}
                          </div>
                        </div>
                      ))}
                      {msg.streaming && (
                        <div className="flex items-center gap-1.5 pt-1 pl-7 text-[10px] text-[var(--text-tertiary)]">
                          <span className="w-1.5 h-1.5 bg-[#4B3FE3] rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                          <span className="w-1.5 h-1.5 bg-[#4B3FE3] rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                          <span className="w-1.5 h-1.5 bg-[#4B3FE3] rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* 消息正文（有内容才显示） */}
              {msg.content && (
                <div
                  className={`px-4 py-2.5 rounded-2xl text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-[var(--bg-brand)] text-white rounded-br-md'
                      : 'bg-[var(--bg-base-secondary)] text-[var(--text-default)] rounded-bl-md markdown-body'
                  }`}
                >
                  {msg.role === 'assistant' ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                      {msg.content}
                    </ReactMarkdown>
                  ) : (
                    msg.content
                  )}
                </div>
              )}

              {/* 交互选项按钮（选择题）— 有 interactive 且未在流式中 */}
              {msg.role === 'assistant' && msg.interactive && msg.interactive.type === 'choice' && !msg.streaming && (
                <div className="w-full space-y-1.5 mt-1">
                  {msg.interactive.options.map((opt, idx) => {
                    const letter = String.fromCharCode(65 + idx);
                    const isSelected = msg.selectedIndex === idx;
                    const isDisabled = msg.selectedIndex !== undefined;
                    return (
                      <button
                        key={idx}
                        onClick={() => handleOptionClick(msg.id, idx)}
                        disabled={isDisabled}
                        className={`w-full text-left px-3 py-2 rounded-xl border-2 transition-all flex items-center gap-2.5 text-sm
                          ${isSelected
                            ? 'border-[var(--bg-brand)] bg-[var(--bg-brand)]/10 text-[var(--text-brand)] font-medium'
                            : isDisabled
                              ? 'border-[var(--border-neutral-l1)] bg-[var(--bg-base-secondary)] text-[var(--text-tertiary)] cursor-not-allowed'
                              : 'border-[var(--border-neutral-l1)] bg-white text-[var(--text-default)] hover:border-[var(--bg-brand)]/50 hover:bg-[var(--bg-brand)]/5 cursor-pointer'
                          }`}
                      >
                        <span
                          className={`w-6 h-6 rounded-full border-2 flex items-center justify-center text-xs font-bold flex-shrink-0
                            ${isSelected
                              ? 'border-[var(--bg-brand)] bg-[var(--bg-brand)] text-white'
                              : isDisabled
                                ? 'border-[var(--border-neutral-l2)] text-[var(--text-tertiary)]'
                                : 'border-[var(--border-neutral-l2)] text-[var(--text-secondary)]'
                            }`}
                        >
                          {letter}
                        </span>
                        <span className="flex-1 break-all">{opt}</span>
                        {isSelected && <span className="text-[var(--text-brand)] flex-shrink-0">✓</span>}
                      </button>
                    );
                  })}
                </div>
              )}

              {/* 空 assistant 消息（还没收到 final）不显示气泡，只显示 trace + 打字动画 */}
              {msg.role === 'assistant' && !msg.content && msg.streaming && (msg.traces?.length ?? 0) === 0 && (
                <div className="bg-[var(--bg-base-secondary)] rounded-2xl rounded-bl-md px-4 py-3">
                  <div className="flex gap-1.5">
                    <span className="w-2 h-2 bg-[var(--text-tertiary)] rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-2 h-2 bg-[var(--text-tertiary)] rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-2 h-2 bg-[var(--text-tertiary)] rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-[var(--bg-brand)] flex items-center justify-center flex-shrink-0">
                <User className="w-4 h-4 text-white" />
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="p-4 border-t border-[var(--border-neutral-l1)]">
        <div className="flex gap-2">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            disabled={isLoading}
            rows={1}
            className="flex-1 resize-none px-4 py-2.5 bg-[var(--bg-base-secondary)] rounded-xl text-sm text-[var(--text-default)] placeholder-[var(--text-tertiary)] outline-none focus:ring-2 focus:ring-[var(--bg-brand)]/30 disabled:opacity-50"
          />
          <button
            onClick={() => handleSend()}
            disabled={isLoading || !input.trim()}
            className="w-10 h-10 flex items-center justify-center rounded-xl bg-[var(--bg-brand)] text-white hover:bg-[var(--bg-brand-hover)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex-shrink-0"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
      </div>

      <style jsx>{`
        @keyframes slideInLeft {
          from { opacity: 0; transform: translateX(-8px); }
          to { opacity: 1; transform: translateX(0); }
        }
      `}</style>
    </div>
  );
}
