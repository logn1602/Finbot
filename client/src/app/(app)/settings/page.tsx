'use client';

import { useRouter } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';
import { useBudgets } from '@/hooks/useBudgets';
import { useToast } from '@/providers/ToastProvider';
import { signOut } from '@/lib/auth';
import { Spinner } from '@/components/ui/Spinner';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { ProfileSection } from '@/components/settings/ProfileSection';
import { BudgetEditor } from '@/components/settings/BudgetEditor';

export default function SettingsPage() {
  const { user } = useAuth();
  const { budgets, isLoading, updateBudget } = useBudgets();
  const { showToast } = useToast();
  const router = useRouter();

  const handleUpdateBudget = async (category: string, limit: number) => {
    try {
      await updateBudget(category, limit);
      showToast(`${category} budget updated`, 'success');
    } catch {
      showToast('Failed to update budget', 'error');
    }
  };

  const handleSignOut = async () => {
    await signOut();
    router.replace('/login');
  };

  return (
    <div className="px-4 py-4 space-y-4 overflow-y-auto">
      {/* Profile */}
      <ProfileSection email={user?.email ?? ''} />

      {/* Budget Editor */}
      {isLoading ? (
        <div className="flex justify-center py-8">
          <Spinner size="md" />
        </div>
      ) : (
        budgets && (
          <BudgetEditor
            budgets={budgets.categories ?? []}
            onUpdate={handleUpdateBudget}
          />
        )
      )}

      {/* About */}
      <Card>
        <p className="text-tertiary text-xs text-center">FinBot v1.0</p>
      </Card>

      {/* Sign Out */}
      <Button
        variant="danger"
        size="md"
        className="w-full"
        onClick={handleSignOut}
      >
        Sign out
      </Button>
    </div>
  );
}
