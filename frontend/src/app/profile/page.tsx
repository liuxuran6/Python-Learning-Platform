'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import { api, StudentData, ProfileData, ProfileInsight } from '@/lib/api';
import { userProgress as fallbackProgress } from '@/lib/data';
import { ArrowLeft, Bot, Zap } from '@/components/Icons';

const SKILL_LABELS: Record<string, { label: string; emoji: string; color: string }> = {
  beginner: { label: '零基础', emoji: '🌱', color: '#15A877' },
  intermediate: { label: '进阶中', emoji: '⚡', color: '#3F85FF' },
  advanced: { label: '高手', emoji: '👑', color: '#4B3FE3' },
};

const STYLE_LABELS: Record<string, { label: string; emoji: string; desc: string }> = {
  visual: { label: '视觉型', emoji: '👀', desc: '偏好视频演示、图表、思维导图' },
  kinesthetic: { label: '动手型', emoji: '💪', desc: '偏好写代码实操、动手项目' },
  reading: { label: '阅读型', emoji: '📖', desc: '偏好教材文字、文档细读' },
  balanced: { label: '均衡型', emoji: '⚖️', desc: '视频、练习、阅读多种方式并重' },
};

// 简易 SVG 雷达图：给 N 个知识点画一个多边形
function RadarChart({ data, size = 320 }: { data: Array<{ kp: string; mastery: number }>; size?: number }) {
  if (data.length === 0) return null;
  const cx = size / 2;
  const cy = size / 2;
  const radius = size / 2 - 50;
  const rings = 4;

  const N = data.length;
  const angleStep = (Math.PI * 2) / N;
  // 每个数据点的坐标
  const points = data.map((d, i) => {
    const angle = -Math.PI / 2 + i * angleStep;
    const r = radius * (d.mastery / 100);
    return {
      x: cx + Math.cos(angle) * r,
      y: cy + Math.sin(angle) * r,
      labelX: cx + Math.cos(angle) * (radius + 22),
      labelY: cy + Math.sin(angle) * (radius + 22),
      kp: d.kp,
      mastery: d.mastery,
    };
  });

  const polygon = points.map((p) => `${p.x},${p.y}`).join(' ');

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {/* 同心圆网格 */}
      {Array.from({ length: rings }, (_, i) => {
        const r = radius * ((i + 1) / rings);
        return (
          <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke="#E5E7EB" strokeWidth="1" />
        );
      })}

      {/* 轴线 */}
      {data.map((_, i) => {
        const angle = -Math.PI / 2 + i * angleStep;
        return (
          <line
            key={i}
            x1={cx}
            y1={cy}
            x2={cx + Math.cos(angle) * radius}
            y2={cy + Math.sin(angle) * radius}
            stroke="#E5E7EB"
            strokeWidth="1"
          />
        );
      })}

      {/* 数据多边形 */}
      <polygon points={polygon} fill="rgba(75, 63, 227, 0.15)" stroke="#4B3FE3" strokeWidth="2" strokeLinejoin="round" />

      {/* 数据点 */}
      {points.map((p, i) => (
        <circle key={i} cx={p.x} cy={p.y} r="4" fill="#4B3FE3" stroke="#fff" strokeWidth="1.5" />
      ))}

      {/* 标签 */}
      {points.map((p, i) => (
        <text
          key={`l-${i}`}
          x={p.labelX}
          y={p.labelY}
          textAnchor="middle"
          dominantBaseline="middle"
          fontSize="11"
          fill="#4B5563"
          fontWeight="500"
        >
          {p.kp.length > 6 ? p.kp.slice(0, 6) : p.kp}
        </text>
      ))}
    </svg>
  );
}

