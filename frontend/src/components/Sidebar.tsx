'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Home, Trophy, Book, Settings, User, X, ChevronLeft, Target, Zap } from './Icons';

interface SidebarProps {
  isOpen?: boolean;
  onClose?: () => void;
  activeItem?: string;
  onItemClick?: (item: string) => void;
  studentName?: string;
  studentLevel?: number;
}

const navItems = [
  { id: 'learn', label: '学习地图', icon: Home, href: '/' },
  { id: 'profile', label: '学习画像', icon: User, href: '/profile' },
  { id: 'graph', label: '知识图谱', icon: Target, href: '/graph' },
  { id: 'weekly', label: '周测评', icon: Zap, href: '/weekly' },
  { id: 'report', label: '学习报告', icon: Trophy, href: '/report' },
  { id: 'wrong', label: '错题本', icon: Book, href: '/wrong' },
  { id: 'settings', label: '设置', icon: Settings, href: '/settings' },
];

export default function Sidebar({
  isOpen = false,
  onClose,
  activeItem = 'learn',
  onItemClick,
  studentName = '学习者',
  studentLevel = 1,
}: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const router = useRouter();

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-40 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed top-0 left-0 h-full z-50 bg-white border-r border-[var(--border-neutral-l1)] flex flex-col transition-all duration-300
          ${isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
          ${collapsed ? 'w-20' : 'w-64'}
        `}
      >
        <div className="h-16 flex items-center justify-between px-4 border-b border-[var(--border-neutral-l1)]">
          {!collapsed && (
            <h1 className="text-xl font-bold text-[var(--text-brand)]">Python学习</h1>
          )}
          <div className="flex items-center gap-1">
            <button
              onClick={() => setCollapsed(!collapsed)}
              className="hidden lg:flex w-8 h-8 items-center justify-center rounded-lg hover:bg-[var(--bg-base-secondary)] transition-colors"
              aria-label={collapsed ? '展开侧边栏' : '收起侧边栏'}
            >
              <ChevronLeft className={`w-5 h-5 text-[var(--text-tertiary)] transition-transform ${collapsed ? 'rotate-180' : ''}`} />
            </button>
            <button
              onClick={onClose}
              className="lg:hidden w-8 h-8 flex items-center justify-center rounded-lg hover:bg-[var(--bg-base-secondary)] transition-colors"
              aria-label="关闭菜单"
            >
              <X className="w-5 h-5 text-[var(--text-tertiary)]" />
            </button>
          </div>
        </div>

        <nav className="flex-1 py-4 px-3 space-y-1 overflow-y-auto scrollbar-thin">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeItem === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onItemClick?.(item.id);
                  if (item.href) router.push(item.href);
                  onClose?.();
                }}
                className={`w-full flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200
                  ${isActive
                    ? 'bg-[var(--bg-brand)] text-white shadow-[var(--shadow-brand)]'
                    : 'text-[var(--text-secondary)] hover:bg-[var(--bg-base-secondary)] hover:text-[var(--text-default)]'
                  }
                  ${collapsed ? 'justify-center' : ''}
                `}
                title={collapsed ? item.label : undefined}
              >
                <Icon className={`w-6 h-6 flex-shrink-0 ${isActive ? 'text-white' : ''}`} />
                {!collapsed && (
                  <span className="font-medium">{item.label}</span>
                )}
              </button>
            );
          })}
        </nav>

        <div className={`p-4 border-t border-[var(--border-neutral-l1)] ${collapsed ? 'flex justify-center' : ''}`}>
          <div className={`flex items-center gap-3 ${collapsed ? '' : ''}`}>
            <div className="w-10 h-10 rounded-full bg-[var(--bg-brand-popup)] flex items-center justify-center flex-shrink-0">
              <User className="w-5 h-5 text-[var(--text-brand)]" />
            </div>
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-[var(--text-default)] truncate">{studentName}</p>
                <p className="text-xs text-[var(--text-tertiary)]">Lv.{studentLevel} Python进阶</p>
              </div>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}