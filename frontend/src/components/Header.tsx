'use client';

import { Menu, Heart, Flame, Gem } from './Icons';

interface HeaderProps {
  onMenuClick?: () => void;
  level?: number;
  currentExp?: number;
  maxExp?: number;
  lives?: number;
  streak?: number;
  gems?: number;
}

export default function Header({
  onMenuClick,
  level = 12,
  currentExp = 2450,
  maxExp = 3000,
  lives = 5,
  streak = 7,
  gems = 1280,
}: HeaderProps) {
  const progressPercent = (currentExp / maxExp) * 100;

  return (
    <header className="fixed top-0 left-0 right-0 z-40 h-16 bg-white border-b border-[var(--border-neutral-l1)] px-4 flex items-center justify-between">
      <button
        onClick={onMenuClick}
        className="w-10 h-10 flex items-center justify-center rounded-lg hover:bg-[var(--bg-base-secondary)] transition-colors"
        aria-label="打开菜单"
      >
        <Menu className="w-6 h-6 text-[var(--text-default)]" />
      </button>

      <div className="flex-1 max-w-xs mx-4 flex items-center gap-3">
        <span className="text-sm font-semibold text-[var(--text-brand)] whitespace-nowrap">
          L{level}
        </span>
        <div className="flex-1 h-3 bg-[var(--bg-base-tertiary)] rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{
              width: `${progressPercent}%`,
              backgroundColor: 'var(--bg-brand)',
            }}
          />
        </div>
        <span className="text-xs text-[var(--text-tertiary)] whitespace-nowrap">
          {currentExp}/{maxExp}
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-1">
          <Heart className="w-6 h-6 fill-[#E8463A] text-[#E8463A]" />
          <span className="text-sm font-semibold text-[var(--text-default)]">{lives}</span>
        </div>

        <div className="flex items-center gap-1">
          <Flame className="w-6 h-6 text-[#FEA900]" />
          <span className="text-sm font-semibold text-[var(--text-default)]">{streak}</span>
        </div>

        <div className="flex items-center gap-1">
          <Gem className="w-6 h-6 text-[#3F85FF]" />
          <span className="text-sm font-semibold text-[var(--text-default)]">{gems}</span>
        </div>
      </div>
    </header>
  );
}
