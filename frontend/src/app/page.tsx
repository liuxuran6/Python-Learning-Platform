'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import AIChatBox from '@/components/AIChatBox';
import { ChevronRight, Lock, Star, Play, BookOpen, Swords, Trophy } from '@/components/Icons';
import { levelNodes as fallbackNodes, userProgress as fallbackProgress, LevelNode } from '@/lib/data';
import { api, StudentData, MapLevelData } from '@/lib/api';

const STAGE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  learn: BookOpen,
  practice: Play,
  boss: Swords,
  completed: Trophy,
  locked: Lock,
};

const COLORS = ['#E8463A', '#FEA900', '#15A877', '#3F85FF', '#4B3FE3', '#E8463A', '#FEA900', '#15A877', '#3F85FF', '#4B3FE3'];

// 根据关卡总数动态计算蛇形布局坐标（百分比）。
// 每行放 nPerRow 个节点，行间蛇形转向，行内均匀间隔，四周留 margin。
function computeSnakeLayout(total: number, nPerRow = 6): Array<{ x: number; y: number }> {
  if (total === 0) return [];
  const marginX = 8;    // 左右边距 %
  const marginY = 14;   // 上下边距 %
  const rows = Math.max(1, Math.ceil(total / nPerRow));
  const colGap = rows === 1
    ? (100 - 2 * marginX) / Math.max(1, total - 1)
    : (100 - 2 * marginX) / Math.max(1, nPerRow - 1);
  const rowGap = rows === 1 ? 0 : (100 - 2 * marginY) / Math.max(1, rows - 1);

  const positions: Array<{ x: number; y: number }> = [];
  for (let i = 0; i < total; i++) {
    const row = Math.floor(i / nPerRow);
    const colInRow = i % nPerRow;
    // 偶数行左→右，奇数行右→左（蛇形）
    const effectiveCol = row % 2 === 0 ? colInRow : (nPerRow - 1 - colInRow);
    const x = marginX + effectiveCol * colGap;
    const y = marginY + row * rowGap;
    positions.push({ x, y });
  }
  return positions;
}

function mapLevelToNode(level: MapLevelData, index: number, layout: Array<{ x: number; y: number }>): LevelNode {
  const pos = layout[index] || { x: 50, y: 50 };
  return {
    id: level.id,
    title: level.name,
    subtitle: level.subtitle || '',
    emoji: level.emoji,
    status: level.status as LevelNode['status'],
    type: level.is_boss_level ? 'boss' : (level.status === 'learn' ? 'learn' : 'practice'),
    x: pos.x,
    y: pos.y,
    isHidden: level.is_hidden ?? false,
  };
}

