'use client';

interface BudgetRingProps {
  totalBudget: number;
  totalSpent: number;
}

export function BudgetRing({ totalBudget, totalSpent }: BudgetRingProps) {
  const percentage = totalBudget > 0 ? (totalSpent / totalBudget) * 100 : 0;
  const clampedPct = Math.min(percentage, 100);

  // Color based on percentage thresholds
  let strokeColor: string;
  if (percentage > 90) {
    strokeColor = '#e08a7a'; // danger coral
  } else if (percentage >= 75) {
    strokeColor = '#f0c97a'; // warning amber
  } else {
    strokeColor = '#7fc99a'; // success green
  }

  const radius = 62;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clampedPct / 100) * circumference;

  return (
    <div className="flex flex-col items-center">
      <svg width={160} height={160} viewBox="0 0 160 160">
        {/* Background circle */}
        <circle
          cx="80"
          cy="80"
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.06)"
          strokeWidth={12}
        />
        {/* Foreground arc */}
        <circle
          cx="80"
          cy="80"
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth={12}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          transform="rotate(-90 80 80)"
          className="transition-all duration-700 ease-out"
        />
        {/* Center percentage */}
        <text
          x="80"
          y="74"
          textAnchor="middle"
          className="font-mono"
          fill="#e8e6e1"
          fontSize="28"
        >
          {Math.round(percentage)}%
        </text>
        {/* Subtitle */}
        <text
          x="80"
          y="96"
          textAnchor="middle"
          fill="rgba(232,230,225,0.4)"
          fontSize="11"
        >
          of budget
        </text>
      </svg>
    </div>
  );
}
