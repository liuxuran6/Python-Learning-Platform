'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import { ArrowLeft, Check, X } from '@/components/Icons';
import { api, StudentData } from '@/lib/api';

interface DiagnosticQuestion {
  id: number;
  kp: string;
  question_text: string;
  options: string[];
  answer: string;
  explanation: string;
}

export default function DiagnosticPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [title, setTitle] = useState('入学诊断测试');
  const [description, setDescription] = useState('');
  const [questions, setQuestions] = useState<DiagnosticQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [hasProfile, setHasProfile] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [studentData, profileData, diagData] = await Promise.all([
          api.getStudent(1),
          api.getProfile(1),
          api.getDiagnostic(),
        ]);

        if (cancelled) return;
        setStudent(studentData);
        setHasProfile(profileData.has_profile);
        setTitle(diagData.title || '入学诊断测试');
        setDescription(diagData.description || '');
        setQuestions(diagData.questions as DiagnosticQuestion[]);
      } catch (err: any) {
        console.error('[diagnostic] 加载失败:', err);
        if (!cancelled) {
          setError(err?.message || '加载失败，请稍后重试');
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
      await api.submitDiagnostic(1, payload);
      router.push('/');
    } catch (err: any) {
      console.error('[diagnostic] 提交失败:', err);
      const msg = err?.message || '提交失败';
      if (msg.includes('画像已存在')) {
        setError('你已经完成过诊断啦～直接去学习吧！');
      } else {
        setError(msg);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleBack = () => {
    router.push('/');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">正在准备诊断题目…</span>
        </div>
      </div>
    );
  }

  if (error && questions.length === 0) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center p-4">
        <div className="bg-white rounded-2xl p-8 max-w-md w-full text-center shadow-[var(--shadow-md)]">
          <div className="text-5xl mb-4">😢</div>
          <h2 className="text-xl font-bold text-[var(--text-default)] mb-2">无法加载诊断</h2>
          <p className="text-[var(--text-secondary)] mb-6">{error}</p>
          <button
            onClick={handleBack}
            className="w-full py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] transition-colors"
          >
            返回首页
          </button>
        </div>
      </div>
    );
  }

  if (hasProfile) {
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
        <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <div className="pt-20 flex items-center justify-center p-4 min-h-[calc(100vh-5rem)]">
          <div className="bg-white rounded-2xl p-8 max-w-md w-full text-center shadow-[var(--shadow-md)]">
            <div className="text-5xl mb-4">🎉</div>
            <h2 className="text-xl font-bold text-[var(--text-default)] mb-2">你已经完成过诊断啦</h2>
            <p className="text-[var(--text-secondary)] mb-6">
              画像已经生成，继续去学习地图闯关吧！
            </p>
            <button
              onClick={() => router.push('/')}
              className="w-full py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] transition-colors"
            >
              返回学习地图
            </button>
          </div>
        </div>
      </div>
    );
  }

  const answeredCount = Object.keys(answers).length;
  const progress = questions.length > 0 ? (answeredCount / questions.length) * 100 : 0;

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
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="pt-20 p-4 md:p-8 max-w-3xl mx-auto">
        <div className="flex items-center justify-between mb-4">
          <button
            onClick={handleBack}
            className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
            <span className="text-sm font-medium">返回</span>
          </button>
          <span className="px-3 py-1.5 bg-[var(--bg-brand)] text-white text-sm font-semibold rounded-full">
            诊断
          </span>
        </div>

        <div className="mb-6">
          <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-2">
            {title}
          </h1>
          <p className="text-[var(--text-secondary)] text-sm md:text-base">
            {description || '完成 5 道题，了解你的 Python 基础，为你定制专属学习路径。'}
          </p>
        </div>

        <div className="mb-6">
          <div className="flex items-center justify-between text-sm text-[var(--text-tertiary)] mb-2">
            <span>已作答</span>
            <span>{answeredCount} / {questions.length}</span>
          </div>
          <div className="w-full h-2.5 bg-[var(--bg-base-tertiary)] rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] transition-all duration-500"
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
                  <div className="w-8 h-8 rounded-lg bg-[var(--bg-brand)] text-white flex items-center justify-center font-bold flex-shrink-0">
                    {idx + 1}
                  </div>
                  <div className="flex-1">
                    <div className="text-xs text-[var(--text-tertiary)] mb-1">
                      知识点：{q.kp}
                    </div>
                    <h3 className="text-base md:text-lg font-semibold text-[var(--text-default)] leading-relaxed">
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
                            ? 'border-[#3F85FF] bg-[#3F85FF]/10 text-[#3F85FF]'
                            : 'border-[var(--border-neutral-l1)] hover:border-[#3F85FF]/50 hover:bg-[#3F85FF]/5 text-[var(--text-default)]'
                          }
                        `}
                      >
                        <span
                          className={`w-7 h-7 rounded-full border-2 flex items-center justify-center font-semibold text-sm flex-shrink-0
                            ${isSelected
                              ? 'border-[#3F85FF] bg-[#3F85FF] text-white'
                              : 'border-[var(--border-neutral-l2)] text-[var(--text-tertiary)]'
                            }
                          `}
                        >
                          {String.fromCharCode(65 + optIdx)}
                        </span>
                        <span className="flex-1 text-sm md:text-base">{opt}</span>
                        {isSelected && <Check className="w-5 h-5 text-[#3F85FF] flex-shrink-0" />}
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
          className="w-full py-4 rounded-xl bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] text-white font-semibold hover:opacity-90 active:opacity-80 disabled:opacity-40 disabled:cursor-not-allowed transition-all duration-200 shadow-[var(--shadow-brand)] flex items-center justify-center gap-2"
        >
          {submitting ? (
            <>
              <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              正在生成你的学习画像…
            </>
          ) : allAnswered ? (
            <>提交诊断，定制我的学习路径 🚀</>
          ) : (
            <>请回答所有题目（{questions.length - answeredCount} 题待完成）</>
          )}
        </button>
      </div>
    </div>
  );
}