export default function HomePage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [levelNodes, setLevelNodes] = useState<LevelNode[]>([]);
  const [loading, setLoading] = useState(true);
  const [needsDiagnostic, setNeedsDiagnostic] = useState(false);
  const [weeklyDue, setWeeklyDue] = useState(false);
  const [weeklyMessage, setWeeklyMessage] = useState('');

  const todayGoal = {
    text: '完成3个练习',
    current: 1,
    total: 3,
  };

  useEffect(() => {
    async function loadData() {
      try {
        const [studentData, mapData, profileData, weeklyStatus] = await Promise.all([
          api.getStudent(1),
          api.getMap(1),
          api.getProfile(1).catch(() => ({ has_profile: false })),
          api.getWeeklyStatus(1).catch(() => ({ due: false, message: '' })),
        ]);
        setStudent(studentData);
        setNeedsDiagnostic(!profileData?.has_profile);
        setWeeklyDue(!!weeklyStatus?.due);
        setWeeklyMessage((weeklyStatus as { message?: string })?.message || '');
        const layout = computeSnakeLayout(mapData.length);
        setLevelNodes(mapData.map((level, i) => mapLevelToNode(level, i, layout)));
      } catch (err) {
        console.error('Failed to load data:', err);
        setLevelNodes(fallbackNodes);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  // 刷新地图数据（诊断完成后从 /diagnostic 跳回时用到）
  const refreshMap = async () => {
    try {
      const [profileData, mapData] = await Promise.all([
        api.getProfile(1).catch(() => ({ has_profile: false })),
        api.getMap(1),
      ]);
      setNeedsDiagnostic(!profileData?.has_profile);
      const layout = computeSnakeLayout(mapData.length);
      setLevelNodes(mapData.map((level, i) => mapLevelToNode(level, i, layout)));
    } catch { /* use current state */ }
  };

  // 首次渲染后调用一次，确保诊断完成后状态同步
  useEffect(() => {
    refreshMap();
  }, []);

  const userProgress = student ? {
    level: student.level,
    exp: student.xp,
    expToNext: student.xp_to_next,
    hearts: student.hearts,
    maxHearts: student.max_hearts,
    streak: student.streak,
    gems: student.gems,
  } : fallbackProgress;

  const completedCount = levelNodes.filter(n => n.status === 'completed').length;
  const currentLevel = levelNodes.find(n => n.status === 'learn' || n.status === 'practice' || n.status === 'boss');

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-[var(--text-secondary)]">加载中...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={userProgress.level}
        currentExp={userProgress.exp}
        maxExp={userProgress.expToNext}
        lives={userProgress.hearts}
        streak={userProgress.streak}
        gems={userProgress.gems}
      />

      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeItem="learn"
        studentName={student?.nickname}
        studentLevel={student?.level}
      />

      <div className="lg:pl-64 pt-16">
        <div className="p-4 md:p-6 lg:p-8 max-w-6xl mx-auto">
          {/* AI 智能体天团 */}
          <div className="mb-6 bg-white rounded-2xl shadow-[var(--shadow-sm)] p-4 md:p-5 animate-slide-up">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-lg">🤝</span>
              <h3 className="text-sm md:text-base font-semibold text-[var(--text-default)]">
                AI 智能体天团 · <span className="text-[var(--text-tertiary)] font-normal">6 个 AI 分工协作为你个性化学习</span>
              </h3>
            </div>
            <div className="grid grid-cols-3 md:grid-cols-6 gap-2 md:gap-3">
              {[
                { emoji: '👨‍🏫', name: '辅导员', color: '#4B3FE3', desc: '前台跟你对话，理解你的需求，调度其他 AI' },
                { emoji: '🧠', name: '画像官', color: '#E8463A', desc: '通过诊断和答题描绘你的学习画像' },
                { emoji: '🗺️', name: '规划师', color: '#3F85FF', desc: '基于知识图谱和你的画像规划学习路径' },
                { emoji: '📝', name: '出题官', color: '#FEA900', desc: '按知识点和难度出题、判题、写解析' },
                { emoji: '📚', name: '推荐官', color: '#15A877', desc: '按你的学习风格推荐 B 站视频和资源' },
                { emoji: '🎮', name: '主持人', color: '#6A6FFF', desc: '管理关卡进度、判断通关、解锁下一关' },
              ].map((a) => (
                <div
                  key={a.name}
                  title={a.desc}
                  className="flex flex-col items-center p-2 rounded-xl hover:bg-[var(--bg-base-secondary)] transition-colors cursor-help"
                >
                  <div
                    className="w-11 h-11 md:w-12 md:h-12 rounded-full flex items-center justify-center text-2xl md:text-2xl shadow-sm mb-1"
                    style={{ backgroundColor: `${a.color}15` }}
                  >
                    {a.emoji}
                  </div>
                  <div className="text-xs font-medium text-[var(--text-default)]">{a.name}</div>
                </div>
              ))}
            </div>
          </div>

          {needsDiagnostic && (
            <div className="mb-6 bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] rounded-2xl p-5 md:p-6 text-white shadow-[var(--shadow-brand)] animate-slide-up flex flex-col md:flex-row items-start md:items-center gap-4">
              <div className="text-4xl">🎯</div>
              <div className="flex-1">
                <h2 className="text-lg md:text-xl font-bold mb-1">先做个 5 题小测，定制你的学习路径</h2>
                <p className="text-sm opacity-90">了解你的 Python 基础后，系统会智能推荐适合你的起点关卡</p>
              </div>
              <button
                onClick={() => router.push('/diagnostic')}
                className="px-5 py-2.5 rounded-xl bg-white text-[var(--text-brand)] font-semibold hover:bg-white/90 active:bg-white/80 transition-colors whitespace-nowrap"
              >
                开始诊断 →
              </button>
            </div>
          )}

          {!needsDiagnostic && weeklyDue && (
            <div className="mb-6 bg-gradient-to-r from-[#4B3FE3] to-[#6A6FFF] rounded-2xl p-5 md:p-6 text-white shadow-[var(--shadow-brand)] animate-slide-up flex flex-col md:flex-row items-start md:items-center gap-4">
              <div className="text-4xl">📊</div>
              <div className="flex-1">
                <h2 className="text-lg md:text-xl font-bold mb-1">本周周测已就绪</h2>
                <p className="text-sm opacity-90">{weeklyMessage || '来检验一下这周的学习成果，系统会据此调整你的学习路径'}</p>
              </div>
              <button
                onClick={() => router.push('/weekly')}
                className="px-5 py-2.5 rounded-xl bg-white text-[#4B3FE3] font-semibold hover:bg-white/90 active:bg-white/80 transition-colors whitespace-nowrap"
              >
                开始周测 →
              </button>
            </div>
          )}

          <div className="mb-8 animate-slide-up">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h1 className="text-3xl md:text-4xl font-bold text-[var(--text-default)] mb-2">
                  欢迎回来，{student?.nickname || '学习者'}
                </h1>
                <p className="text-[var(--text-tertiary)] text-lg">
                  {currentLevel
                    ? `正在挑战：${currentLevel.emoji} ${currentLevel.title}`
                    : '开始你的Python学习之旅吧！'}
                </p>
              </div>
              <div className="hidden md:flex items-center gap-4">
                <div className="text-right">
                  <div className="text-sm text-[var(--text-tertiary)]">今日目标</div>
                  <div className="text-lg font-bold text-[var(--text-brand)]">
                    {todayGoal.current}/{todayGoal.total} {todayGoal.text}
                  </div>
                </div>
                <div className="w-16 h-16 rounded-full border-4 border-[var(--bg-brand)] flex items-center justify-center">
                  <span className="text-xl font-bold text-[var(--text-brand)]">
                    {Math.round((todayGoal.current / todayGoal.total) * 100)}%
                  </span>
                </div>
              </div>
            </div>

            <div className="w-full h-3 bg-[var(--bg-base-tertiary)] rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] rounded-full transition-all duration-700"
                style={{ width: `${(todayGoal.current / todayGoal.total) * 100}%` }}
              />
            </div>
          </div>

          <div className="mb-8 animate-slide-up" style={{ animationDelay: '100ms' }}>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-2xl font-bold text-[var(--text-default)]">学习地图</h2>
              <span className="text-sm text-[var(--text-tertiary)]">
                已通关 {completedCount}/{levelNodes.length} 关
              </span>
            </div>

            <div className="bg-white rounded-2xl shadow-[var(--shadow-sm)] p-6 md:p-8 overflow-x-auto">
              <div className="min-w-[800px] relative" style={{ height: '560px' }}>
                <svg className="absolute inset-0 w-full h-full" style={{ zIndex: 0 }}>
                  {levelNodes.map((node, i) => {
                    if (i === 0) return null;
                    const prev = levelNodes[i - 1];
                    const isDone = prev.status === 'completed';
                    return (
                      <line
                        key={`line-${i}`}
                        x1={`${prev.x}%`} y1={`${prev.y}%`}
                        x2={`${node.x}%`} y2={`${node.y}%`}
                        stroke={isDone ? COLORS[i - 1] : 'var(--border-neutral-l2)'}
                        strokeWidth={isDone ? 3 : 2}
                        strokeDasharray={isDone ? 'none' : '6,4'}
                        strokeLinecap="round"
                        opacity={isDone ? 0.6 : 0.4}
                      />
                    );
                  })}
                </svg>

                {levelNodes.map((node, i) => {
                  const StageIcon = STAGE_ICONS[node.status] || Lock;
                  const isActive = node.status !== 'locked';
                  const isCompleted = node.status === 'completed';
                  const isCurrent = node.status === 'learn' || node.status === 'practice' || node.status === 'boss';
                  const color = COLORS[i % COLORS.length];

                  return (
                    <div
                      key={node.id}
                      className="absolute transform -translate-x-1/2 -translate-y-1/2 flex flex-col items-center gap-1 cursor-pointer group"
                      style={{ left: `${node.x}%`, top: `${node.y}%`, zIndex: 1 }}
                      onClick={() => {
                        if (node.status === 'locked') return;
                        // 已完成的关卡：回学阶段复习并显示所选关卡（通过 ?level= 传递）
                        if (node.status === 'completed') {
                          router.push(`/level/learn?level=${node.id}`);
                          return;
                        }
                        // 当前进行中的关卡：按阶段跳到对应页
                        if (node.status === 'learn') router.push('/level/learn');
                        else if (node.status === 'practice') router.push('/level/practice');
                        else if (node.status === 'boss') router.push('/level/boss');
                      }}
                    >
                      <div
                        className={`w-14 h-14 rounded-full flex items-center justify-center transition-all duration-300 group-hover:scale-110 ${
                          isCompleted
                            ? 'bg-gradient-to-br shadow-lg'
                            : isCurrent
                            ? 'bg-white border-2 shadow-lg animate-pulse'
                            : isActive
                            ? 'bg-white border-2 shadow-md'
                            : 'bg-[var(--bg-base-tertiary)] border-2 border-[var(--border-neutral-l2)]'
                        }`}
                        style={isCompleted ? { backgroundImage: `linear-gradient(135deg, ${color}, ${color}dd)` } : isCurrent ? { borderColor: color } : isActive ? { borderColor: color } : {}}
                      >
                        <span className="text-2xl">{node.emoji}</span>
                      </div>

                      {isCurrent && (
                        <div className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-[var(--status-success-default)] border-2 border-white" />
                      )}

                      {node.isHidden && (
                        <div
                          className="absolute -top-1 -left-1 w-5 h-5 rounded-full bg-gradient-to-br from-[#4B3FE3] to-[#6A6FFF] border-2 border-white flex items-center justify-center text-[10px] shadow"
                          title="隐藏强化关卡"
                        >
                          🔮
                        </div>
                      )}

                      <div className="text-center max-w-[90px]">
                        <p className={`text-xs font-semibold mt-1 leading-tight ${
                          isCurrent ? 'text-[var(--text-default)]' : isCompleted ? 'text-[var(--text-default)]' : 'text-[var(--text-tertiary)]'
                        }`}>
                          {node.title}
                        </p>
                        <p className="text-[10px] text-[var(--text-tertiary)] leading-tight">
                          {node.subtitle}
                        </p>
                      </div>

                      {isActive && (
                        <div className="absolute -bottom-6 opacity-0 group-hover:opacity-100 transition-opacity">
                          <span className="text-xs px-2 py-0.5 rounded-full bg-[var(--bg-brand)] text-white whitespace-nowrap">
                            {isCompleted ? '已通关' : isCurrent ? '进行中' : '可进入'}
                          </span>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="mb-8 animate-slide-up" style={{ animationDelay: '200ms' }}>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-2xl font-bold text-[var(--text-default)]">知识星球</h2>
              <button
                onClick={() => router.push('/graph')}
                className="flex items-center gap-1 text-sm text-[var(--text-brand)] hover:underline"
              >
                查看全部 <ChevronRight className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {levelNodes.slice(0, 6).map((node, i) => (
                <div
                  key={node.id}
                  onClick={() => {
                    if (node.status === 'locked') return;
                    // 已通关 → 学阶段复习；进行中 → 按当前阶段跳
                    if (node.status === 'completed') {
                      router.push(`/level/learn?level=${node.id}`);
                    } else if (node.status === 'learn') {
                      router.push('/level/learn');
                    } else if (node.status === 'practice') {
                      router.push('/level/practice');
                    } else if (node.status === 'boss') {
                      router.push('/level/boss');
                    }
                  }}
                  className={`bg-white rounded-xl p-5 shadow-[var(--shadow-sm)] transition-all duration-300 ${
                    node.status === 'locked'
                      ? 'opacity-60 cursor-not-allowed'
                      : 'hover:shadow-[var(--shadow-md)] hover:-translate-y-0.5 cursor-pointer'
                  }`}
                >
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl"
                      style={{ backgroundColor: `${COLORS[i % COLORS.length]}15` }}
                    >
                      {node.emoji}
                    </div>
                    <div>
                      <h3 className="font-semibold text-[var(--text-default)]">{node.title}</h3>
                      <p className="text-xs text-[var(--text-tertiary)]">{node.subtitle}</p>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      node.status === 'completed'
                        ? 'bg-[var(--status-success-default)]/10 text-[var(--status-success-default)]'
                        : node.status === 'locked'
                        ? 'bg-[var(--bg-base-tertiary)] text-[var(--text-tertiary)]'
                        : 'bg-[var(--bg-brand)]/10 text-[var(--bg-brand)]'
                    }`}>
                      {node.status === 'completed' ? '已完成' : node.status === 'locked' ? '未解锁' : '进行中'}
                    </span>
                    <ChevronRight className="w-4 h-4 text-[var(--text-tertiary)]" />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="h-80 animate-slide-up" style={{ animationDelay: '300ms' }}>
            <AIChatBox />
          </div>
        </div>
      </div>
    </div>
  );
}