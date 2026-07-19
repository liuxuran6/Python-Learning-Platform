'use client';

import { useEffect, useRef } from 'react';

// 只导入用到的 d3 子模块，避免打包 d3-dsv（含 node:child_process，会导致浏览器构建失败）
import { select } from 'd3-selection';
import { zoom as d3zoom } from 'd3-zoom';
import {
  forceSimulation,
  forceLink,
  forceManyBody,
  forceCenter,
  forceCollide,
  type SimulationNodeDatum,
} from 'd3-force';
import { drag as d3drag } from 'd3-drag';

interface KpNode {
  name: string;
  difficulty: string;
  kp_type: string;
  exam_frequency: string;
  description: string;
  mastery?: number;
  is_leaf?: boolean;
  parent?: string | null;
}

interface KpEdge {
  source: string;
  target: string;
}

interface KnowledgeGraphProps {
  nodes: KpNode[];
  edges: KpEdge[];              // NEXT_OF 有向
  relatedEdges?: KpEdge[];      // RELATED_TO 无向
  containsEdges?: KpEdge[];     // CONTAINS 大→子
  width?: number;
  height?: number;
  onNodeClick?: (node: KpNode) => void;   // 节点点击回调
}

// 按类型着色
const TYPE_COLORS: Record<string, string> = {
  '概念': '#15A877',
  '语法': '#3F85FF',
  '实战': '#4B3FE3',
};

const MASTERY_COLORS = ['#E5E5E5', '#AAB7FF', '#6A6FFF', '#4B3FE3', '#15A877'];

function getMasteryColor(mastery: number | undefined): string {
  if (mastery === undefined) return '#E5E5E5';
  if (mastery >= 90) return MASTERY_COLORS[4];
  if (mastery >= 70) return MASTERY_COLORS[3];
  if (mastery >= 40) return MASTERY_COLORS[2];
  if (mastery > 0) return MASTERY_COLORS[1];
  return MASTERY_COLORS[0];
}

// 大知识点：按考频决定半径（22-30）；子知识点：固定小（10）
function getRadius(node: KpNode): number {
  if (node.is_leaf) return 10;
  if (node.exam_frequency === '高') return 26;
  if (node.exam_frequency === '中') return 21;
  return 17;
}

