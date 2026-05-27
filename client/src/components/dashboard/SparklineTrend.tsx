'use client';

import type { DailyTotal } from '@/types/dashboard';
import { formatCurrency } from '@/lib/utils';

interface SparklineTrendProps {
  data: DailyTotal[];
  height?: number;
}

export function SparklineTrend({ data, height = 80 }: SparklineTrendProps) {
  if (!data || data.length === 0) {
    return (
      <p className="text-tertiary text-xs text-center py-4">No trend data available</p>
    );
  }

  const width = 300;
  const padding = 4;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;

  const values = data.map((d) => d.total);
  const maxVal = Math.max(...values, 1);
  const minVal = Math.min(...values, 0);
  const range = maxVal - minVal || 1;

  const points = data.map((d, i) => ({
    x: padding + (i / Math.max(data.length - 1, 1)) * chartWidth,
    y: padding + chartHeight - ((d.total - minVal) / range) * chartHeight,
  }));

  // Line path
  const linePath = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`)
    .join(' ');

  // Fill area path (closed polygon under the line)
  const fillPath = [
    linePath,
    `L ${points[points.length - 1].x} ${height - padding}`,
    `L ${points[0].x} ${height - padding}`,
    'Z',
  ].join(' ');

  const currentValue = values[values.length - 1];

  return (
    <div className="flex flex-col items-center gap-1">
      <svg
        width="100%"
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        preserveAspectRatio="none"
      >
        {/* Fill area */}
        <path d={fillPath} fill="rgba(217,168,100,0.08)" />
        {/* Line */}
        <path
          d={linePath}
          fill="none"
          stroke="#d9a864"
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </svg>
      <p className="font-mono text-sm text-secondary">
        Today: {formatCurrency(currentValue)}
      </p>
    </div>
  );
}