export default function ProfilePage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [insight, setInsight] = useState<ProfileInsight | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [s, p] = await Promise.all([
          api.getStudent(1),
          api.getProfile(1),
        ]);
        if (cancelled) return;
        setStudent(s);
        setProfile(p);

        if (p.has_profile) {
          const ins = await api.getProfileInsight(1).catch(() => null);
          if (!cancelled) setInsight(ins);
        }
      } catch (err) {
        console.error('[profile] 加载失败:', err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  const headerLevel = student?.level ?? fallbackProgress.level;
  const headerExp = student?.exp ?? fallbackProgress.exp;
  const headerExpToNext = student?.xp_to_next ?? fallbackProgress.expToNext;
  const headerHearts = student?.hearts ?? fallbackProgress.hearts;
  const headerStreak = student?.streak ?? fallbackProgress.streak;
  const headerGems = student?.gems ?? fallbackProgress.gems;

  if (loading) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
          <span className="text-[var(--text-secondary)] text-sm">正在加载学习画像…</span>
        </div>
      </div>
    );
  }

  if (!profile || !profile.has_profile) {
    return (
      <div className="min-h-screen bg-[var(--bg-base-secondary)]">
        <Header
          onMenuClick={() => setSidebarOpen(true)}
          level={headerLevel} currentExp={headerExp} maxExp={headerExpToNext}
          lives={headerHearts} streak={headerStreak} gems={headerGems}
        />
        <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="profile" />
        <div className="pt-16 lg:pl-64">
          <div className="max-w-2xl mx-auto p-8">
            <div className="bg-white rounded-2xl shadow-[var(--shadow-md)] p-8 text-center">
              <div className="text-5xl mb-4">🎯</div>
              <h2 className="text-xl font-bold text-[var(--text-default)] mb-2">还没有你的学习画像</h2>
              <p className="text-[var(--text-secondary)] mb-6">
                完成 5 道入学诊断题，画像官会为你生成专属学习画像，之后系统会根据画像个性化推荐资源、出题、规划路径。
              </p>
              <button
                onClick={() => router.push('/diagnostic')}
                className="px-6 py-3 rounded-xl bg-[var(--bg-brand)] text-white font-semibold hover:bg-[var(--bg-brand-hover)] transition-colors"
              >
                开始入学诊断 →
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const skill = SKILL_LABELS[profile.skill_level] || SKILL_LABELS.beginner;
  const style = STYLE_LABELS[profile.learning_style] || STYLE_LABELS.balanced;
  const accuracy = Math.round((profile.accuracy_rate || 0) * 100);

  // 雷达图数据：取掌握度前 6-8 个（有 kp_mastery 数据的知识点）
  const masteryEntries = Object.entries(profile.kp_mastery || {})
    .map(([kp, m]) => ({ kp, mastery: Math.round((m as number) * 100) }))
    .sort((a, b) => b.mastery - a.mastery);
  const radarData = masteryEntries.slice(0, 8);

  return (
    <div className="min-h-screen bg-[var(--bg-base-secondary)]">
      <Header
        onMenuClick={() => setSidebarOpen(true)}
        level={headerLevel} currentExp={headerExp} maxExp={headerExpToNext}
        lives={headerHearts} streak={headerStreak} gems={headerGems}
      />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="profile" />

      <div className="pt-16 lg:pl-64">
        <div className="p-4 md:p-6 lg:p-8 max-w-5xl mx-auto">
          <div className="flex items-center justify-between mb-6">
            <button
              onClick={() => router.push('/')}
              className="flex items-center gap-2 text-[var(--text-secondary)] hover:text-[var(--text-brand)] transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
              <span className="text-sm font-medium">返回地图</span>
            </button>
            <span className="px-3 py-1.5 bg-[var(--bg-brand)] text-white text-sm font-semibold rounded-full">
              画像官出品
            </span>
          </div>

          <div className="mb-6">
            <h1 className="text-2xl md:text-3xl font-bold text-[var(--text-default)] mb-2">🎯 我的学习画像</h1>
            <p className="text-[var(--text-secondary)] text-sm">
              画像官每周根据你的答题数据自动更新画像，系统据此个性化推荐资源、出题、规划学习路径。
            </p>
          </div>

          {/* 画像总览卡 */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <div className="bg-white rounded-2xl p-5 shadow-[var(--shadow-sm)]">
              <div className="text-xs text-[var(--text-tertiary)] mb-1">技能等级</div>
              <div className="flex items-center gap-2">
                <span className="text-3xl">{skill.emoji}</span>
                <div>
                  <div className="text-xl font-bold" style={{ color: skill.color }}>{skill.label}</div>
                  <div className="text-xs text-[var(--text-tertiary)]">入学诊断评估</div>
                </div>
              </div>
            </div>
            <div className="bg-white rounded-2xl p-5 shadow-[var(--shadow-sm)]">
              <div className="text-xs text-[var(--text-tertiary)] mb-1">学习风格</div>
              <div className="flex items-center gap-2">
                <span className="text-3xl">{style.emoji}</span>
                <div>
                  <div className="text-xl font-bold text-[var(--text-default)]">{style.label}</div>
                  <div className="text-xs text-[var(--text-tertiary)]">{style.desc}</div>
                </div>
              </div>
            </div>
            <div className="bg-white rounded-2xl p-5 shadow-[var(--shadow-sm)]">
              <div className="text-xs text-[var(--text-tertiary)] mb-1">整体表现</div>
              <div className="flex items-baseline gap-1">
                <span className="text-3xl font-bold text-[#15A877]">{accuracy}%</span>
                <span className="text-sm text-[var(--text-tertiary)]">正确率</span>
              </div>
              <div className="text-xs text-[var(--text-tertiary)] mt-1">
                共 {profile.total_questions} 题 · {profile.total_bosses} 个 Boss
              </div>
            </div>
          </div>

          {/* AI 洞察卡 */}
          {insight && (
            <div className="bg-gradient-to-br from-[#4B3FE3]/8 to-[#6A6FFF]/8 border border-[#4B3FE3]/20 rounded-2xl p-5 md:p-6 mb-6">
              <div className="flex items-start gap-3">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#4B3FE3] to-[#6A6FFF] flex items-center justify-center text-white text-xl flex-shrink-0">
                  <Bot className="w-6 h-6" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <h3 className="text-lg font-bold text-[var(--text-default)]">🧠 AI 画像洞察</h3>
                    <span className="text-xs px-2 py-0.5 rounded-full bg-white text-[#4B3FE3] font-medium">画像官 · AI</span>
                  </div>
                  <p className="text-[var(--text-default)] text-sm md:text-base leading-relaxed whitespace-pre-wrap">
                    {insight.insight}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* 掌握度可视化 */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
            <div className="bg-white rounded-2xl p-5 md:p-6 shadow-[var(--shadow-sm)]">
              <h3 className="text-lg font-bold text-[var(--text-default)] mb-4 flex items-center gap-2">
                📊 知识掌握度雷达
              </h3>
              {radarData.length >= 3 ? (
                <div className="flex justify-center">
                  <RadarChart data={radarData} size={320} />
                </div>
              ) : (
                <div className="py-12 text-center text-[var(--text-tertiary)] text-sm">
                  做更多题积累数据后，雷达图会显示各知识点掌握程度
                </div>
              )}
            </div>

            <div className="bg-white rounded-2xl p-5 md:p-6 shadow-[var(--shadow-sm)]">
              <h3 className="text-lg font-bold text-[var(--text-default)] mb-4 flex items-center gap-2">
                📈 掌握度排行
              </h3>
              {masteryEntries.length > 0 ? (
                <div className="space-y-2">
                  {masteryEntries.slice(0, 8).map((m) => {
                    const color = m.mastery >= 70 ? '#15A877' : m.mastery >= 40 ? '#3F85FF' : '#E8463A';
                    return (
                      <div key={m.kp} className="flex items-center gap-3">
                        <span className="text-sm text-[var(--text-default)] w-24 truncate">{m.kp}</span>
                        <div className="flex-1 h-2.5 bg-[var(--bg-base-secondary)] rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full transition-all duration-500"
                            style={{ width: `${m.mastery}%`, backgroundColor: color }}
                          />
                        </div>
                        <span className="text-xs font-semibold w-10 text-right" style={{ color }}>
                          {m.mastery}%
                        </span>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="py-12 text-center text-[var(--text-tertiary)] text-sm">暂无数据</div>
              )}
            </div>
          </div>

          {/* 已掌握 vs 薄弱 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            <div className="bg-white rounded-2xl p-5 shadow-[var(--shadow-sm)] border-l-4 border-[#15A877]">
              <div className="text-sm font-semibold text-[#15A877] mb-2 flex items-center gap-1">
                ✅ 已掌握 · {profile.mastered_kps.length}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {profile.mastered_kps.length === 0 ? (
                  <span className="text-xs text-[var(--text-tertiary)]">继续做题解锁徽章</span>
                ) : (
                  profile.mastered_kps.map((kp) => (
                    <span key={kp} className="text-xs px-2 py-1 rounded-full bg-[#15A877]/10 text-[#15A877] font-medium">
                      {kp}
                    </span>
                  ))
                )}
              </div>
            </div>
            <div className="bg-white rounded-2xl p-5 shadow-[var(--shadow-sm)] border-l-4 border-[#E8463A]">
              <div className="text-sm font-semibold text-[#E8463A] mb-2 flex items-center gap-1">
                ⚠️ 需加强 · {profile.weak_kps.length}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {profile.weak_kps.length === 0 ? (
                  <span className="text-xs text-[var(--text-tertiary)]">目前没有薄弱知识点，继续保持！</span>
                ) : (
                  profile.weak_kps.map((kp) => (
                    <span key={kp} className="text-xs px-2 py-1 rounded-full bg-[#E8463A]/10 text-[#E8463A] font-medium">
                      {kp}
                    </span>
                  ))
                )}
              </div>
            </div>
          </div>

          {/* 更新说明 + 操作 */}
          <div className="bg-[var(--bg-base-secondary)] rounded-2xl p-5 flex flex-col md:flex-row items-start md:items-center gap-4">
            <div className="flex-1 text-sm text-[var(--text-secondary)]">
              💡 <strong>画像每周自动更新</strong>：画像官根据你的答题记录持续调整掌握度、学习风格判定。
              你也可以主动做周测评，立即刷新画像。
            </div>
            <button
              onClick={() => router.push('/weekly')}
              className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#4B3FE3] text-white text-sm font-medium hover:opacity-90 transition-all whitespace-nowrap"
            >
              <Zap className="w-4 h-4" />
              做周测评刷新画像
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
