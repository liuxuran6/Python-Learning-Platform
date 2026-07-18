'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import { ArrowLeft, Check, X } from '@/components/Icons';
import { api, StudentData, QuestionData, WeeklyResult } from '@/lib/api';

export default function WeeklyPage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [title, setTitle] = useState('周测 - 本周学习内容检测');
  const [basedOnKps, setBasedOnKps] = useState<string[]>([]);
  const [questions, setQuestions] = useState<QuestionData[]>([]);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<WeeklyResult | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [studentData, quizData] = await Promise.all([
          api.getStudent(1),
          api.getWeeklyQuiz(1),
        ]);
        if (cancelled) return;
        setStudent(studentData);
        setTitle(quizData.title || '周测 - 本周学习内容检测');
        setBasedOnKps(quizData.based_on_kps || []);
        setQuestions(quizData.questions || []);
      } catch (err) {
        const msg = err instanceof Error ? err.message : '加载失败';
        if (!cancelled) {
          setError(msg.includes('400') ? '请先完成入学诊断，才能进行周测哦～' : msg);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => { cancelled = true; };
  }, []);

  const handleSelect = (questionId: number, optionIndex: number) => {
    setAnswers((prev) => ({ ...prev, [questionId]: optionIndex }));
  };

  const allAnswered = questions.length > 0 && questions.every((q) => answers[q.id] !== undefined);

  const handleSubmit = async () => {
    if (!allAnswered || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const payload = questions.map((q) => ({
        question_id: q.id,
        answer: answers[q.id],
        kp: q.kp,
      }));
      const res = await api.submitWeekly(1, payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败');
    } finally {
      setSubmitting(false);
    }
  };

  const headerProps = {
    onMenuClick: () => setSidebarOpen(true),
    level: student?.level ?? 1,
    currentExp: student?.xp ?? 0,
    maxExp: student?.xp_to_next ?? 100,
    lives: student?.hearts ?? 5,
    streak: student?.streak_days ?? 0,
    gems: student?.gems ?? 0,
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">正在准备本周周测…</span>
        </div>
      </div>
    );
  }

  if (error && questions.length === 0) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl p-8 max-w-md w-full text-center shadow-[var(--shadow-md)]">
          <div className="text-5xl mb-4">📅</div>
          <h2 className="text-xl font-bold text-[var(--text-default)] mb-2">无法开始周测</h2>
          <p className="text-[var(--text-secondary)] mb-6">{error}</p>
          <button
            onClick={() => router.push('/')}
            className="w-full py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] transition-colors"
          >
            返回学习地图
          </button>
        </div>
      </div>
    );
  }

  // 周报结果面板
  if (result) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)]">
        <Header {...headerProps} />
        <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="weekly" />
        <div className="pt-20 p-4 md:p-8 max-w-3xl mx-auto">
          <div className="bg-white rounded-2xl shadow-[var(--shadow-md)] p-6 md:p-8 animate-slide-up">
            <div className="text-center mb-6">
              <div className="text-6xl mb-3">📊</div>
              <h1 className="text-2xl font-bold text-[var(--text-default)] mb-1">本周学习周报</h1>
              <p className="text-[var(--text-secondary)] text-sm">周测完成，画像与学习路径已更新</p>
            </div>

            <div className="grid grid-cols-2 gap-4 mb-6">
              <div className="rounded-xl bg-[var(--bg-base-secondary)] p-4 text-center">
                <div className="text-3xl font-bold text-[var(--text-brand)]">
                  {result.correct_count}/{result.total}
                </div>
                <div className="text-sm text-[var(--text-tertiary)] mt-1">答对题数</div>
              </div>
              <div className="rounded-xl bg-[var(--bg-base-secondary)] p-4 text-center">
                <div className="text-3xl font-bold text-[#15A877]">{result.accuracy}%</div>
                <div className="text-sm text-[var(--text-tertiary)] mt-1">本次正确率</div>
              </div>
            </div>

            {result.weak_kps.length > 0 && (
              <div className="mb-5">
                <h3 className="text-sm font-semibold text-[var(--text-default)] mb-2">🎯 需要加强的知识点</h3>
                <div className="flex flex-wrap gap-2">
                  {result.weak_kps.map((kp) => (
                    <span key={kp} className="px-3 py-1.5 rounded-full bg-[#FEA900]/15 text-[#B37700] text-sm font-medium">
                      {kp}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {result.hidden_level_suggestions.length > 0 && (
              <div className="mb-5">
                <h3 className="text-sm font-semibold text-[var(--text-default)] mb-2">🔮 新解锁的强化关卡</h3>
                <div className="space-y-2">
                  {result.hidden_level_suggestions.flatMap((hs) =>
                    hs.suggestions.map((s) => (
                      <div key={s.level_id} className="rounded-xl border border-[#4B3FE3]/20 bg-[#4B3FE3]/5 p-3 text-sm text-[var(--text-secondary)]">
                        {s.message}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            {result.message && (
              <div className="mb-6 rounded-xl bg-[var(--bg-base-secondary)] p-4">
                <pre className="whitespace-pre-wrap text-sm text-[var(--text-secondary)] leading-relaxed font-sans">
                  {result.message}
                </pre>
              </div>
            )}

            <div className="flex gap-3">
              <button
                onClick={() => router.push('/graph')}
                className="flex-1 py-3.5 rounded-xl border-2 border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-semibold hover:bg-[var(--bg-base-secondary)] transition-colors"
              >
                查看知识图谱
              </button>
              <button
                onClick={() => router.push('/')}
                className="flex-1 py-3.5 rounded-xl bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] text-white font-semibold hover:opacity-90 transition-all shadow-[var(--shadow-brand)]"
              >
                返回学习地图 →
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const answeredCount = Object.keys(answers).length;
  const progress = questions.length > 0 ? (answeredCount / questions.length) * 100 : 0;

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header {...headerProps} />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="weekly" />

      <div className="pt-20 p-4 md:p-8 max-w-3xl mx-auto">
        <div className="flex items-center justify-between mb-4">
          <button
            onClick={() => router.push('/')}
            className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
            <span className="text-sm font-medium">返回</span>
          </button>
          <span className="px-3 py-1.5 bg-[#4B3FE3] text-white text-sm font-semibold rounded-full">
            周测
          </span>
        </div>

        <div className="mb-6">
          <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-2">{title}</h1>
          <p className="text-[var(--text-secondary)] text-sm md:text-base">
            检验本周学习成果，完成后将更新你的学习画像和路径。
          </p>
          {basedOnKps.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-3">
              {basedOnKps.map((kp) => (
                <span key={kp} className="px-2.5 py-1 rounded-full bg-[var(--bg-base-tertiary)] text-[var(--text-tertiary)] text-xs">
                  {kp}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="mb-6">
          <div className="flex items-center justify-between text-sm text-[var(--text-tertiary)] mb-2">
            <span>已作答</span>
            <span>{answeredCount} / {questions.length}</span>
          </div>
          <div className="w-full h-2.5 bg-[var(--bg-base-tertiary)] rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#4B3FE3] to-[#6A6FFF] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        <div className="space-y-6 mb-8">
          {questions.map((q, idx) => {
            const selected = answers[q.id];
            return (
              <div
                key={q.id}
                className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 animate-slide-up"
                style={{ animationDelay: `${idx * 80}ms` }}
              >
                <div className="flex items-start gap-3 mb-4">
                  <div className="w-8 h-8 rounded-lg bg-[#4B3FE3] text-white flex items-center justify-center font-bold flex-shrink-0">
                    {idx + 1}
                  </div>
                  <div className="flex-1">
                    <div className="text-xs text-[var(--text-tertiary)] mb-1">知识点：{q.kp}</div>
                    <h3 className="text-base md:text-lg font-semibold text-[var(--text-default)] leading-relaxed whitespace-pre-wrap">
                      {q.question_text}
                    </h3>
                  </div>
                </div>

                <div className="space-y-2.5">
                  {q.options.map((opt, optIdx) => {
                    const isSelected = selected === optIdx;
                    return (
                      <button
                        key={optIdx}
                        onClick={() => handleSelect(q.id, optIdx)}
                        className={`w-full p-3.5 rounded-xl border-2 text-left transition-all duration-200 flex items-center gap-3
                          ${isSelected
                            ? 'border-[#4B3FE3] bg-[#4B3FE3]/10 text-[#4B3FE3]'
                            : 'border-[var(--border-neutral-l1)] hover:border-[#4B3FE3]/50 hover:bg-[#4B3FE3]/5 text-[var(--text-default)]'
                          }
                        `}
                      >
                        <span
                          className={`w-7 h-7 rounded-full border-2 flex items-center justify-center font-semibold text-sm flex-shrink-0
                            ${isSelected
                              ? 'border-[#4B3FE3] bg-[#4B3FE3] text-white'
                              : 'border-[var(--border-neutral-l2)] text-[var(--text-tertiary)]'
                            }
                          `}
                        >
                          {String.fromCharCode(65 + optIdx)}
                        </span>
                        <span className="flex-1 text-sm md:text-base">{opt}</span>
                        {isSelected && <Check className="w-5 h-5 text-[#4B3FE3] flex-shrink-0" />}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>

        {error && (
          <div className="mb-4 p-4 rounded-xl bg-[var(--status-error-default)]/10 text-[var(--status-error-default)] text-sm flex items-center gap-2">
            <X className="w-5 h-5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <button
          onClick={handleSubmit}
          disabled={!allAnswered || submitting}
          className="w-full py-4 rounded-xl bg-gradient-to-r from-[#4B3FE3] to-[#6A6FFF] text-white font-semibold hover:opacity-90 active:opacity-80 disabled:opacity-40 disabled:cursor-not-allowed transition-all duration-200 shadow-[var(--shadow-brand)] flex items-center justify-center gap-2"
        >
          {submitting ? (
            <>
              <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              正在生成本周周报…
            </>
          ) : allAnswered ? (
            <>提交周测，查看周报 📊</>
          ) : (
            <>请回答所有题目（还剩 {questions.length - answeredCount} 题）</>
          )}
        </button>
      </div>
    </div>
  );
}
