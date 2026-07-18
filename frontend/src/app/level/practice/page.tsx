'use client';

import { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import dynamic from 'next/dynamic';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import AIChatBox from '@/components/AIChatBox';
import { ChevronLeft, Check, X, Play, RotateCcw } from '@/components/Icons';
import { practiceQuestions, userProgress } from '@/lib/data';
import { api, StudentData, QuestionData } from '@/lib/api';
import { markdownComponents } from '@/lib/markdown-components';

const MonacoEditor = dynamic(() => import('@monaco-editor/react'), { ssr: false });

export default function PracticePage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center"><div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" /></div>}>
      <PracticePageInner />
    </Suspense>
  );
}

function PracticePageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const isReviewMode = searchParams.get('review') === '1';
  const requestedLevelId = searchParams.get('level');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [correctCount, setCorrectCount] = useState(0);
  const [streak, setStreak] = useState(0);
  const [isCorrect, setIsCorrect] = useState(false);
  const [loading, setLoading] = useState(true);
  const [apiStudent, setApiStudent] = useState<StudentData | null>(null);
  const [apiQuestions, setApiQuestions] = useState<QuestionData[] | null>(null);
  const [apiExplanation, setApiExplanation] = useState<string | null>(null);
  const [helpLoading, setHelpLoading] = useState(false);
  const [helpContent, setHelpContent] = useState<string | null>(null);
  const [currentLevelId, setCurrentLevelId] = useState<number | null>(null);
  const [levelName, setLevelName] = useState('练习');
  const [levelKp, setLevelKp] = useState('');
  const [code, setCode] = useState('');
  const [codeOutput, setCodeOutput] = useState('');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [student, mapData] = await Promise.all([
          api.getStudent(1),
          api.getMap(1),
        ]);
        setApiStudent(student);

        const targetLevel = requestedLevelId
          ? mapData.find((l) => String(l.id) === requestedLevelId)
          : mapData.find(
              (l) => l.status === 'learn' || l.status === 'practice' || l.status === 'boss'
            );

        if (targetLevel) {
          setCurrentLevelId(targetLevel.id);
          setLevelName(targetLevel.name);
          setLevelKp(targetLevel.kp);
          if (!isReviewMode) {
            try {
              await api.startPhase(targetLevel.id, 'practice');
            } catch (phaseErr) {
              console.warn('[practice] startPhase 失败（可能已完成）:', phaseErr);
            }
          }
          const questions = await api.getPracticeQuestions(targetLevel.kp);
          setApiQuestions(questions);
        }
      } catch (err) {
        console.error('获取练习数据失败，使用静态数据:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [requestedLevelId, isReviewMode]);

  const displayQuestions = apiQuestions
    ? apiQuestions.map((q) => ({
        question: q.question_text,
        options: q.options,
        correctIndex: parseInt(q.answer, 10),
        explanation: q.explanation,
        id: q.id,
        questionType: q.question_type || 'practice',
      }))
    : practiceQuestions;

  const currentQuestion = displayQuestions[currentQuestionIndex];
  const totalQuestions = displayQuestions.length;
  const isCodeQuestion = (currentQuestion?.questionType === 'code' || currentQuestion?.questionType === 'boss') && !currentQuestion?.options?.length;
  const accuracy = currentQuestionIndex > 0 ? Math.round((correctCount / currentQuestionIndex) * 100) : 0;

  const displayStudent = apiStudent || {
    level: userProgress.level,
    exp: userProgress.exp,
    xp_to_next: userProgress.expToNext,
    hearts: userProgress.hearts,
    streak: userProgress.streak,
    gems: userProgress.gems,
  } as StudentData & { xp_to_next: number };

  const handleOptionClick = (index: number) => {
    if (showFeedback) return;
    setSelectedOption(index);
  };

  const handleRunCode = async () => {
    if (!code.trim()) return;
    setCodeOutput('正在运行...');
    try {
      const res = await api.chat(1, code);
      setCodeOutput(res.response || '(无输出)');
    } catch {
      setCodeOutput('运行失败，请检查代码');
    }
  };

  const handleAskHelp = async () => {
    if (helpLoading || helpContent) return;
    setHelpLoading(true);
    try {
      const msg = `我不太懂这道题：${currentQuestion.question}，帮帮我讲解一下思路和推荐相关视频`;
      const res = await api.chat(1, msg);
      setHelpContent(res.response || '暂时没有可用的讲解');
    } catch {
      setHelpContent('讲解服务暂时不可用，请稍后再试');
    } finally {
      setHelpLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (selectedOption === null) return;
    try {
      const result = await api.submitAnswer(currentQuestion.id, selectedOption);
      setIsCorrect(result.is_correct);
      setApiExplanation(result.explanation);
      if (result.is_correct) {
        setCorrectCount((prev) => prev + 1);
        setStreak((prev) => prev + 1);
      } else {
        setStreak(0);
      }
    } catch (err) {
      console.error('提交答案失败，使用本地判断:', err);
      const correct = selectedOption === currentQuestion.correctIndex;
      setIsCorrect(correct);
      setApiExplanation(null);
      if (correct) {
        setCorrectCount((prev) => prev + 1);
        setStreak((prev) => prev + 1);
      } else {
        setStreak(0);
      }
    }
    setShowFeedback(true);
  };

  const handleNextQuestion = () => {
    if (currentQuestionIndex < totalQuestions - 1) {
      setCurrentQuestionIndex((prev) => prev + 1);
      setSelectedOption(null);
      setShowFeedback(false);
      setApiExplanation(null);
      setHelpContent(null);
    }
  };

  const handleBack = () => {
    router.back();
  };

  const handleReturnToLearn = () => {
    router.push('/');
  };

  const handleGoToBoss = async () => {
    // 复习模式：不推进关卡进度，直接进 Boss 页复习
    if (isReviewMode) {
      router.push(`/level/boss?level=${currentLevelId}&review=1`);
      return;
    }
    if (currentLevelId) {
      try {
        await api.completePhase(currentLevelId, 'practice');
      } catch (err) {
        console.error('[practice] completePhase(practice) 失败:', err);
      }
    }
    router.push('/level/boss');
  };

  const getOptionStyle = (index: number) => {
    const baseStyle = 'w-full p-4 rounded-xl border-2 text-left transition-all duration-200 flex items-center gap-3';

    if (!showFeedback) {
      if (selectedOption === index) {
        return `${baseStyle} border-[#3F85FF] bg-[#3F85FF]/10 text-[#3F85FF]`;
      }
      return `${baseStyle} border-[var(--border-neutral-l1)] hover:border-[#3F85FF]/50 hover:bg-[#3F85FF]/5 text-[var(--text-default)]`;
    }

    if (index === currentQuestion.correctIndex) {
      return `${baseStyle} border-[var(--status-success-default)] bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]`;
    }
    if (selectedOption === index && !isCorrect) {
      return `${baseStyle} border-[var(--status-error-default)] bg-[var(--status-error-default)]/10 text-[var(--status-error-default)]`;
    }
    return `${baseStyle} border-[var(--border-neutral-l1)] text-[var(--text-tertiary)] opacity-60`;
  };

  const getOptionBadgeStyle = (index: number) => {
    const baseStyle = 'w-8 h-8 rounded-full border-2 flex items-center justify-center font-semibold text-sm flex-shrink-0';

    if (!showFeedback) {
      if (selectedOption === index) {
        return `${baseStyle} border-[#3F85FF] bg-[#3F85FF] text-white`;
      }
      return `${baseStyle} border-[var(--border-neutral-l2)]`;
    }

    if (index === currentQuestion.correctIndex) {
      return `${baseStyle} border-[var(--status-success-default)] bg-[var(--status-success-default)] text-white`;
    }
    if (selectedOption === index && !isCorrect) {
      return `${baseStyle} border-[var(--status-error-default)] bg-[var(--status-error-default)] text-white`;
    }
    return `${baseStyle} border-[var(--border-neutral-l2)] opacity-60`;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[#3F85FF] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">加载中...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={displayStudent.level}
        currentExp={displayStudent.exp}
        maxExp={displayStudent.xp_to_next}
        lives={displayStudent.hearts}
        streak={displayStudent.streak}
        gems={displayStudent.gems}
      />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="pt-16 lg:pl-64 flex min-h-screen">
        <div className="flex-1 p-4 lg:p-8 flex flex-col lg:flex-row gap-6 max-w-[1600px] mx-auto w-full">
          <div className="flex-1 flex flex-col gap-6">
            {isReviewMode && (
              <div className="rounded-xl p-3 bg-gradient-to-r from-[#15A877]/10 to-[#3F85FF]/10 border border-[#3F85FF]/30 text-sm text-[var(--text-secondary)] flex items-center gap-2">
                <span className="text-lg">🔄</span>
                <span><strong className="text-[var(--text-default)]">复习模式</strong> · 这一关已经通关，重做不影响进度</span>
              </div>
            )}
            <div className="flex items-center justify-between">
              <button
                onClick={handleBack}
                className="flex items-center gap-2 px-4 py-2 rounded-lg hover:bg-white transition-colors"
              >
                <ChevronLeft className="w-5 h-5 text-[var(--text-secondary)]" />
                <span className="text-[var(--text-secondary)]">返回</span>
              </button>

              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1 px-3 py-1 rounded-full bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]">
                  <Check className="w-4 h-4" />
                  <span className="text-sm font-medium">学</span>
                </div>
                <div className="w-8 h-0.5 bg-[var(--status-success-default)]" />
                <div className="flex items-center gap-1 px-3 py-1 rounded-full bg-[#3F85FF]/10 text-[#3F85FF]">
                  <span className="text-sm font-medium">练</span>
                </div>
                <div className="w-8 h-0.5 bg-[var(--border-neutral-l2)]" />
                <div className="flex items-center gap-1 px-3 py-1 rounded-full bg-[var(--bg-base-tertiary)] text-[var(--text-tertiary)]">
                  <span className="text-sm font-medium">Boss</span>
                </div>
              </div>

              <div className="w-[88px]" />
            </div>

            <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-6 lg:p-8 animate-slide-up">
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-[#3F85FF] flex items-center justify-center text-white font-bold text-lg">
                    练
                  </div>
                  <div>
                    <h1 className="text-2xl font-bold text-[var(--text-default)]">{levelName} - 练习</h1>
                    <p className="text-sm text-[var(--text-tertiary)]">通过选择题巩固所学知识</p>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm text-[var(--text-tertiary)]">进度</div>
                  <div className="text-lg font-bold text-[#3F85FF]">第{currentQuestionIndex + 1}/{totalQuestions}题</div>
                </div>
              </div>

              <div className="w-full h-2 bg-[var(--bg-base-secondary)] rounded-full mb-8 overflow-hidden">
                <div
                  className="h-full bg-[#3F85FF] rounded-full transition-all duration-500"
                  style={{ width: `${((currentQuestionIndex + (showFeedback ? 1 : 0)) / totalQuestions) * 100}%` }}
                />
              </div>

              <div className="mb-8">
                <h2 className="text-xl font-semibold text-[var(--text-default)] mb-6 leading-relaxed">
                  {currentQuestion.question}
                </h2>

                <div className="space-y-3">
                  {currentQuestion.options.map((option, index) => (
                    <button
                      key={index}
                      onClick={() => handleOptionClick(index)}
                      disabled={showFeedback}
                      className={getOptionStyle(index)}
                    >
                      <span className={getOptionBadgeStyle(index)}>
                        {String.fromCharCode(65 + index)}
                      </span>
                      <span className="flex-1">{option}</span>
                      {showFeedback && index === currentQuestion.correctIndex && (
                        <Check className="w-6 h-6 text-[var(--status-success-default)]" />
                      )}
                      {showFeedback && selectedOption === index && !isCorrect && index !== currentQuestion.correctIndex && (
                        <X className="w-6 h-6 text-[var(--status-error-default)]" />
                      )}
                    </button>
                  ))}
                </div>
              </div>

              {showFeedback && (
                <div className={`p-4 rounded-xl mb-6 animate-slide-up ${
                  isCorrect ? 'bg-[var(--status-success-default)]/10' : 'bg-[var(--status-error-default)]/10'
                }`}>
                  <div className="flex items-center gap-2 mb-2">
                    {isCorrect ? (
                      <>
                        <Check className="w-5 h-5 text-[var(--status-success-default)]" />
                        <span className="font-semibold text-[var(--status-success-default)]">回答正确！</span>
                      </>
                    ) : (
                      <>
                        <X className="w-5 h-5 text-[var(--status-error-default)]" />
                        <span className="font-semibold text-[var(--status-error-default)]">回答错误</span>
                      </>
                    )}
                  </div>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                    {apiExplanation || currentQuestion.explanation}
                  </p>

                  {/* 答错时提供 AI 深入讲解 + 视频推荐 */}
                  {!isCorrect && (
                    <div className="mt-3">
                      {!helpContent ? (
                        <button
                          onClick={handleAskHelp}
                          disabled={helpLoading}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium bg-[var(--bg-brand)] text-white hover:opacity-90 disabled:opacity-50 transition-all"
                        >
                          {helpLoading ? (
                            <>
                              <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                              AI 正在讲解…
                            </>
                          ) : (
                            <>💡 让 AI 讲解思路 + 推荐视频</>
                          )}
                        </button>
                      ) : (
                        <div className="p-4 rounded-xl bg-white/70 border border-[var(--border-neutral-l1)] text-sm text-[var(--text-default)] leading-relaxed">
                          <div className="font-semibold text-[var(--text-brand)] mb-2 flex items-center gap-1.5">
                            🤖 AI 讲解
                          </div>
                          <div className="markdown-body">
                            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                              {helpContent}
                            </ReactMarkdown>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {showFeedback && currentQuestionIndex < totalQuestions - 1 && (
                <button
                  onClick={handleNextQuestion}
                  className="w-full py-4 rounded-xl bg-[#3F85FF] text-white font-semibold hover:bg-[#3F85FF]/90 active:bg-[#3F85FF]/80 transition-all duration-200 animate-slide-up"
                >
                  下一题
                </button>
              )}

              {showFeedback && currentQuestionIndex === totalQuestions - 1 && (
                <button
                  onClick={handleGoToBoss}
                  className="w-full py-4 rounded-xl bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white font-semibold hover:opacity-90 active:opacity-80 transition-all duration-200 animate-slide-up"
                >
                  挑战Boss战 👹
                </button>
              )}
            </div>

            <div className="flex items-center justify-center gap-6 text-sm">
              <div className="flex items-center gap-2">
                <span className="text-[var(--text-tertiary)]">🔥 连胜</span>
                <span className="font-bold text-[#FEA900]">{streak}</span>
              </div>
              <div className="w-px h-4 bg-[var(--border-neutral-l2)]" />
              <div className="flex items-center gap-2">
                <span className="text-[var(--text-tertiary)]">正确率</span>
                <span className="font-bold text-[var(--status-success-default)]">{accuracy}%</span>
              </div>
              <div className="w-px h-4 bg-[var(--border-neutral-l2)]" />
              <div className="flex items-center gap-2">
                <span className="text-[var(--text-tertiary)]">正确</span>
                <span className="font-bold text-[#3F85FF]">{correctCount}/{currentQuestionIndex + (showFeedback ? 1 : 0)}</span>
              </div>
            </div>

            <div className="flex gap-4 mt-auto">
              <button
                onClick={handleReturnToLearn}
                className="flex-1 py-4 rounded-xl border-2 border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-semibold hover:bg-[var(--bg-base-secondary)] transition-all duration-200"
              >
                返回学习
              </button>
              {isCodeQuestion ? (
                <button
                  onClick={handleRunCode}
                  className="flex-1 py-4 rounded-xl bg-[#15A877] text-white font-semibold hover:bg-[#15A877]/90 transition-all duration-200"
                >
                  <Play className="w-4 h-4 inline mr-1" />
                  运行代码
                </button>
              ) : (
                <button
                  onClick={handleSubmit}
                  disabled={selectedOption === null || showFeedback}
                  className="flex-1 py-4 rounded-xl bg-[#3F85FF] text-white font-semibold hover:bg-[#3F85FF]/90 active:bg-[#3F85FF]/80 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-[0_4px_16px_rgba(63,133,255,0.3)]"
                >
                  提交答案
                </button>
              )}
            </div>
          </div>

          <div className="w-full lg:w-80 xl:w-96 flex-shrink-0">
            <div className="sticky top-20 h-[calc(100vh-6rem)]">
              <AIChatBox />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}