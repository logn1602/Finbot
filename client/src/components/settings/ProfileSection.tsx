import { Card } from '@/components/ui/Card';

interface ProfileSectionProps {
  email: string;
}

export function ProfileSection({ email }: ProfileSectionProps) {
  return (
    <Card accent>
      <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans">
        Signed in as
      </p>
      <p className="font-mono text-primary text-sm mt-1">{email}</p>
    </Card>
  );
}
