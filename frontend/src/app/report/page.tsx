'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import AIChatBox from '@/components/AIChatBox';
import { userStats, userProgress } from '@/lib/data';
import { api, StudentData, ReportData } from '@/lib/api';

const STYLE_LABELS: Record<string, string> = {
  visual: '👀 视觉型', kinesthetic: '💪 动手型', reading: '📖 阅读型', balanced: '⚖️ 均衡型',
};

const weeklyActivity = [
  { day: '周一', hours: 2.5 },
  { day: '周二', hours: 1.8 },
  { day: '周三', hours: 3.2 },
  { day: '周四', hours: 0.5 },
  { day: '周五', hours: 2.0 },
  { day: '周六', hours: 4.0 },
  { day: '周日', hours: 3.5 },
];

const knowledgePointsFallback = [
  { name: 'for循环', progress: 90 },
  { name: 'while循环', progress: 75 },
  { name: '条件语句', progress: 85 },
  { name: '函数入门', progress: 20 },
  { name: '变量与数据类型', progress: 95 },
  { name: '基础运算', progress: 88 },
];

const badgesFallback = [
  { id: 1, name: '初学者', emoji: '🐍', unlocked: true, description: '完成第一关' },
  { id: 2, name: '循环大师', emoji: '🔄', unlocked: true, description: '掌握循环结构' },
  { id: 3, name: '逻辑专家', emoji: '🧩', unlocked: true, description: '完成条件语句学习' },
  { id: 4, name: '函数魔法师', emoji: '✨', unlocked: false, description: '完成函数章节' },
  { id: 5, name: 'Boss猎人', emoji: '🐉', unlocked: true, description: '击败5个Boss' },
  { id: 6, name: '连续打卡王', emoji: '🔥', unlocked: true, description: '连续打卡7天' },
  { id: 7, name: '百日学者', emoji: '📚', unlocked: false, description: '累计学习100天' },
  { id: 8, name: '完美通关', emoji: '⭐', unlocked: false, description: '所有关卡三星通关' },
];

const recentRecords = [
  { id: 1, date: '2026-07-09', level: '循环进阶练习', completed: true, exp: 120 },
  { id: 2, date: '2026-07-08', level: 'for循环基础', completed: true, exp: 80 },
  { id: 3, date: '2026-07-07', level: '循环Boss挑战', completed: false, exp: 0 },
  { id: 4, date: '2026-07-06', level: 'while循环学习', completed: true, exp: 100 },
  { id: 5, date: '2026-07-05', level: '嵌套循环练习', completed: true, exp: 150 },
];

const maxHours = Math.max(...weeklyActivity.map(d => d.hours));

interface Badge {
  id: number;
  name: string;
  emoji: string;
  unlocked: boolean;
  description: string;
}

interface UserStatsState {
  totalDays: number;
  currentStreak: number;
  totalProblems: number;
  totalBosses: number;
  accuracy: number;
  totalTime: string;
  weeklyAccuracy?: number;
  weeklyChange?: number;
  learningStyle?: string;
}

