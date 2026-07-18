'use client';

import { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import AIChatBox from '@/components/AIChatBox';
import { currentLevel, learningContent, userProgress } from '@/lib/data';
import { api, StudentData } from '@/lib/api';
import { ArrowLeft, Check, Volume2, Copy, Lock, ChevronRight, BookOpen, Swords, Trophy as TrophyIcon } from '@/components/Icons';

const PYTHON_KEYWORDS = ['for', 'in', 'while', 'if', 'else', 'elif', 'break', 'continue', 'def', 'return', 'import', 'from', 'as', 'True', 'False', 'None', 'and', 'or', 'not', 'print'];

const highlightCode = (code: string) => {
  const lines = code.split('\n');
  return lines.map((line, lineIndex) => {
    let result = line;
    result = result.replace(/(#[^\n]*)/g, '<span style="color: #6A9955;">$1</span>');
    result = result.replace(/("[^"]*"|'[^']*')/g, '<span style="color: #CE9178;">$1</span>');
    result = result.replace(/\b(range|print|len|str|int|float|list|dict|tuple|set|bool|type|input|append|pop|remove|insert|sort|reverse|keys|values|items|upper|lower|strip|split|join|replace|startswith|endswith|format|f)\b/g, '<span style="color: #DCDCAA;">$1</span>');
    PYTHON_KEYWORDS.forEach((keyword) => {
      const regex = new RegExp(`\\b(${keyword})\\b(?![^<]*>)`, 'g');
      result = result.replace(regex, '<span style="color: #C586C0;">$1</span>');
    });
    return (
      <div key={lineIndex} className="whitespace-pre">
        <span dangerouslySetInnerHTML={{ __html: result || ' ' }} />
      </div>
    );
  });
};

type StageType = 'learn' | 'practice' | 'boss';

interface StageConfig {
  id: StageType;
  label: string;
  icon: React.ReactNode;
}

const stages: StageConfig[] = [
  { id: 'learn', label: '学', icon: <BookOpen className="w-4 h-4" /> },
  { id: 'practice', label: '练', icon: <Swords className="w-4 h-4" /> },
  { id: 'boss', label: 'Boss战', icon: <TrophyIcon className="w-4 h-4" /> },
];

interface SectionData {
  title: string;
  content: string;
  codeExample: string | null;
}

export default function LearnPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center"><div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" /></div>}>
      <LearnPageInner />
    </Suspense>
  );
}

function LearnPageInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const requestedLevelId = searchParams.get('level');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [checkedObjectives, setCheckedObjectives] = useState<number[]>([]);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const [mounted, setMounted] = useState(false);
  const [loading, setLoading] = useState(true);
  const [apiStudent, setApiStudent] = useState<StudentData | null>(null);
  const [apiLevel, setApiLevel] = useState<typeof currentLevel | null>(null);
  const [apiSections, setApiSections] = useState<SectionData[] | null>(null);
  const [apiVideos, setApiVideos] = useState<Array<{ id: number; title: string; url: string; duration: string; author: string }>>([]);
  const [currentLevelId, setCurrentLevelId] = useState<number | null>(null);
  const [isReviewMode, setIsReviewMode] = useState(false);  // 复习模式（关卡已通关再点进来）

  useEffect(() => {
    setMounted(true);
  }, []);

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
          // 已完成的关卡再进来 → 复习模式（不再自动 enter）
          const inReview = targetLevel.status === 'completed';
          setIsReviewMode(inReview);
          if (!inReview) {
            try {
              await api.enterLevel(targetLevel.id);
            } catch (enterErr) {
              console.warn('[learn] enterLevel 失败（可能已存在进度）:', enterErr);
            }
          }

          const levelDetail = await api.getLevelDetail(targetLevel.id);

          setApiLevel({
            id: levelDetail.level.id,
            title: levelDetail.level.name,
            subtitle: levelDetail.level.subtitle,
            description: levelDetail.level.description,
            progress: 35,
            objectives: currentLevel.objectives,
            keyPoints: currentLevel.keyPoints,
          });

          setApiVideos(levelDetail.videos || []);

          let sections: SectionData[] = [];

          if (levelDetail.lesson.sections) {
            const raw = levelDetail.lesson.sections;
            if (Array.isArray(raw)) {
              sections = (raw as Array<Record<string, string>>).map((s) => ({
                title: s.title || '',
                content: s.content || '',
                codeExample: s.codeExample || s.code_example || null,
              }));
            } else if (typeof raw === 'string') {
              try {
                const parsed = JSON.parse(raw);
                if (Array.isArray(parsed) && parsed.length > 0) {
                  sections = parsed.map((s: Record<string, string>) => ({
                    title: s.title || '',
                    content: s.content || '',
                    codeExample: s.codeExample || s.code_example || null,
                  }));
                }
              } catch { /* ignore parse error */ }
            }
          }

          // Fallback: use lesson content + code_example if no sections parsed
          if (sections.length === 0 && levelDetail.lesson.content) {
            sections = [
              {
                title: levelDetail.lesson.title || levelDetail.level.name,
                content: levelDetail.lesson.content || '',
                codeExample: levelDetail.lesson.code_example || null,
              },
            ];
          }

          setApiSections(sections);

          // Derive keyPoints from lesson sections (first 3) + derive objectives from description
          const derivedKeyPoints = sections.slice(0, 3).map((s) => ({
            title: s.title,
            content: s.content?.slice(0, 80) + '…' || '',
          }));
          const objectives = sections.map((s) => s.title);

          setApiLevel((prev) => {
            if (!prev) return null;
            return {
              ...prev,
              keyPoints: derivedKeyPoints.length > 0 ? derivedKeyPoints : currentLevel.keyPoints,
              objectives: objectives.length > 0 ? objectives : currentLevel.objectives,
            };
          });
        }
      } catch (err) {
        console.error('获取关卡数据失败，使用静态数据:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [requestedLevelId]);

  const handleBack = () => {
    router.push('/');
  };

  const handleStageClick = (stage: StageType) => {
    if (stage === 'practice') {
      router.push('/level/practice');
    }
  };

  const toggleObjective = (index: number) => {
    setCheckedObjectives((prev) =>
      prev.includes(index) ? prev.filter((i) => i !== index) : [...prev, index]
    );
  };

  const copyCode = async (code: string, index: number) => {
    try {
      await navigator.clipboard.writeText(code);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch (err) {
      console.error('复制失败:', err);
    }
  };

  const handlePrevSection = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleComplete = async () => {
    if (currentLevelId) {
      try {
        await api.completePhase(currentLevelId, 'learn');
      } catch (err) {
        console.error('[learn] completePhase(learn) 失败:', err);
      }
    }
    router.push('/level/practice');
  };

  const displayLevel = apiLevel || currentLevel;
  const displaySections = apiSections || learningContent.sections;
  const displayStudent = apiStudent || {
    level: userProgress.level,
    exp: userProgress.exp,
    xp_to_next: userProgress.expToNext,
    hearts: userProgress.hearts,
    streak: userProgress.streak,
    gems: userProgress.gems,
  } as StudentData & { xp_to_next: number };

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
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

      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeItem="learn"
      />

      <div className="pt-16 lg:pl-64">
        <main className={`transition-all duration-500 ${mounted ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'}`}>
          <div className="bg-white border-b border-[var(--border-neutral-l1)] px-4 py-4 md:px-8">
            <div className="max-w-6xl mx-auto">
              <div className="flex items-center justify-between mb-4">
                <button
                  onClick={handleBack}
                  className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
                >
                  <ArrowLeft className="w-5 h-5" />
                  <span className="text-sm font-medium">返回地图</span>
                </button>
                <span className="px-3 py-1.5 bg-[var(--bg-brand)] text-white text-sm font-semibold rounded-full flex items-center gap-1.5">
                  <BookOpen className="w-4 h-4" />
                  学
                </span>
              </div>

              {isReviewMode && (
                <div className="mb-6 rounded-2xl p-4 md:p-5 bg-gradient-to-r from-[#15A877]/8 to-[#3F85FF]/8 border-2 border-[#15A877]/30 animate-slide-up">
                  <div className="flex flex-col md:flex-row md:items-center gap-3">
                    <div className="text-3xl">✅</div>
                    <div className="flex-1">
                      <div className="font-bold text-[var(--text-default)] text-sm md:text-base mb-0.5">
                        这一关你已经通关啦 · 复习模式
                      </div>
                      <div className="text-xs text-[var(--text-tertiary)]">
                        重新做题不影响你的进度，纯练习巩固知识点
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => router.push(`/level/practice?level=${currentLevelId}&review=1`)}
                        className="px-4 py-2 rounded-xl bg-[#3F85FF] text-white text-sm font-semibold hover:opacity-90 transition-all whitespace-nowrap"
                      >
                        🔄 再练一次
                      </button>
                      <button
                        onClick={() => router.push(`/level/boss?level=${currentLevelId}&review=1`)}
                        className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#E8463A] to-[#FF6B45] text-white text-sm font-semibold hover:opacity-90 transition-all whitespace-nowrap"
                      >
                        ⚔️ 再战 Boss
                      </button>
                    </div>
                  </div>
                </div>
              )}

              <div className="mb-6">
                <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-1">
                  {displayLevel.title}
                </h1>
                <p className="text-[var(--text-secondary)] text-base mb-4">
                  {displayLevel.subtitle}
                </p>
                <div className="flex items-center gap-3">
                  <div className="flex-1 h-2.5 bg-[var(--bg-base-tertiary)] rounded-full overflow-hidden max-w-xs">
                    <div
                      className="h-full bg-[var(--bg-brand)] rounded-full transition-all duration-700"
                      style={{ width: `${displayLevel.progress}%` }}
                    />
                  </div>
                  <span className="text-sm font-semibold text-[var(--text-brand)]">
                    {displayLevel.progress}%
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                {stages.map((stage, index) => {
                  const isActive = stage.id === 'learn';
                  const isLocked = stage.id === 'boss';

                  return (
                    <div key={stage.id} className="flex items-center">
                      <button
                        onClick={() => !isLocked && handleStageClick(stage.id)}
                        disabled={isLocked}
                        className={`flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium transition-all duration-200
                          ${isActive
                            ? 'bg-[var(--bg-brand)] text-white shadow-[var(--shadow-brand)]'
                            : isLocked
                            ? 'bg-[var(--bg-base-tertiary)] text-[var(--text-disabled)] cursor-not-allowed'
                            : 'bg-[var(--bg-base-secondary)] text-[var(--text-secondary)] hover:bg-[var(--brand-100)] hover:text-[var(--text-brand)]'
                          }
                        `}
                      >
                        {isLocked ? <Lock className="w-4 h-4" /> : stage.icon}
                        {stage.label}
                      </button>
                      {index < stages.length - 1 && (
                        <ChevronRight className={`w-5 h-5 mx-1 ${isLocked ? 'text-[var(--text-disabled)]' : 'text-[var(--text-tertiary)]'}`} />
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="px-4 py-6 md:px-8 pb-[420px]">
            <div className="max-w-6xl mx-auto">
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 space-y-6">
                  {displaySections.map((section, index) => (
                    <div
                      key={index}
                      className="bg-white rounded-2xl shadow-[var(--shadow-sm)] overflow-hidden animate-slide-up"
                      style={{ animationDelay: `${index * 100}ms` }}
                    >
                      <div className="p-5 md:p-6">
                        <h3 className="text-lg font-bold text-[var(--text-default)] mb-2">
                          {section.title}
                        </h3>
                        <p className="text-[var(--text-secondary)] leading-relaxed mb-4">
                          {section.content}
                        </p>

                        {section.codeExample && (
                          <div className="relative rounded-xl overflow-hidden" style={{ backgroundColor: '#1e1e1e' }}>
                            <div className="flex items-center justify-between px-4 py-2.5 border-b border-white/10">
                              <span className="text-xs text-gray-400 font-mono">Python</span>
                              <div className="flex items-center gap-2">
                                <button
                                  className="p-1.5 rounded-lg hover:bg-white/10 transition-colors text-gray-400 hover:text-white"
                                  aria-label="语音播放"
                                >
                                  <Volume2 className="w-4 h-4" />
                                </button>
                                <button
                                  onClick={() => copyCode(section.codeExample!, index)}
                                  className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg hover:bg-white/10 transition-colors text-gray-400 hover:text-white text-xs"
                                >
                                  {copiedIndex === index ? (
                                    <>
                                      <Check className="w-4 h-4 text-green-400" />
                                      <span className="text-green-400">已复制</span>
                                    </>
                                  ) : (
                                    <>
                                      <Copy className="w-4 h-4" />
                                      <span>复制</span>
                                    </>
                                  )}
                                </button>
                              </div>
                            </div>
                            <div className="p-4 font-mono text-sm overflow-x-auto scrollbar-thin" style={{ color: '#d4d4d4' }}>
                              {highlightCode(section.codeExample)}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}

                  {/* 推荐视频卡片区块 */}
                  {apiVideos.length > 0 && (
                    <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 animate-slide-up">
                      <h3 className="text-lg md:text-xl font-bold text-[var(--text-default)] mb-4 flex items-center gap-2">
                        <span className="text-2xl">🎥</span>
                        推荐视频
                        <span className="text-xs font-normal text-[var(--text-tertiary)] ml-2">配合视频加深理解</span>
                      </h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {apiVideos.slice(0, 6).map((v) => (
                          <a
                            key={v.id}
                            href={v.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="group flex items-start gap-3 p-3 rounded-xl border border-[var(--border-neutral-l1)] hover:border-[var(--bg-brand)]/40 hover:shadow-md transition-all"
                          >
                            <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-[#FB7299] to-[#FF9CB0] flex items-center justify-center flex-shrink-0 text-white text-xl">
                              📺
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-semibold text-[var(--text-default)] group-hover:text-[var(--text-brand)] transition-colors line-clamp-2 leading-snug">
                                {v.title}
                              </p>
                              <div className="mt-1 flex items-center gap-2 text-xs text-[var(--text-tertiary)]">
                                {v.author && <span className="truncate max-w-[100px]">👤 {v.author}</span>}
                                {v.duration && <span>⏱ {v.duration}</span>}
                                <span className="text-[#FB7299] font-medium">B 站</span>
                              </div>
                            </div>
                          </a>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <div className="lg:col-span-1">
                  <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-5 md:p-6 sticky top-20 animate-slide-up" style={{ animationDelay: '300ms' }}>
                    <h3 className="text-lg font-bold text-[var(--text-default)] mb-4 flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-[var(--bg-brand-popup)] flex items-center justify-center">
                        <Check className="w-4 h-4 text-[var(--text-brand)]" />
                      </div>
                      本节要点
                    </h3>

                    <div className="space-y-4 mb-6">
                      {displayLevel.keyPoints.map((point, index) => (
                        <div
                          key={index}
                          className="p-3 rounded-xl bg-[var(--bg-base-secondary)] border-l-4 border-[var(--bg-brand)]"
                        >
                          <h4 className="font-semibold text-[var(--text-default)] text-sm mb-1">
                            {point.title}
                          </h4>
                          <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                            {point.content}
                          </p>
                        </div>
                      ))}
                    </div>

                    <h4 className="text-sm font-bold text-[var(--text-default)] mb-3">学习目标</h4>
                    <div className="space-y-2">
                      {displayLevel.objectives.map((objective, index) => {
                        const isChecked = checkedObjectives.includes(index);
                        return (
                          <button
                            key={index}
                            onClick={() => toggleObjective(index)}
                            className="w-full flex items-start gap-3 p-3 rounded-xl hover:bg-[var(--bg-base-secondary)] transition-colors text-left group"
                          >
                            <div
                              className={`w-5 h-5 rounded-md border-2 flex items-center justify-center flex-shrink-0 mt-0.5 transition-all duration-200
                                ${isChecked
                                  ? 'bg-[var(--bg-brand)] border-[var(--bg-brand)]'
                                  : 'border-[var(--border-neutral-l2)] group-hover:border-[var(--bg-brand)]'
                                }
                              `}
                            >
                              {isChecked && <Check className="w-3.5 h-3.5 text-white" />}
                            </div>
                            <span className={`text-sm leading-relaxed transition-colors ${isChecked ? 'text-[var(--text-tertiary)] line-through' : 'text-[var(--text-secondary)]'}`}>
                              {objective}
                            </span>
                          </button>
                        );
                      })}
                    </div>

                    <div className="mt-4 p-3 rounded-xl bg-[var(--brand-50)] border border-[var(--brand-100)]">
                      <p className="text-xs text-[var(--text-brand)]">
                        💡 完成学习后勾选所有目标，即可进入练习阶段
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>

      <div className="fixed bottom-0 left-0 right-0 lg:pl-64 z-30">
        <div className="max-w-6xl mx-auto px-4 mb-4">
          <div className="h-60">
            <AIChatBox
              welcomeMessage="有问题随时问我！关于循环的任何概念都可以哦～"
              placeholder="有问题？问问AI辅导员..."
            />
          </div>
        </div>
        <div className="bg-white border-t border-[var(--border-neutral-l1)] px-4 py-4">
          <div className="max-w-6xl mx-auto flex items-center justify-between">
            <button
              onClick={handlePrevSection}
              className="px-6 py-3 rounded-xl border border-[var(--border-neutral-l2)] text-[var(--text-secondary)] font-medium hover:bg-[var(--bg-base-secondary)] transition-colors"
            >
              上一节
            </button>
            <button
              onClick={handleComplete}
              className="px-8 py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] active:bg-[var(--bg-brand-active)] transition-all duration-200 shadow-[var(--shadow-brand)] flex items-center gap-2"
            >
              标记完成，进入练习
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}