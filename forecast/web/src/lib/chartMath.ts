export type FanRange = '1M' | '3M' | '6M' | '1Y';

export const FAN_RANGE_DAYS: Record<FanRange, number> = {
  '1M': 21,
  '3M': 63,
  '6M': 126,
  '1Y': 252,
};

export function clamp(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.min(max, Math.max(min, value));
}

export function makeTicks(minV: number, maxV: number, count: number): number[] {
  const span = maxV - minV;
  if (!Number.isFinite(span) || span <= 0 || count <= 0) {
    return Number.isFinite(minV) ? [minV] : [];
  }
  const rough = span / count;
  const pow = Math.pow(10, Math.floor(Math.log10(rough)));
  const frac = rough / pow;
  const mult = frac <= 1.2 ? 1 : frac <= 2.5 ? 2 : frac <= 5.5 ? 5 : 10;
  const step = mult * pow;
  const out: number[] = [];
  for (
    let v = Math.ceil(minV / step) * step;
    v <= maxV + step * 1e-6;
    v += step
  ) {
    if (Number.isFinite(v)) {
      out.push(v);
    }
  }
  return out;
}

export function buildPolylinePath(
  points: Array<{ x: number; y: number | null }>,
): string {
  const parts: string[] = [];
  let active = false;
  for (const pt of points) {
    if (
      pt.y === null ||
      !Number.isFinite(pt.x) ||
      !Number.isFinite(pt.y)
    ) {
      active = false;
      continue;
    }
    parts.push(`${active ? 'L' : 'M'}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`);
    active = true;
  }
  return parts.join(' ');
}

export function buildBandPolygonPath(
  upper: Array<{ x: number; y: number }>,
  lower: Array<{ x: number; y: number }>,
): string {
  if (upper.length === 0 || lower.length === 0) return '';
  const allValid = [...upper, ...lower].every(
    (p) => Number.isFinite(p.x) && Number.isFinite(p.y),
  );
  if (!allValid) return '';
  const top = upper.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`);
  const bot = lower
    .slice()
    .reverse()
    .map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`);
  return `M${top.join(' L')} L${bot.join(' L')} Z`;
}