export default function ReportPage() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [activeNav, setActiveNav] = useState('report');
  const router = useRouter();

  const [student, setStudent] = useState<StudentData | null>(null);
  const [reportUserStats, setReportUserStats] = useState<UserStatsState>(userStats);
  const [knowledgePoints, setKnowledgePoints] = useState(knowledgePointsFallback);
  const [badges, setBadges] = useState<Badge[]>(badgesFallback);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function loadData() {
      try {
        const [studentData, reportData] = await Promise.all([
          api.getStudent(1),
          api.getReport(1),
        ]);

        if (cancelled) return;
        setStudent(studentData);

        if (reportData && reportData.success) {
          const { stats, kp_mastery, badges: reportBadges, weekly_comparison, learning_style } = reportData;

          setReportUserStats({
            totalDays: studentData?.total_days ?? userStats.totalDays,
            currentStreak: stats.current_streak ?? userStats.currentStreak,
            totalProblems: stats.total_problems ?? userStats.totalProblems,
            totalBosses: stats.total_bosses ?? userStats.totalBosses,
            accuracy: stats.accuracy ?? userStats.accuracy,
            totalTime: '0小时',
            weeklyAccuracy: weekly_comparison?.this_week_accuracy ?? 0,
            weeklyChange: weekly_comparison?.accuracy_change ?? 0,
            learningStyle: STYLE_LABELS[learning_style as string] || learning_style || '⚖️ 均衡型',
          });

          if (kp_mastery && kp_mastery.length > 0) {
            setKnowledgePoints(
              kp_mastery.map((item) => ({
                name: item.kp,
                progress: item.mastery,
              }))
            );
          }

          if (reportBadges) {
            const earnedBadges: Badge[] = (reportBadges.earned || []).map((b, i) => ({
              id: i + 1,
              name: b.name,
              emoji: b.emoji,
              unlocked: true,
              description: b.description,
            }));
            const lockedBadges: Badge[] = (reportBadges.locked || []).map((b, i) => ({
              id: earnedBadges.length + i + 1,
              name: b.name,
              emoji: b.emoji,
              unlocked: false,
              description: b.description,
            }));
            setBadges([...earnedBadges, ...lockedBadges]);
          }
        }
      } catch (err) {
        console.error('Failed to load report data:', err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadData();
    return () => { cancelled = true; };
  }, []);

  const statCards = [
    {
      label: '总学习天数',
      value: `${reportUserStats.totalDays}天`,
      icon: '📅',
      gradient: 'from-purple-500 to-purple-700',
      iconBg: 'bg-purple-100',
    },
    {
      label: '连续打卡',
      value: `${reportUserStats.currentStreak}天🔥`,
      icon: '🔥',
      gradient: 'from-orange-400 to-orange-600',
      iconBg: 'bg-orange-100',
    },
    {
      label: '完成题目',
      value: `${reportUserStats.totalProblems}道✓`,
      icon: '✓',
      gradient: 'from-green-400 to-green-600',
      iconBg: 'bg-green-100',
    },
    {
      label: '击败Boss',
      value: `${reportUserStats.totalBosses}个🏆`,
      icon: '🏆',
      gradient: 'from-red-400 to-red-600',
      iconBg: 'bg-red-100',
    },
  ];

  // 学习风格卡片
  if (reportUserStats.learningStyle) {
    statCards.push({
      label: '学习风格',
      value: reportUserStats.learningStyle,
      icon: '🧠',
      gradient: 'from-purple-400 to-violet-600',
      iconBg: 'bg-purple-100',
    });
  }

  // 本周正确率变化
  if (reportUserStats.weeklyAccuracy !== undefined && reportUserStats.weeklyAccuracy > 0) {
    statCards.push({
      label: '本周正确率',
      value: `${reportUserStats.weeklyAccuracy}% ${reportUserStats.weeklyChange != null && reportUserStats.weeklyChange > 0 ? '↑' : reportUserStats.weeklyChange != null && reportUserStats.weeklyChange < 0 ? '↓' : ''}`,
      icon: '📈',
      gradient: 'from-green-400 to-teal-600',
      iconBg: 'bg-green-100',
    });
  }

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

      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeItem={activeNav}
        onItemClick={(item) => {
          setActiveNav(item);
          if (item === 'learn') router.push('/');
          if (item === 'report') router.push('/report');
          if (item === 'practice') router.push('/level/practice');
        }}
      />

      <main className="lg:ml-64 pt-16 pb-6">
        <div className="p-4 md:p-6 lg:p-8 max-w-6xl mx-auto">
          <div className="mb-8 animate-slide-up">
            <h1 className="text-3xl md:text-4xl font-bold text-[var(--text-default)] mb-2">学习报告</h1>
            <p className="text-[var(--text-tertiary)] text-lg">你的学习旅程一览</p>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {statCards.map((card, index) => (
              <div
                key={card.label}
                className="bg-white rounded-xl p-5 shadow-[var(--shadow-sm)] hover:shadow-[var(--shadow-md)] transition-all duration-300 animate-slide-up"
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className={`w-12 h-12 ${card.iconBg} rounded-full flex items-center justify-center`}>
                    <span className="text-2xl">{card.icon}</span>
                  </div>
                </div>
                <div className="text-3xl font-bold text-[var(--text-default)] mb-1">
                  {card.value}
                </div>
                <div className="text-sm text-[var(--text-tertiary)]">{card.label}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            <div className="bg-white rounded-xl p-6 shadow-[var(--shadow-sm)] animate-slide-up" style={{ animationDelay: '400ms' }}>
              <h2 className="text-xl font-bold text-[var(--text-default)] mb-6">本周活跃度</h2>
              <div className="flex items-end justify-between h-48 gap-2 md:gap-4 px-2">
                {weeklyActivity.map((day, index) => {
                  const heightPercent = (day.hours / maxHours) * 100;
                  return (
                    <div key={day.day} className="flex-1 flex flex-col items-center">
                      <div className="w-full flex justify-center mb-2">
                        <span className="text-xs font-medium text-[var(--text-tertiary)]">
                          {day.hours}h
                        </span>
                      </div>
                      <div className="w-full bg-[var(--bg-base-secondary)] rounded-t-lg relative" style={{ height: '140px' }}>
                        <div
                          className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-[var(--bg-brand)] to-[var(--bg-brand-hover)] rounded-t-lg transition-all duration-700 ease-out hover:from-[var(--bg-brand-active)] hover:to-[var(--bg-brand)] cursor-pointer"
                          style={{
                            height: `${heightPercent}%`,
                            animationDelay: `${index * 100 + 500}ms`,
                          }}
                        />
                      </div>
                      <div className="text-xs text-[var(--text-tertiary)] mt-2">{day.day}</div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="bg-white rounded-xl p-6 shadow-[var(--shadow-sm)] animate-slide-up" style={{ animationDelay: '500ms' }}>
              <h2 className="text-xl font-bold text-[var(--text-default)] mb-6">知识点掌握度</h2>
              <div className="space-y-4">
                {knowledgePoints.map((point, index) => (
                  <div key={point.name}>
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-medium text-[var(--text-default)]">{point.name}</span>
                      <span className="text-sm font-semibold text-[var(--text-brand)]">{point.progress}%</span>
                    </div>
                    <div className="h-3 bg-[var(--bg-base-secondary)] rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] transition-all duration-700 ease-out"
                        style={{
                          width: `${point.progress}%`,
                          animationDelay: `${index * 100 + 600}ms`,
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl p-6 shadow-[var(--shadow-sm)] mb-8 animate-slide-up" style={{ animationDelay: '600ms' }}>
            <h2 className="text-xl font-bold text-[var(--text-default)] mb-6">获得的徽章</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
              {badges.map((badge) => (
                <div
                  key={badge.id}
                  className={`flex flex-col items-center p-4 rounded-xl transition-all duration-300 cursor-pointer ${
                    badge.unlocked
                      ? 'bg-gradient-to-br from-purple-50 to-pink-50 hover:shadow-lg hover:-translate-y-1'
                      : 'bg-gray-100 opacity-50 grayscale'
                  }`}
                >
                  <div className={`w-16 h-16 rounded-full flex items-center justify-center mb-3 ${
                    badge.unlocked ? 'bg-white shadow-md' : 'bg-gray-200'
                  }`}>
                    <span className="text-3xl">{badge.emoji}</span>
                  </div>
                  <span className={`text-sm font-semibold mb-1 ${
                    badge.unlocked ? 'text-[var(--text-default)]' : 'text-gray-400'
                  }`}>
                    {badge.name}
                  </span>
                  <span className="text-xs text-center text-[var(--text-tertiary)]">
                    {badge.unlocked ? badge.description : '未解锁'}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl p-6 shadow-[var(--shadow-sm)] mb-8 animate-slide-up" style={{ animationDelay: '700ms' }}>
            <h2 className="text-xl font-bold text-[var(--text-default)] mb-6">最近学习记录</h2>
            <div className="space-y-3">
              {recentRecords.map((record) => (
                <div
                  key={record.id}
                  className="flex items-center justify-between p-4 rounded-xl bg-[var(--bg-base-secondary)] hover:bg-[var(--bg-brand-popup)] transition-colors duration-200"
                >
                  <div className="flex items-center gap-4">
                    <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                      record.completed ? 'bg-green-100' : 'bg-red-100'
                    }`}>
                      <span className="text-lg">
                        {record.completed ? '✓' : '✗'}
                      </span>
                    </div>
                    <div>
                      <p className="font-semibold text-[var(--text-default)]">{record.level}</p>
                      <p className="text-sm text-[var(--text-tertiary)]">{record.date}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <span className={`text-sm font-semibold ${
                      record.completed ? 'text-green-600' : 'text-red-500'
                    }`}>
                      {record.completed ? '完成' : '未完成'}
                    </span>
                    {record.completed && (
                      <p className="text-sm text-[var(--text-brand)]">+{record.exp} EXP</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="flex justify-center mb-8 animate-slide-up" style={{ animationDelay: '800ms' }}>
            <button
              onClick={() => setActiveNav('learn')}
              className="px-8 py-4 bg-gradient-to-r from-[var(--bg-brand)] to-[var(--bg-brand-hover)] text-white font-bold text-lg rounded-xl shadow-[var(--shadow-brand)] hover:shadow-lg hover:-translate-y-0.5 active:translate-y-0 transition-all duration-300"
            >
              回到学习地图
            </button>
          </div>

          <div className="h-80 animate-slide-up" style={{ animationDelay: '900ms' }}>
            <AIChatBox />
          </div>
        </div>
      </main>
    </div>
  );
}