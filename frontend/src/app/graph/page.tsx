'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Header from '@/components/Header';
import Sidebar from '@/components/Sidebar';
import KnowledgeGraph from '@/components/KnowledgeGraph';
import { api, StudentData, GraphData, MapLevelData } from '@/lib/api';
import { userProgress } from '@/lib/data';

const TYPE_LEGEND = [
  { label: '概念', color: '#15A877' },
  { label: '语法', color: '#3F85FF' },
  { label: '实战', color: '#4B3FE3' },
];

const MASTERY_LEGEND = [
  { label: '未学', color: '#E5E5E5' },
  { label: '入门', color: '#AAB7FF' },
  { label: '熟悉', color: '#6A6FFF' },
  { label: '掌握', color: '#4B3FE3' },
  { label: '精通', color: '#15A877' },
];

const SIZE_LEGEND = [
  { label: '高频考点', r: 11 },
  { label: '中频', r: 8.5 },
  { label: '低频', r: 6.5 },
];

export default function GraphPage() {
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [student, setStudent] = useState<StudentData | null>(null);
  const [graph, setGraph] = useState<GraphData>({ nodes: [], edges: [], related_edges: [] });
  const [mapData, setMapData] = useState<MapLevelData[]>([]);
  const [loading, setLoading] = useState(true);
  const [showMastery, setShowMastery] = useState(true);
  const [clickHint, setClickHint] = useState<{ text: string; type: 'info' | 'warn' } | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadData() {
      try {
        const [studentData, graphData, mp] = await Promise.all([
          api.getStudent(1).catch(() => null),
          api.getGraph(1),
          api.getMap(1).catch(() => []),
        ]);
        if (cancelled) return;
        setStudent(studentData);
        setGraph(graphData);
        setMapData(mp || []);
      } catch (err) {
        console.error('加载知识图谱失败:', err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadData();
    return () => { cancelled = true; };
  }, []);

  // 点击节点 → 跳转到对应关卡的学阶段页；子知识点或找不到关卡时显示提示
  const handleNodeClick = (node: { name: string; is_leaf?: boolean; parent?: string | null }) => {
    // 子知识点没独立关卡，跳转到父知识点对应的关卡
    const kpName = node.is_leaf ? (node.parent || '') : node.name;
    if (!kpName) {
      setClickHint({ text: `「${node.name}」是细分子概念，没有独立关卡`, type: 'info' });
      setTimeout(() => setClickHint(null), 3000);
      return;
    }
    const level = mapData.find((l) => l.kp === kpName);
    if (!level) {
      setClickHint({ text: `找不到「${kpName}」对应的关卡`, type: 'warn' });
      setTimeout(() => setClickHint(null), 3000);
      return;
    }
    if (level.status === 'locked') {
      setClickHint({ text: `🔒 「${level.name}」尚未解锁，先完成前面的关卡吧`, type: 'warn' });
      setTimeout(() => setClickHint(null), 3000);
      return;
    }
    // 已解锁：跳转到学阶段（已通关会自动进入复习模式）
    router.push(`/level/learn?level=${level.id}`);
  };

  const hasMastery = graph.nodes.some((n) => n.mastery !== undefined);

  const displayNodes = showMastery && hasMastery
    ? graph.nodes
    : graph.nodes.map(({ mastery, ...rest }) => rest);

  const headerLevel = student?.level ?? userProgress.level;
  const headerExp = student?.exp ?? userProgress.exp;
  const headerExpToNext = student?.xp_to_next ?? userProgress.expToNext;
  const headerHearts = student?.hearts ?? userProgress.hearts;
  const headerStreak = student?.streak ?? userProgress.streak;
  const headerGems = student?.gems ?? userProgress.gems;

  const colorLegend = showMastery && hasMastery ? MASTERY_LEGEND : TYPE_LEGEND;
  const colorTitle = showMastery && hasMastery ? '掌握度' : '类型';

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
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} activeItem="graph" />

      <div className="pt-16 lg:pl-64 flex min-h-screen">
        <div className="flex-1 p-4 lg:p-8 max-w-[1400px] mx-auto w-full">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-[var(--text-default)] mb-1">🗺️ Python 知识图谱</h1>
            <p className="text-[var(--text-secondary)] text-sm">
              数据源自 Neo4j 图数据库。<span className="mx-1">实线箭头</span>=学习顺序，
              <span className="mx-1">虚线</span>=横向关联。<strong className="text-[var(--text-brand)]">点击节点跳转到对应关卡</strong>，拖动节点、滚轮缩放。
            </p>
          </div>

          {clickHint && (
            <div className={`mb-4 p-3 rounded-xl text-sm animate-fade-in
              ${clickHint.type === 'warn'
                ? 'bg-[var(--status-warning-default)]/10 text-[var(--status-warning-default)] border border-[var(--status-warning-default)]/30'
                : 'bg-[var(--bg-brand)]/10 text-[var(--text-brand)] border border-[var(--bg-brand)]/30'
              }`}>
              {clickHint.text}
            </div>
          )}

          <div className="bg-white rounded-2xl shadow-sm p-4 lg:p-6">
            <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
              {/* 图例组 */}
              <div className="flex items-center gap-6 flex-wrap">
                {/* 颜色图例 */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="text-sm font-medium text-[var(--text-secondary)]">{colorTitle}</span>
                  {colorLegend.map((item) => (
                    <div key={item.label} className="flex items-center gap-1">
                      <span
                        className="w-3.5 h-3.5 rounded-full inline-block border border-white shadow-sm"
                        style={{ backgroundColor: item.color }}
                      />
                      <span className="text-xs text-[var(--text-tertiary)]">{item.label}</span>
                    </div>
                  ))}
                </div>

                {/* 大小图例 */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="text-sm font-medium text-[var(--text-secondary)]">大小</span>
                  {SIZE_LEGEND.map((item) => (
                    <div key={item.label} className="flex items-center gap-1">
                      <span
                        className="inline-block rounded-full bg-[var(--text-tertiary)]"
                        style={{ width: item.r * 2, height: item.r * 2 }}
                      />
                      <span className="text-xs text-[var(--text-tertiary)]">{item.label}</span>
                    </div>
                  ))}
                </div>

                {/* 边类型图例 */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="text-sm font-medium text-[var(--text-secondary)]">关系</span>
                  <div className="flex items-center gap-1.5">
                    <svg width="28" height="10"><line x1="0" y1="5" x2="28" y2="5" stroke="#9CA3AF" strokeWidth="2.2" /></svg>
                    <span className="text-xs text-[var(--text-tertiary)]">前后序</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <svg width="28" height="10"><line x1="0" y1="5" x2="28" y2="5" stroke="#B8B4E8" strokeWidth="1.5" strokeDasharray="4 4" /></svg>
                    <span className="text-xs text-[var(--text-tertiary)]">相关</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <svg width="28" height="10"><line x1="0" y1="5" x2="28" y2="5" stroke="#E5E7EB" strokeWidth="4" /></svg>
                    <span className="text-xs text-[var(--text-tertiary)]">包含</span>
                  </div>
                </div>
              </div>

              {hasMastery && (
                <button
                  onClick={() => setShowMastery((v) => !v)}
                  className="text-xs font-medium px-3 py-1.5 rounded-lg bg-[var(--bg-base-secondary)] text-[var(--text-secondary)] hover:bg-[var(--bg-brand)]/10 hover:text-[var(--text-brand)] transition-colors"
                >
                  {showMastery ? '按类型着色' : '按掌握度着色'}
                </button>
              )}
            </div>

            {loading ? (
              <div className="flex flex-col items-center justify-center h-[500px] gap-4">
                <div className="w-10 h-10 border-4 border-[var(--bg-brand)] border-t-transparent rounded-full animate-spin" />
                <p className="text-[var(--text-tertiary)] text-sm">加载知识图谱中...</p>
              </div>
            ) : (
              <KnowledgeGraph
                nodes={displayNodes}
                edges={graph.edges}
                relatedEdges={graph.related_edges || []}
                containsEdges={graph.contains_edges || []}
                width={1200}
                height={800}
                onNodeClick={handleNodeClick}
              />
            )}
          </div>

          {!loading && (
            <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3 text-sm text-[var(--text-tertiary)]">
              <div className="bg-white rounded-xl p-3 border border-[var(--border-neutral-l1)]">
                <div className="font-semibold text-[var(--text-default)] mb-0.5">🧩 {graph.nodes.length} 个节点</div>
                <div className="text-xs">
                  含 {graph.nodes.filter(n => n.is_leaf).length} 子知识点
                </div>
              </div>
              <div className="bg-white rounded-xl p-3 border border-[var(--border-neutral-l1)]">
                <div className="font-semibold text-[var(--text-default)] mb-0.5">➡️ {graph.edges.length} 条前后序</div>
                <div className="text-xs">决定学习路径顺序</div>
              </div>
              <div className="bg-white rounded-xl p-3 border border-[var(--border-neutral-l1)]">
                <div className="font-semibold text-[var(--text-default)] mb-0.5">🔗 {(graph.related_edges || []).length} 条横向关联</div>
                <div className="text-xs">知识点交叉与迁移</div>
              </div>
              <div className="bg-white rounded-xl p-3 border border-[var(--border-neutral-l1)]">
                <div className="font-semibold text-[var(--text-default)] mb-0.5">📦 {(graph.contains_edges || []).length} 条包含关系</div>
                <div className="text-xs">主题→子知识点</div>
              </div>
            </div>
          )}

          {!loading && !hasMastery && (
            <p className="mt-4 text-center text-sm text-[var(--text-tertiary)]">
              完成入学诊断后，图谱节点会按你的掌握度着色 🎯
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
