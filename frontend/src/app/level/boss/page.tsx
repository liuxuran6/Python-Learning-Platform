'use client';

import { useState, useRef, useEffect, useCallback, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import dynamic from 'next/dynamic';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import AIChatBox from '@/components/AIChatBox';
import { ChevronLeft, Check, Play, RotateCcw, Lightbulb, X } from '@/components/Icons';
import { codeChallenge, userProgress } from '@/lib/data';
import { api, StudentData, QuestionData } from '@/lib/api';

// Dynamic import of Monaco Editor (client-side only, avoids SSR issues)
const MonacoEditor = dynamic(() => import('@monaco-editor/react'), { ssr: false });

type PyodideWorkerResult =
  | { type: 'result'; success: boolean; output: string; error: string | null }
  | { type: 'judged'; passed: boolean; output: string; error: string | null }
  | { type: 'status'; message: string };

interface CodeMeta {
  initial_code?: string;
  judge_mode?: string;
  test_code?: string;
  expected_output?: string;
  reference_solution?: string;
  match?: string;
}

export default function BossPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center"><div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" /></div>}>
      <BossPageInner />
    </Suspense>
  );
}

function BossPageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const isReviewMode = searchParams.get('review') === '1';
  const requestedLevelId = searchParams.get('level');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [code, setCode] = useState(codeChallenge.initialCode);
  const [output, setOutput] = useState('等待运行代码...');
  const [bossHp, setBossHp] = useState(100);
  const [playerHp, setPlayerHp] = useState(100);
  const [showHints, setShowHints] = useState([false, false, false]);
  const [isRunning, setIsRunning] = useState(false);
  const [showVictory, setShowVictory] = useState(false);
  const [rewards, setRewards] = useState({ exp: 0, gems: 0 });
  const [pyodideReady, setPyodideReady] = useState(false);
  const [pyodideLoading, setPyodideLoading] = useState(false);
  const [pyodideProgress, setPyodideProgress] = useState(0);
  const [pyodideDetail, setPyodideDetail] = useState('');

  const workerRef = useRef<Worker | null>(null);

  const [student, setStudent] = useState<StudentData | null>(null);
  const [challenge, setChallenge] = useState(codeChallenge);
  const [codeMeta, setCodeMeta] = useState<CodeMeta | null>(null);
  // 选择题 Boss：需要多题+正确率判定，用队列而不是单题
  const [choiceQuestions, setChoiceQuestions] = useState<QuestionData[]>([]);
  const [choiceIndex, setChoiceIndex] = useState(0);
  const [choiceCorrectCount, setChoiceCorrectCount] = useState(0);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [choiceFeedback, setChoiceFeedback] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [currentLevelId, setCurrentLevelId] = useState<number | null>(null);

  // 当前正在答的选择题（供 UI 渲染）
  const choiceQuestion: QuestionData | null = choiceQuestions[choiceIndex] || null;
  const choiceTotal = choiceQuestions.length;
  // Boss 判定阈值：正确率 ≥ 2/3
  const passCorrectRequired = choiceTotal > 0 ? Math.ceil(choiceTotal * 2 / 3) : 0;

  const bossMaxHp = 100;
  const playerMaxHp = 100;

  // Initialize Pyodide worker
  useEffect(() => {
    const worker = new Worker(new URL('@/workers/pyodide.worker', import.meta.url));

    worker.onmessage = (e: MessageEvent<PyodideWorkerResult>) => {
      const { type } = e.data;
      if (type === 'status') {
        const msg = e.data as { type: 'status'; message: string; progress?: number; detail?: string };
        if (msg.message === 'ready') {
          setPyodideReady(true);
          setPyodideLoading(false);
          setPyodideProgress(100);
        } else if (msg.message === 'loading') {
          setPyodideLoading(true);
          setPyodideProgress(msg.progress || 0);
          setPyodideDetail(msg.detail || '');
        }
      }
    };

    workerRef.current = worker;

    return () => {
      worker.terminate();
    };
  }, []);

  // Run Python code via Pyodide worker
  const runCodeWithPyodide = useCallback((code: string): Promise<{ success: boolean; output: string; error: string | null }> => {
    return new Promise((resolve) => {
      const worker = workerRef.current;
      if (!worker) {
        resolve({ success: false, output: '', error: 'Pyodide worker not ready' });
        return;
      }

      const handler = (e: MessageEvent<PyodideWorkerResult>) => {
        if (e.data.type === 'result') {
          worker.removeEventListener('message', handler);
          resolve({ success: e.data.success, output: e.data.output, error: e.data.error });
        }
      };

      worker.addEventListener('message', handler);
      worker.postMessage({ type: 'run', code });
    });
  }, []);

  // Judge code against the question's code_meta via Pyodide worker
  const judgeCodeWithPyodide = useCallback(
    (code: string, meta: CodeMeta): Promise<{ passed: boolean; output: string; error: string | null }> => {
      return new Promise((resolve) => {
        const worker = workerRef.current;
        if (!worker) {
          resolve({ passed: false, output: '', error: 'Pyodide worker not ready' });
          return;
        }

        const handler = (e: MessageEvent<PyodideWorkerResult>) => {
          if (e.data.type === 'judged') {
            worker.removeEventListener('message', handler);
            resolve({ passed: e.data.passed, output: e.data.output, error: e.data.error });
          }
        };

        worker.addEventListener('message', handler);
        worker.postMessage({
          type: 'judge',
          code,
          judgeMode: meta.judge_mode || 'testcase',
          testCode: meta.test_code || '',
          expectedOutput: meta.expected_output || '',
          match: meta.match || 'exact',
        });
      });
    },
    [],
  );

  useEffect(() => {
    let cancelled = false;

    async function loadData() {
      try {
        const [studentData, mapData] = await Promise.all([
          api.getStudent(1),
          api.getMap(1),
        ]);

        if (cancelled) return;
        setStudent(studentData);

        const currentLevel = requestedLevelId
          ? mapData.find((l) => String(l.id) === requestedLevelId)
          : mapData.find((l) => l.status === 'learn' || l.status === 'practice' || l.status === 'boss');
        const kp = currentLevel?.kp || '循环';

        if (currentLevel) {
          setCurrentLevelId(currentLevel.id);
          if (!isReviewMode) {
            try {
              await api.startPhase(currentLevel.id, 'boss');
            } catch (phaseErr) {
              console.warn('[boss] startPhase 失败（可能已完成）:', phaseErr);
            }
          }
        }

        // 优先取该知识点的 code 类型题；取不到再退回普通 Boss 题
        let questions = await api.getBossQuestions(kp, 5);
        if (cancelled) return;

        const codeQuestions = (questions || []).filter((q) => q.question_type === 'code' && q.code_meta);
        const q = codeQuestions[0] || (questions && questions[0]);

        if (q && q.question_type === 'code' && q.code_meta) {
          // 代码题 Boss：一道大题
          const meta = q.code_meta as CodeMeta;
          setCodeMeta(meta);
          setChoiceQuestions([]);
          setChoiceIndex(0);
          setChoiceCorrectCount(0);
          setChallenge({
            id: `boss-${q.id}`,
            title: q.question || q.question_text || codeChallenge.title,
            description: q.explanation || '',
            initialCode: meta.initial_code || codeChallenge.initialCode,
            solution: meta.reference_solution || codeChallenge.solution,
            hints: q.hints && q.hints.length > 0 ? q.hints : codeChallenge.hints,
            output: meta.expected_output || '',
          });
          setCode(meta.initial_code || codeChallenge.initialCode);
        } else if (q) {
          // 选择题 Boss：取该 kp 的前 3 道题，一次一题按顺序答，正确率 ≥ 2/3 才算通关
          const nonCode = (questions || []).filter((qq) => qq.question_type !== 'code').slice(0, 3);
          const bossQs = nonCode.length > 0 ? nonCode : [q];
          setCodeMeta(null);
          setChoiceQuestions(bossQs);
          setChoiceIndex(0);
          setChoiceCorrectCount(0);
          const firstQ = bossQs[0];
          setChallenge({
            id: `boss-${firstQ.id}`,
            title: firstQ.question_text || firstQ.question || 'Boss 挑战',
            description: `⚔️ Boss 挑战 · 共 ${bossQs.length} 招，答对 ${Math.ceil(bossQs.length * 2 / 3)} 招击败 Boss！`,
            initialCode: '',
            solution: '',
            hints: firstQ.hints || [],
            output: '',
          });
        }
      } catch (err) {
        console.error('Failed to load boss data:', err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadData();
    return () => { cancelled = true; };
  }, [requestedLevelId, isReviewMode]);

  // 击败 Boss + 结算奖励（选择题/代码题共用）
  const winBoss = useCallback(async (feedback: string) => {
    setBossHp(0);
    setChoiceFeedback(feedback);
    setOutput(feedback);
    const realRewards = { exp: 150, gems: 50 };
    // 复习模式不推进关卡进度、不给奖励，只展示"复习完成"
    if (currentLevelId && !isReviewMode) {
      try {
        const completeResult = await api.completePhase(currentLevelId, 'boss');
        if (completeResult && completeResult.xp_earned) realRewards.exp = completeResult.xp_earned;
        if (completeResult && completeResult.gems_earned) realRewards.gems = completeResult.gems_earned;
      } catch (err) {
        console.error('[boss] completePhase(boss) 失败:', err);
      }
    }
    setTimeout(() => {
      setShowVictory(true);
      setRewards(realRewards);
    }, 800);
  }, [currentLevelId, isReviewMode]);

  // Boss 战失败结算（血量归零、显示失败弹窗）
  const failBoss = useCallback((correctCount: number, total: number) => {
    setPlayerHp(0);
    setChoiceFeedback(`💔 Boss 战未通过：答对 ${correctCount}/${total} 招，需答对 ${passCorrectRequired} 招以上。`);
  }, [passCorrectRequired]);

  // 前进到下一题；或者所有题答完 → 结算
  const advanceToNextChoice = useCallback(async (updatedCorrectCount: number) => {
    const nextIndex = choiceIndex + 1;
    if (nextIndex < choiceQuestions.length) {
      // 还有题：切到下一题，清选中、清反馈
      const nextQ = choiceQuestions[nextIndex];
      setChoiceIndex(nextIndex);
      setSelectedOption(null);
      setChoiceFeedback('');
      setChallenge((prev) => ({
        ...prev,
        id: `boss-${nextQ.id}`,
        title: nextQ.question_text || nextQ.question || 'Boss 挑战',
        hints: nextQ.hints || [],
      }));
    } else {
      // 全部答完：正确率 ≥ 2/3 才算击败
      if (updatedCorrectCount >= passCorrectRequired) {
        await winBoss(`🎉 击败 Boss！答对 ${updatedCorrectCount}/${choiceQuestions.length} 招。`);
      } else {
        failBoss(updatedCorrectCount, choiceQuestions.length);
      }
    }
  }, [choiceIndex, choiceQuestions, passCorrectRequired, winBoss, failBoss]);

  // 选择题提交：判断正误、扣血或计正确数，答完最后一题再结算
  const handleSubmitChoice = async () => {
    if (!choiceQuestion || selectedOption === null || isRunning) return;
    setIsRunning(true);
    try {
      const result = await api.submitAnswer(choiceQuestion.id, selectedOption);
      const isLast = choiceIndex >= choiceQuestions.length - 1;
      let newCorrect = choiceCorrectCount;
      if (result.is_correct) {
        newCorrect = choiceCorrectCount + 1;
        setChoiceCorrectCount(newCorrect);
        setChoiceFeedback(`✓ 第 ${choiceIndex + 1}/${choiceQuestions.length} 招答对！Boss HP -${Math.round(bossMaxHp / choiceQuestions.length)}`);
        setBossHp((prev) => Math.max(0, prev - Math.round(bossMaxHp / choiceQuestions.length)));
      } else {
        const correctLetter = String.fromCharCode(65 + Number(result.correct_answer ?? 0));
        setChoiceFeedback(`✗ 答错了。正确答案是 ${correctLetter}。${result.explanation ? '\n\n' + result.explanation : ''}\n\nBoss 反击，你 HP -15`);
        setPlayerHp((prev) => Math.max(0, prev - 15));
      }
      // 短暂展示反馈后自动进入下一题（或结算）
      setTimeout(() => {
        advanceToNextChoice(newCorrect);
      }, isLast ? 1500 : 1200);
    } catch (err) {
      console.error('[boss] submitAnswer 失败:', err);
      setChoiceFeedback('提交失败，请重试');
    } finally {
      setIsRunning(false);
    }
  };

  const handleRunCode = async () => {
    setIsRunning(true);

    if (pyodideLoading) {
      setOutput(`Pyodide 正在加载中 (${pyodideProgress}%)... ${pyodideDetail ? `\n${pyodideDetail}` : ''}`);
      setIsRunning(false);
      return;
    }

    if (!pyodideReady) {
      setOutput('Python 运行时正在初始化中，请稍候...\n如果长时间无法加载，请检查网络连接后刷新页面。');
      setIsRunning(false);
      return;
    }

    setOutput('正在运行代码...');

    try {
      if (codeMeta) {
        // 真实判定：运行 + 测试用例/输出比对，全过才算击败 Boss
        const result = await judgeCodeWithPyodide(code, codeMeta);

        if (result.passed) {
          await winBoss(`✓ 全部测试通过！\n\n${result.output || '(无输出)'}\n\nBoss受到了致命一击！`);
        } else {
          const reason = result.error || '结果不正确';
          setOutput(`✗ 挑战失败\n\n${result.output ? result.output + '\n\n' : ''}${reason}\n\nBoss反击了！你受到了20点伤害。`);
          setPlayerHp((prev) => Math.max(0, prev - 20));
        }
      } else {
        // 无 code_meta 的兜底：仅运行代码，不做真实判定
        const result = await runCodeWithPyodide(code);
        if (result.success && !result.error) {
          setOutput(`✓ 代码运行成功！\n\n${result.output}`);
        } else {
          setOutput(`✗ 代码运行错误\n\n${result.error || result.output || '请检查你的代码逻辑'}`);
        }
      }
    } catch (err) {
      setOutput('✗ 代码运行失败\n\nPyodide 运行时错误。\n\nBoss反击了！你受到了20点伤害。');
      setPlayerHp((prev) => Math.max(0, prev - 20));
    } finally {
      setIsRunning(false);
    }
  };

  const handleReset = () => {
    setCode(challenge.initialCode);
    setOutput('等待运行代码...');
    setBossHp(bossMaxHp);
    setPlayerHp(playerMaxHp);
    setShowHints([false, false, false]);
    setSelectedOption(null);
    setChoiceFeedback('');
    // 选择题 Boss 重置到第一题
    if (choiceQuestions.length > 0) {
      setChoiceIndex(0);
      setChoiceCorrectCount(0);
      const firstQ = choiceQuestions[0];
      setChallenge((prev) => ({
        ...prev,
        id: `boss-${firstQ.id}`,
        title: firstQ.question_text || firstQ.question || 'Boss 挑战',
        hints: firstQ.hints || [],
      }));
    }
  };

  const handleRetryPyodide = () => {
    // Terminate old worker and recreate
    if (workerRef.current) {
      workerRef.current.terminate();
    }
    setPyodideReady(false);
    setPyodideLoading(false);
    setPyodideProgress(0);
    setPyodideDetail('');
    const worker = new Worker(new URL('@/workers/pyodide.worker', import.meta.url));
    worker.onmessage = (e: MessageEvent<PyodideWorkerResult>) => {
      const { type } = e.data;
      if (type === 'status') {
        const msg = e.data as { type: 'status'; message: string; progress?: number; detail?: string };
        if (msg.message === 'ready') {
          setPyodideReady(true);
          setPyodideLoading(false);
          setPyodideProgress(100);
        } else if (msg.message === 'loading') {
          setPyodideLoading(true);
          setPyodideProgress(msg.progress || 0);
          setPyodideDetail(msg.detail || '');
        }
      }
    };
    workerRef.current = worker;
  };

  const toggleHint = (index: number) => {
    setShowHints(prev => {
      const newHints = [...prev];
      newHints[index] = !newHints[index];
      return newHints;
    });
  };

  const handleBack = () => {
    router.back();
  };

  const handleFlee = () => {
    router.push('/');
  };

  const handleContinue = () => {
    router.push('/');
  };

  const headerLevel = student?.level ?? userProgress.level;
  const headerExp = student?.exp ?? userProgress.exp;
  const headerExpToNext = student?.xp_to_next ?? userProgress.expToNext;
  const headerHearts = student?.hearts ?? userProgress.hearts;
  const headerStreak = student?.streak ?? userProgress.streak;
  const headerGems = student?.gems ?? userProgress.gems;

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <p className="text-[var(--text-secondary)]">加载中...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={headerLevel}
        currentExp={headerExp}
        maxExp={headerExpToNext}
        lives={headerHearts}
        streak={headerStreak}
        gems={headerGems}
      />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="pt-16 lg:pl-64 flex min-h-screen">
        <div className="flex-1 p-4 lg:p-8 flex flex-col lg:flex-row gap-6 max-w-[1600px] mx-auto w-full">
          <div className="flex-1 flex flex-col gap-4">
            {isReviewMode && (
              <div className="rounded-xl p-3 bg-gradient-to-r from-[#15A877]/10 to-[#E8463A]/10 border border-[#E8463A]/30 text-sm text-[var(--text-secondary)] flex items-center gap-2">
                <span className="text-lg">🔄</span>
                <span><strong className="text-[var(--text-default)]">Boss 复习模式</strong> · 这一关已通关，重战不影响进度</span>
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
                <div className="flex items-center gap-1 px-3 py-1 rounded-full bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]">
                  <Check className="w-4 h-4" />
                  <span className="text-sm font-medium">练</span>
                </div>
                <div className="w-8 h-0.5 bg-gradient-to-r from-[#E8463A] to-[#FF6B45]" />
                <div className="flex items-center gap-1 px-3 py-1 rounded-full bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white">
                  <span>👹</span>
                  <span className="text-sm font-medium">Boss</span>
                </div>
              </div>

              <div className="w-[88px]" />
            </div>

            <div className="bg-gradient-to-br from-[#1a1a2e] to-[#16213e] rounded-2xl shadow-lg p-6 animate-slide-up">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[#E8463A] to-[#FF6B45] flex items-center justify-center text-3xl animate-float shadow-lg">
                    🐉
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-white flex items-center gap-2">
                      循环守卫
                      <span className="text-sm font-normal text-red-300 bg-red-500/20 px-2 py-0.5 rounded-full">BOSS</span>
                    </h2>
                    <p className="text-sm text-gray-400">击败它来完成本关！</p>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm text-gray-400 mb-1">Boss HP</div>
                  <div className="text-lg font-bold text-red-400">{bossHp}/{bossMaxHp}</div>
                </div>
              </div>

              <div className="w-full h-4 bg-gray-700/50 rounded-full overflow-hidden mb-6">
                <div
                  className="h-full bg-gradient-to-r from-[#E8463A] to-[#FF6B45] rounded-full transition-all duration-500"
                  style={{ width: `${(bossHp / bossMaxHp) * 100}%` }}
                />
              </div>

              <div className="bg-white rounded-xl p-4 mb-4">
                <h3 className="text-lg font-bold text-[var(--text-default)] mb-2 flex items-start gap-2">
                  <span className="text-2xl flex-shrink-0 leading-tight">⚔️</span>
                  <span className="whitespace-pre-wrap break-words flex-1">{challenge.title}</span>
                </h3>
                <p className="text-[var(--text-secondary)] text-sm leading-relaxed whitespace-pre-wrap">
                  {challenge.description}
                </p>
              </div>

              {choiceQuestion ? (
                <div className="mb-4">
                  {/* Boss 战进度徽章 */}
                  <div className="mb-3 flex items-center gap-2 flex-wrap">
                    <span className="px-3 py-1 rounded-full bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white text-xs font-bold">
                      第 {choiceIndex + 1} / {choiceTotal} 招
                    </span>
                    <span className="text-xs text-gray-300">
                      已答对：{choiceCorrectCount} / 目标：{passCorrectRequired} 招
                    </span>
                  </div>

                  {/* 选项按钮 */}
                  <div className="space-y-3 mb-4">
                    {choiceQuestion.options.map((opt, idx) => {
                      const isSelected = selectedOption === idx;
                      return (
                        <button
                          key={idx}
                          onClick={() => setSelectedOption(idx)}
                          disabled={bossHp <= 0 || playerHp <= 0}
                          className={`w-full p-4 rounded-xl border-2 text-left transition-all duration-200 flex items-center gap-3 disabled:opacity-50
                            ${isSelected
                              ? 'border-[#FEA900] bg-[#FEA900]/15 text-white'
                              : 'border-white/20 bg-white/5 text-white hover:border-[#FEA900]/50 hover:bg-white/10'
                            }`}
                        >
                          <span
                            className={`w-8 h-8 rounded-full border-2 flex items-center justify-center font-bold text-sm flex-shrink-0
                              ${isSelected
                                ? 'border-[#FEA900] bg-[#FEA900] text-black'
                                : 'border-white/40 text-white/60'
                              }`}
                          >
                            {String.fromCharCode(65 + idx)}
                          </span>
                          <span className="flex-1 text-sm md:text-base whitespace-pre-wrap">{opt}</span>
                          {isSelected && <Check className="w-5 h-5 text-[#FEA900] flex-shrink-0" />}
                        </button>
                      );
                    })}
                  </div>

                  {/* 反馈区 */}
                  {choiceFeedback && (
                    <div className={`p-4 rounded-xl mb-4 text-sm whitespace-pre-wrap
                      ${choiceFeedback.startsWith('✓')
                        ? 'bg-[#15A877]/20 text-[#15A877] border border-[#15A877]/30'
                        : 'bg-[#E8463A]/20 text-[#FF9A8A] border border-[#E8463A]/30'
                      }`}>
                      {choiceFeedback}
                    </div>
                  )}

                  {/* 提示按钮（可选，若有 hints） */}
                  {choiceQuestion.hints && choiceQuestion.hints.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-3">
                      {choiceQuestion.hints.map((hint, idx) => (
                        <button
                          key={idx}
                          onClick={() => toggleHint(idx)}
                          className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
                            ${showHints[idx]
                              ? 'bg-[#FEA900] text-black'
                              : 'bg-white/10 text-white/80 hover:bg-white/20'
                            }`}
                        >
                          <Lightbulb className="w-3.5 h-3.5" />
                          提示{idx + 1}
                        </button>
                      ))}
                    </div>
                  )}
                  {choiceQuestion.hints && showHints.some((h) => h) && (
                    <div className="p-3 bg-[#FEA900]/10 border border-[#FEA900]/20 rounded-xl mb-2">
                      {choiceQuestion.hints.map((hint, idx) =>
                        showHints[idx] ? (
                          <p key={idx} className="text-sm text-[#FEA900] mb-1 last:mb-0">💡 {hint}</p>
                        ) : null,
                      )}
                    </div>
                  )}
                </div>
              ) : (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
                {/* Monaco Editor */}
                <div className="bg-[#1e1e1e] rounded-xl overflow-hidden">
                  <div className="flex items-center justify-between px-4 py-2 bg-[#2d2d2d] border-b border-[#3d3d3d]">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full bg-[#FF5F56]" />
                      <div className="w-3 h-3 rounded-full bg-[#FFBD2E]" />
                      <div className="w-3 h-3 rounded-full bg-[#27C93F]" />
                    </div>
                    <div className="flex items-center gap-2">
                      {!pyodideReady && (
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-yellow-400 animate-pulse">
                            {pyodideLoading
                              ? `Python 加载中 ${pyodideProgress}%...`
                              : '初始化中...'}
                          </span>
                          {pyodideLoading && (
                            <button
                              onClick={handleRetryPyodide}
                              className="text-xs text-blue-400 hover:text-blue-300 underline"
                            >
                              重试
                            </button>
                          )}
                        </div>
                      )}
                      <span className="text-xs text-gray-400 font-mono">main.py</span>
                    </div>
                    <div className="w-14" />
                  </div>

                  <div className="h-[300px]">
                    <MonacoEditor
                      height="100%"
                      defaultLanguage="python"
                      theme="vs-dark"
                      value={code}
                      onChange={(value) => setCode(value || '')}
                      options={{
                        minimap: { enabled: false },
                        fontSize: 14,
                        lineNumbers: 'on',
                        scrollBeyondLastLine: false,
                        automaticLayout: true,
                        tabSize: 4,
                        insertSpaces: true,
                        wordWrap: 'on',
                        padding: { top: 12, bottom: 12 },
                        renderLineHighlight: 'line',
                        cursorBlinking: 'smooth',
                        smoothScrolling: true,
                        contextmenu: true,
                        quickSuggestions: true,
                        suggestOnTriggerCharacters: true,
                      }}
                      loading={
                        <div className="flex items-center justify-center h-full text-gray-400">
                          <div className="flex flex-col items-center gap-3">
                            <div className="w-8 h-8 border-2 border-gray-500 border-t-transparent rounded-full animate-spin" />
                            <span className="text-sm">加载编辑器中...</span>
                          </div>
                        </div>
                      }
                    />
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 bg-[#2d2d2d] border-t border-[#3d3d3d]">
                    <div className="flex gap-2">
                      {challenge.hints.map((hint, index) => (
                        <button
                          key={index}
                          onClick={() => toggleHint(index)}
                          className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium transition-all
                            ${showHints[index]
                              ? 'bg-[#FEA900] text-black'
                              : 'bg-[#3d3d3d] text-gray-300 hover:bg-[#4d4d4d]'
                            }`}
                        >
                          <Lightbulb className="w-3.5 h-3.5" />
                          提示{index + 1}
                        </button>
                      ))}
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={handleReset}
                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-[#3d3d3d] text-gray-300 hover:bg-[#4d4d4d] transition-all"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                        重置
                      </button>
                      <button
                        onClick={handleRunCode}
                        disabled={isRunning || playerHp <= 0 || !pyodideReady}
                        className="flex items-center gap-1 px-4 py-1.5 rounded-lg text-xs font-medium bg-[#15A877] text-white hover:bg-[#15A877]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg shadow-green-500/20"
                      >
                        <Play className="w-3.5 h-3.5" fill="currentColor" />
                        {!pyodideReady ? '加载中...' : '运行代码'}
                      </button>
                    </div>
                  </div>

                  {showHints.some(h => h) && (
                    <div className="px-4 py-3 bg-[#FEA900]/10 border-t border-[#FEA900]/20">
                      {challenge.hints.map((hint, index) => (
                        showHints[index] && (
                          <p key={index} className="text-sm text-[#FEA900] mb-1 last:mb-0">
                            💡 {hint}
                          </p>
                        )
                      ))}
                    </div>
                  )}
                </div>

                {/* Terminal Output */}
                <div className="bg-black rounded-xl overflow-hidden flex flex-col">
                  <div className="flex items-center justify-between px-4 py-2 bg-[#1a1a1a] border-b border-[#333]">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full bg-[#FF5F56]" />
                      <div className="w-3 h-3 rounded-full bg-[#FFBD2E]" />
                      <div className="w-3 h-3 rounded-full bg-[#27C93F]" />
                    </div>
                    <span className="text-xs text-gray-400 font-mono">终端输出</span>
                    <div className="w-14" />
                  </div>
                  <div className="flex-1 p-4 font-mono text-sm overflow-y-auto scrollbar-thin min-h-[300px]">
                    <pre className={`whitespace-pre-wrap leading-relaxed ${
                      output.includes('✓') ? 'text-[#15A877]' :
                      output.includes('✗') ? 'text-[#E8463A]' :
                      output.includes('...') ? 'text-gray-500' : 'text-gray-300'
                    }`}>
                      {isRunning ? (
                        <span className="animate-pulse">{output}</span>
                      ) : output}
                    </pre>
                  </div>
                </div>
              </div>
              )}

              <div className="bg-white/5 rounded-xl p-4">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xl">🧙</span>
                    <span className="text-white font-semibold">你的HP</span>
                  </div>
                  <span className="text-green-400 font-bold">{playerHp}/{playerMaxHp}</span>
                </div>
                <div className="w-full h-3 bg-gray-700/50 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#15A877] to-[#00B983] rounded-full transition-all duration-500"
                    style={{ width: `${(playerHp / playerMaxHp) * 100}%` }}
                  />
                </div>
              </div>
            </div>

            <div className="flex gap-4 mt-auto">
              <button
                onClick={handleFlee}
                className="flex-1 py-4 rounded-xl border-2 border-white/20 bg-white/10 text-white font-semibold hover:bg-white/20 transition-all duration-200"
              >
                🏃 逃跑
              </button>
              <button
                onClick={choiceQuestion ? handleSubmitChoice : handleRunCode}
                disabled={
                  isRunning ||
                  playerHp <= 0 ||
                  bossHp <= 0 ||
                  (choiceQuestion ? selectedOption === null : !pyodideReady)
                }
                className="flex-1 py-4 rounded-xl bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white font-semibold hover:opacity-90 active:opacity-80 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg shadow-red-500/30 flex items-center justify-center gap-2"
              >
                <span>⚔️</span>
                {choiceQuestion
                  ? (selectedOption === null ? '请选择答案' : isRunning ? '判定中...' : '攻击！(提交答案)')
                  : (!pyodideReady ? 'Python 加载中...' : isRunning ? '攻击中...' : '攻击！(运行代码)')}
              </button>
            </div>
          </div>

          <div className="w-full lg:w-80 xl:w-96 flex-shrink-0">
            <div className="sticky top-20 h-[calc(100vh-6rem)]">
              <AIChatBox />
            </div>
          </div>
        </div>
      </div>

      {showVictory && (
        <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4 animate-fade-in">
          <div className="bg-white rounded-3xl p-8 max-w-md w-full text-center animate-bounce-in shadow-2xl">
            <div className="text-7xl mb-4 animate-float">🎉</div>
            <h2 className="text-3xl font-bold text-[var(--text-default)] mb-2">Boss已击败！</h2>
            <p className="text-[var(--text-secondary)] mb-6">恭喜你通过了循环基础关卡！</p>

            <div className="flex justify-center gap-6 mb-8">
              <div className="text-center">
                <div className="w-16 h-16 rounded-2xl bg-[#4B3FE3]/10 flex items-center justify-center mb-2 mx-auto">
                  <span className="text-3xl">⭐</span>
                </div>
                <div className="text-2xl font-bold text-[#4B3FE3]">+{rewards.exp}</div>
                <div className="text-sm text-[var(--text-tertiary)]">经验值</div>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 rounded-2xl bg-[#3F85FF]/10 flex items-center justify-center mb-2 mx-auto">
                  <span className="text-3xl">💎</span>
                </div>
                <div className="text-2xl font-bold text-[#3F85FF]">+{rewards.gems}</div>
                <div className="text-sm text-[var(--text-tertiary)]">宝石</div>
              </div>
            </div>

            <button
              onClick={handleContinue}
              className="w-full py-4 rounded-xl bg-gradient-to-r from-[#4B3FE3] to-[#6A6FFF] text-white font-semibold hover:opacity-90 transition-all shadow-lg"
            >
              继续冒险 →
            </button>
          </div>
        </div>
      )}

      {playerHp <= 0 && !showVictory && (
        <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl p-8 max-w-md w-full text-center animate-bounce-in shadow-2xl">
            <div className="text-7xl mb-4">💔</div>
            <h2 className="text-3xl font-bold text-[var(--text-default)] mb-2">挑战失败</h2>
            <p className="text-[var(--text-secondary)] mb-6">不要气馁，再试一次吧！</p>

            <div className="flex gap-4">
              <button
                onClick={handleFlee}
                className="flex-1 py-4 rounded-xl border-2 border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-semibold hover:bg-[var(--bg-base-secondary)] transition-all"
              >
                返回地图
              </button>
              <button
                onClick={() => router.push('/level/practice')}
                className="flex-1 py-4 rounded-xl border-2 border-[var(--bg-brand)] text-[var(--text-brand)] font-semibold hover:bg-[var(--bg-brand)]/5 transition-all"
              >
                回去练习
              </button>
              <button
                onClick={() => {
                  handleReset();
                }}
                className="flex-1 py-4 rounded-xl bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white font-semibold hover:opacity-90 transition-all"
              >
                再试一次
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