export default function KnowledgeGraph({
  nodes,
  edges,
  relatedEdges = [],
  containsEdges = [],
  width = 1200,
  height = 800,
  onNodeClick,
}: KnowledgeGraphProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || nodes.length === 0) return;

    const svg = select(svgRef.current);
    svg.selectAll('*').remove();

    const container = svg.append('g');

    const zoom = d3zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.3, 3])
      .on('zoom', (event) => {
        container.attr('transform', event.transform);
      });
    svg.call(zoom);

    const simNodes = nodes.map((n) => ({ ...n }));
    const mainLinks = edges.map((e) => ({ ...e, kind: 'next' as const }));
    const relLinks = relatedEdges.map((e) => ({ ...e, kind: 'related' as const }));
    const containsLinks = containsEdges.map((e) => ({ ...e, kind: 'contains' as const }));
    const allLinks = [...mainLinks, ...relLinks, ...containsLinks];

    // Arrowhead (只用于主干 NEXT_OF)
    svg.append('defs').append('marker')
      .attr('id', 'arrowhead')
      .attr('viewBox', '-0 -5 10 10')
      .attr('refX', 18)
      .attr('refY', 0)
      .attr('orient', 'auto')
      .attr('markerWidth', 7)
      .attr('markerHeight', 7)
      .append('path')
      .attr('d', 'M 0,-5 L 10,0 L 0,5')
      .attr('fill', '#6B7280');

    const simulation = forceSimulation(simNodes as SimulationNodeDatum[])
      .force('link', forceLink(allLinks)
        .id((d: any) => d.name)
        .distance((l: any) => {
          if (l.kind === 'contains') return 70;   // 大→子应该近
          if (l.kind === 'next') return 130;
          return 180;                              // 横向可远
        })
        .strength((l: any) => {
          if (l.kind === 'contains') return 1.0;   // 强绑定
          if (l.kind === 'next') return 0.7;
          return 0.2;                              // 横向弱
        })
      )
      .force('charge', forceManyBody().strength((d: any) => d.is_leaf ? -200 : -900))
      .force('center', forceCenter(width / 2, height / 2))
      .force('collision', forceCollide().radius((d: any) => getRadius(d as KpNode) + 8));

    // CONTAINS 边（最底层，浅色粗线，视觉上"归属"）
    const containsLink = container.append('g')
      .attr('class', 'contains-links')
      .selectAll('line')
      .data(containsLinks)
      .join('line')
      .attr('stroke', '#E5E7EB')
      .attr('stroke-width', 4)
      .attr('opacity', 0.5);

    // RELATED_TO 边（虚线）
    const relLink = container.append('g')
      .attr('class', 'related-links')
      .selectAll('line')
      .data(relLinks)
      .join('line')
      .attr('stroke', '#B8B4E8')
      .attr('stroke-width', 1.3)
      .attr('stroke-dasharray', '4 4')
      .attr('opacity', 0.65);

    // NEXT_OF 边（实线+箭头）
    const mainLink = container.append('g')
      .attr('class', 'main-links')
      .selectAll('line')
      .data(mainLinks)
      .join('line')
      .attr('stroke', '#9CA3AF')
      .attr('stroke-width', 1.8)
      .attr('marker-end', 'url(#arrowhead)');

    // 节点组
    const node = container.append('g')
      .selectAll('g')
      .data(simNodes)
      .join('g')
      .style('cursor', 'pointer')
      .on('click', (event: any, d: any) => {
        // 拖拽后触发的 click 会被 dragEnd 抑制，纯点击才走 onNodeClick
        if (!event.defaultPrevented && onNodeClick) {
          onNodeClick(d as KpNode);
        }
      })
      .call(
        d3drag<SVGGElement, any>()
          .on('start', (event: any, d: any) => {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on('drag', (event: any, d: any) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on('end', (event: any, d: any) => {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          }) as any,
      );

    // 节点圆
    node.append('circle')
      .attr('r', (d: any) => getRadius(d as KpNode))
      .attr('fill', (d: any) => {
        if (d.is_leaf) {
          // 子节点：按类型着色，略浅
          return TYPE_COLORS[d.kp_type] || '#8B93B0';
        }
        if (d.mastery !== undefined) return getMasteryColor(d.mastery);
        return TYPE_COLORS[d.kp_type] || '#15A877';
      })
      .attr('stroke', (d: any) => d.is_leaf ? '#fff' : '#fff')
      .attr('stroke-width', (d: any) => d.is_leaf ? 1.5 : 3)
      .attr('opacity', (d: any) => d.is_leaf ? 0.8 : 1)
      .attr('filter', 'drop-shadow(0 2px 4px rgba(0,0,0,0.15))');

    // 节点文字（大节点粗字大字，子节点小字）
    node.append('text')
      .text((d: any) => d.name)
      .attr('text-anchor', 'middle')
      .attr('dy', (d: any) => getRadius(d as KpNode) + (d.is_leaf ? 12 : 16))
      .attr('font-size', (d: any) => d.is_leaf ? '10px' : '13px')
      .attr('fill', (d: any) => d.is_leaf ? '#6B7280' : '#111827')
      .attr('font-weight', (d: any) => d.is_leaf ? '400' : '700')
      .style('pointer-events', 'none');

    // Tooltip
    node.append('title')
      .text((d: any) => {
        const tag = d.is_leaf ? '🔹 子知识点' : '📚 主题';
        const parts = [
          `${tag} · ${d.name}`,
          d.parent ? `所属：${d.parent}` : null,
          `难度：${d.difficulty}`,
          `类型：${d.kp_type}`,
          !d.is_leaf ? `考点频率：${d.exam_frequency}` : null,
          d.description ? `简介：${d.description}` : null,
          d.mastery !== undefined ? `掌握度：${d.mastery}%` : null,
        ].filter(Boolean);
        return parts.join('\n');
      });

    simulation.on('tick', () => {
      containsLink
        .attr('x1', (d: any) => d.source.x)
        .attr('y1', (d: any) => d.source.y)
        .attr('x2', (d: any) => d.target.x)
        .attr('y2', (d: any) => d.target.y);

      relLink
        .attr('x1', (d: any) => d.source.x)
        .attr('y1', (d: any) => d.source.y)
        .attr('x2', (d: any) => d.target.x)
        .attr('y2', (d: any) => d.target.y);

      mainLink
        .attr('x1', (d: any) => d.source.x)
        .attr('y1', (d: any) => d.source.y)
        .attr('x2', (d: any) => d.target.x)
        .attr('y2', (d: any) => d.target.y);

      node.attr('transform', (d: any) => `translate(${d.x},${d.y})`);
    });

    return () => {
      simulation.stop();
    };
  }, [nodes, edges, relatedEdges, containsEdges, width, height]);

  if (nodes.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-[var(--text-tertiary)] text-sm">
        暂无知识图谱数据
      </div>
    );
  }

  return (
    <svg
      ref={svgRef}
      width="100%"
      viewBox={`0 0 ${width} ${height}`}
      style={{ maxWidth: '100%', height: 'auto' }}
      className="bg-white rounded-xl"
    />
  );
}
