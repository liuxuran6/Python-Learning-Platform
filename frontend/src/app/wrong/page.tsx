'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import { ArrowLeft, Check, X, BookOpen } from '@/components/Icons';
import { api, StudentData, WrongQuestion, WrongQuestionsData } from '@/lib/api';

const DIFFICULTY_LABELS: Record<string, string> = {
  beginner: '入门',
  intermediate: '基础',
  advanced: '进阶',
};

export default function WrongQuestionsPage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [data, setData] = useState<WrongQuestionsData | null>(null);
  const [activeKp, setActiveKp] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Record<number, boolean>>({});

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [studentData, wrongData] = await Promise.all([
          api.getStudent(1),
          api.getWrongQuestions(1),
        ]);
        if (cancelled) return;
        setStudent(studentData);
        setData(wrongData);
      } catch (err) {
        console.error('[wrong] 加载失败:', err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  const filtered = data?.questions.filter((q) => !activeKp || q.kp === activeKp) ?? [];

  const toggleExpand = (id: number) => {
    setExpanded((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const correctIndex = (q: WrongQuestion): number => {
    const n = parseInt(q.answer, 10);
    return Number.isNaN(n) ? -1 : n;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">正在加载错题本…</span>
        </div>
      </div>
    );
  }

  const total = data?.total ?? 0;

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={student?.level ?? 1}
        currentExp={student?.xp ?? 0}
        maxExp={student?.xp_to_next ?? 100}
        lives={student?.hearts ?? 5}
        streak={student?.streak_days ?? 0}
        gems={student?.gems ?? 0}
      />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="wrong" />

      <div className="lg:pl-64 pt-16">
        <div className="p-4 md:p-6 lg:p-8 max-w-4xl mx-auto">
          <div className="flex items-center justify-between mb-4">
            <button
              onClick={() => router.push('/')}
              className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
              <span className="text-sm font-medium">返回地图</span>
            </button>
            <span className="px-3 py-1.5 bg-[var(--bg-brand)] text-white text-sm font-semibold rounded-full">
              错题本
            </span>
          </div>

          <div className="mb-6">
            <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-2 flex items-center gap-2">
              📕 我的错题本
            </h1>
            <p className="text-[var(--text-secondary)] text-sm md:text-base">
              这里收录你做错过的题目，反复复习薄弱点，才能真正掌握。
            </p>
          </div>

          {total === 0 ? (
            <div className="bg-white rounded-2xl p-10 text-center shadow-[var(--shadow-sm)]">
              <div className="text-5xl mb-4">🎉</div>
              <h2 className="text-xl font-bold text-[var(--text-default)] mb-2">还没有错题</h2>
              <p className="text-[var(--text-secondary)] mb-6">
                继续闯关做题吧，做错的题目会自动收录到这里，方便你回顾。
              </p>
              <button
                onClick={() => router.push('/')}
                className="px-6 py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] transition-colors"
              >
                去学习地图闯关
              </button>
            </div>
          ) : (
            <>
              {/* 知识点错题分布 */}
              {data && data.kp_stats.length > 0 && (
                <div className="mb-6 flex flex-wrap gap-2">
                  <button
                    onClick={() => setActiveKp(null)}
                    className={`px-3 py-1.5 rounded-full text-sm font-medium transition-all border-2
                      ${activeKp === null
                        ? 'border-[var(--bg-brand)] bg-[var(--bg-brand)] text-white'
                        : 'border-[var(--border-neutral-l1)] text-[var(--text-secondary)] hover:border-[var(--bg-brand)]/50'
                      }`}
                  >
                    全部 ({total})
                  </button>
                  {data.kp_stats.map((s) => (
                    <button
                      key={s.kp}
                      onClick={() => setActiveKp(s.kp)}
                      className={`px-3 py-1.5 rounded-full text-sm font-medium transition-all border-2
                        ${activeKp === s.kp
                          ? 'border-[var(--bg-brand)] bg-[var(--bg-brand)] text-white'
                          : 'border-[var(--border-neutral-l1)] text-[var(--text-secondary)] hover:border-[var(--bg-brand)]/50'
                        }`}
                    >
                      {s.kp} ({s.wrong_count})
                    </button>
                  ))}
                </div>
              )}

              {/* 错题列表 */}
              <div className="space-y-4">
                {filtered.map((q, idx) => {
                  const ci = correctIndex(q);
                  const isOpen = expanded[q.question_id];
                  return (
                    <div
                      key={q.question_id}
                      className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 animate-slide-up"
                      style={{ animationDelay: `${idx * 60}ms` }}
                    >
                      <div className="flex items-start gap-3 mb-3">
                        <div className="w-8 h-8 rounded-lg bg-[var(--status-error-default)]/10 text-[var(--status-error-default)] flex items-center justify-center font-bold flex-shrink-0">
                          {idx + 1}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1 flex-wrap">
                            <span className="text-xs px-2 py-0.5 rounded-full bg-[var(--bg-base-tertiary)] text-[var(--text-tertiary)]">
                              {q.kp}
                            </span>
                            {q.difficulty && (
                              <span className="text-xs px-2 py-0.5 rounded-full bg-[#3F85FF]/10 text-[#3F85FF]">
                                {DIFFICULTY_LABELS[q.difficulty] || q.difficulty}
                              </span>
                            )}
                            {q.question_type === 'code' && (
                              <span className="text-xs px-2 py-0.5 rounded-full bg-[#4B3FE3]/10 text-[#4B3FE3]">
                                代码题
                              </span>
                            )}
                          </div>
                          <h3 className="text-base font-semibold text-[var(--text-default)] leading-relaxed whitespace-pre-wrap">
                            {q.question}
                          </h3>
                        </div>
                      </div>

                      {q.options.length > 0 && (
                        <div className="space-y-2 mb-3 ml-11">
                          {q.options.map((opt, optIdx) => {
                            const isCorrect = optIdx === ci;
                            return (
                              <div
                                key={optIdx}
                                className={`p-3 rounded-xl border-2 flex items-center gap-3 text-sm
                                  ${isCorrect
                                    ? 'border-[var(--status-success-default)] bg-[var(--status-success-default)]/10'
                                    : 'border-[var(--border-neutral-l1)]'
                                  }`}
                              >
                                <span
                                  className={`w-6 h-6 rounded-full border-2 flex items-center justify-center font-semibold text-xs flex-shrink-0
                                    ${isCorrect
                                      ? 'border-[var(--status-success-default)] bg-[var(--status-success-default)] text-white'
                                      : 'border-[var(--border-neutral-l2)] text-[var(--text-tertiary)]'
                                    }`}
                                >
                                  {String.fromCharCode(65 + optIdx)}
                                </span>
                                <span className="flex-1 text-[var(--text-default)]">{opt}</span>
                                {isCorrect && <Check className="w-4 h-4 text-[var(--status-success-default)] flex-shrink-0" />}
                              </div>
                            );
                          })}
                        </div>
                      )}

                      <div className="ml-11">
                        <button
                          onClick={() => toggleExpand(q.question_id)}
                          className="flex items-center gap-1.5 text-sm text-[var(--text-brand)] font-medium hover:underline"
                        >
                          <BookOpen className="w-4 h-4" />
                          {isOpen ? '收起解析' : '查看解析'}
                        </button>
                        {isOpen && q.explanation && (
                          <div className="mt-2 p-3 rounded-xl bg-[#FEA900]/10 text-[var(--text-default)] text-sm leading-relaxed whitespace-pre-wrap">
                            💡 {q.explanation}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
