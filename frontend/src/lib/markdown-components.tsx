'use client';

import React from 'react';

/**
 * 自定义 ReactMarkdown 组件映射。所有 assistant 消息（聊天窗、AI 讲解、报告）
 * 都用这套渲染器，保证格式一致：
 * - 普通链接：品牌色带下划线
 * - B 站视频链接：渲染成带图标的可点卡片，视觉上明显
 * - 代码块、引用、标题、列表、加粗：统一样式
 */

function isBilibiliUrl(href?: string): boolean {
  if (!href) return false;
  return /^https?:\/\/(www\.)?bilibili\.com\//i.test(href);
}

function extractTextFromChildren(children: React.ReactNode): string {
  if (typeof children === 'string') return children;
  if (Array.isArray(children)) return children.map(extractTextFromChildren).join('');
  if (React.isValidElement(children)) {
    const props = children.props as { children?: React.ReactNode };
    return extractTextFromChildren(props.children);
  }
  return '';
}

export const markdownComponents = {
  a: ({ href, children }: { href?: string; children?: React.ReactNode }) => {
    if (isBilibiliUrl(href)) {
      const title = extractTextFromChildren(children) || 'B 站视频';
      return (
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="group inline-flex items-center gap-2 my-1 px-3 py-2 rounded-xl border-2 border-[#FB7299]/30 bg-gradient-to-r from-[#FB7299]/8 to-[#FF9CB0]/8 hover:border-[#FB7299] hover:shadow-md transition-all no-underline max-w-full"
        >
          <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#FB7299] to-[#FF9CB0] flex items-center justify-center text-white text-base flex-shrink-0">
            📺
          </span>
          <span className="flex-1 min-w-0 flex flex-col leading-tight">
            <span className="text-sm font-semibold text-[#374151] group-hover:text-[#FB7299] transition-colors break-all">
              {title}
            </span>
            <span className="text-[11px] text-[#FB7299] font-medium mt-0.5">
              🎥 B 站 · 点击观看 →
            </span>
          </span>
        </a>
      );
    }
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="text-[var(--text-brand)] underline break-all"
      >
        {children}
      </a>
    );
  },
  code: ({ className, children, ...props }: { className?: string; children?: React.ReactNode }) => {
    const isBlock = /language-/.test(className || '');
    if (isBlock) {
      return (
        <pre className="bg-[var(--bg-base-tertiary)] rounded-lg p-3 my-2 overflow-x-auto text-xs">
          <code {...props} className={className}>{children}</code>
        </pre>
      );
    }
    return <code className="bg-[var(--bg-base-tertiary)] px-1 py-0.5 rounded text-[13px] font-mono">{children}</code>;
  },
  blockquote: ({ children }: { children?: React.ReactNode }) => (
    <blockquote className="border-l-4 border-[var(--bg-brand)]/40 pl-3 my-2 text-[var(--text-secondary)] italic">
      {children}
    </blockquote>
  ),
  h1: ({ children }: { children?: React.ReactNode }) => <h1 className="text-base font-bold mt-3 mb-2">{children}</h1>,
  h2: ({ children }: { children?: React.ReactNode }) => <h2 className="text-base font-bold mt-3 mb-1.5">{children}</h2>,
  h3: ({ children }: { children?: React.ReactNode }) => <h3 className="text-sm font-bold mt-2.5 mb-1">{children}</h3>,
  ul: ({ children }: { children?: React.ReactNode }) => <ul className="list-disc pl-5 my-1.5 space-y-0.5">{children}</ul>,
  ol: ({ children }: { children?: React.ReactNode }) => <ol className="list-decimal pl-5 my-1.5 space-y-0.5">{children}</ol>,
  li: ({ children }: { children?: React.ReactNode }) => <li className="leading-relaxed">{children}</li>,
  p: ({ children }: { children?: React.ReactNode }) => <p className="my-1.5 leading-relaxed">{children}</p>,
  strong: ({ children }: { children?: React.ReactNode }) => <strong className="font-bold text-[var(--text-brand)]">{children}</strong>,
  hr: () => <hr className="my-3 border-[var(--border-neutral-l1)]" />,
};
