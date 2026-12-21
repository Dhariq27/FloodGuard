import React from 'react';

interface LogoProps {
  variant?: 'light' | 'dark';
  compact?: boolean;
}

export const FloodGuardLogo: React.FC<LogoProps> = ({ variant = 'light', compact = false }) => {
  const textColor = variant === 'light' ? 'text-white' : 'text-[#102A43]';
  const subColor = variant === 'light' ? 'text-[#9FB3C8]' : 'text-[#486581]';

  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="w-9 h-9 rounded-lg bg-[#176B87] flex items-center justify-center shadow-sm border border-white/15 shrink-0">
        <svg viewBox="0 0 24 24" className="w-5 h-5" fill="none" aria-hidden="true">
          <path
            d="M12 2.5L4.5 5.8v5.5c0 4.6 3.2 8.8 7.5 10.2 4.3-1.4 7.5-5.6 7.5-10.2V5.8L12 2.5z"
            stroke="#FFFFFF"
            strokeWidth="1.75"
            strokeLinejoin="round"
          />
          <path
            d="M6.8 12.6c1.1 0 1.4-1.2 2.6-1.2s1.5 1.2 2.6 1.2 1.4-1.2 2.6-1.2 1.5 1.2 2.6 1.2"
            stroke="#7FDBDA"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
          <path
            d="M7.8 15.8c.9 0 1.2-.9 2.1-.9s1.2.9 2.1.9 1.2-.9 2.1-.9 1.2.9 2.1.9"
            stroke="#FFFFFF"
            strokeWidth="1.5"
            strokeLinecap="round"
            opacity="0.9"
          />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className={`font-display font-bold text-[17px] tracking-tight ${textColor}`}>
            FloodGuard
          </div>
          <div className={`text-[10.5px] font-medium tracking-wide uppercase ${subColor}`}>
            Chennai Flood Intelligence
          </div>
        </div>
      )}
    </div>
  );
};
