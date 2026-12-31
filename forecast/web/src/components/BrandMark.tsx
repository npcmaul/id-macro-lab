import { useId } from 'react';

interface BrandMarkProps {
  className?: string;
}

export function BrandMark({ className = '' }: BrandMarkProps) {
  const gradId = useId();

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="148 216 728 592"
      width="26"
      height="21"
      className={`shrink-0 ${className}`.trim()}
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <linearGradient id={gradId} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" style={{ stopColor: 'var(--fan-start)' }} />
          <stop offset="100%" style={{ stopColor: 'var(--fan-end)' }} />
        </linearGradient>
      </defs>
      <line
        x1="414"
        y1="340"
        x2="414"
        y2="470"
        style={{ stroke: 'var(--ink-2)' }}
        strokeWidth="16"
      />
      <line
        x1="610"
        y1="554"
        x2="610"
        y2="684"
        style={{ stroke: 'var(--muted)' }}
        strokeWidth="16"
      />
      <rect x="188" y="256" width="256" height="84" rx="42" fill={`url(#${gradId})`} />
      <rect x="384" y="470" width="256" height="84" rx="42" style={{ fill: 'var(--ink)' }} />
      <rect x="580" y="684" width="256" height="84" rx="42" style={{ fill: 'var(--muted)' }} />
    </svg>
  );
}
