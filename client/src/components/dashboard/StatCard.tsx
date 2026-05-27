import { Card } from '@/components/ui/Card';

interface StatCardProps {
  label: string;
  value: string;
  subtitle: string;
  accent?: boolean;
}

export function StatCard({ label, value, subtitle, accent = false }: StatCardProps) {
  return (
    <Card accent={accent}>
      <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans">
        {label}
      </p>
      <p className="font-mono text-3xl text-primary tracking-tight mt-1">
        {value}
      </p>
      <p className="text-secondary text-xs mt-1">{subtitle}</p>
    </Card>
  );
}
