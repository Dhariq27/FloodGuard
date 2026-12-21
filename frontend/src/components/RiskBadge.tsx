import React from 'react';
import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import type { RiskLevel } from '../types/floodguard';

interface RiskBadgeProps {
  level: RiskLevel;
  label?: string;
  size?: 'sm' | 'md' | 'lg';
}

const STYLES: Record<RiskLevel, { bg: string; text: string; border: string; Icon: typeof CheckCircle2 }> = {
  Low: {
    bg: 'bg-[#E8F5E9]',
    text: 'text-[#2E7D32]',
    border: 'border-[#A5D6A7]',
    Icon: CheckCircle2,
  },
  Medium: {
    bg: 'bg-[#FFF8E1]',
    text: 'text-[#8C5B00]',
    border: 'border-[#F9A825]',
    Icon: AlertTriangle,
  },
  High: {
    bg: 'bg-[#FFEBEE]',
    text: 'text-[#C62828]',
    border: 'border-[#EF9A9A]',
    Icon: ShieldAlert,
  },
};

export const RiskBadge: React.FC<RiskBadgeProps> = ({ level, label, size = 'md' }) => {
  const { bg, text, border, Icon } = STYLES[level];
  const sizeCls =
    size === 'sm'
      ? 'px-2.5 py-0.5 text-xs gap-1'
      : size === 'lg'
        ? 'px-4 py-1.5 text-base font-bold gap-2'
        : 'px-3 py-1 text-xs font-semibold gap-1.5';
  const iconCls = size === 'sm' ? 'w-3.5 h-3.5' : size === 'lg' ? 'w-5 h-5' : 'w-4 h-4';

  return (
    <span
      className={`inline-flex items-center rounded-full border ${bg} ${text} ${border} ${sizeCls} whitespace-nowrap`}
    >
      <Icon className={iconCls} aria-hidden="true" />
      <span>{label ?? `${level} Risk`}</span>
    </span>
  );
};
