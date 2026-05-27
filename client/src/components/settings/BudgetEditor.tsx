'use client';

import { useState } from 'react';
import { getCategoryIcon, formatCurrency } from '@/lib/utils';
import { CATEGORIES } from '@/lib/constants';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import type { BudgetDetail } from '@/types/dashboard';

interface BudgetEditorProps {
  budgets: BudgetDetail[];
  onUpdate: (category: string, limit: number) => Promise<void>;
}

export function BudgetEditor({ budgets, onUpdate }: BudgetEditorProps) {
  const [editingCategory, setEditingCategory] = useState<string | null>(null);
  const [editValue, setEditValue] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  const budgetMap = new Map((budgets ?? []).map((b) => [b.category, b]));

  const handleEdit = (category: string, currentLimit: number) => {
    setEditingCategory(category);
    setEditValue(String(currentLimit));
  };

  const handleCancel = () => {
    setEditingCategory(null);
    setEditValue('');
  };

  const handleSave = async (category: string) => {
    const limit = parseFloat(editValue);
    if (isNaN(limit) || limit < 0) return;

    setIsSaving(true);
    try {
      await onUpdate(category, limit);
      setEditingCategory(null);
      setEditValue('');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <Card>
      <p className="uppercase text-tertiary text-[0.68rem] tracking-wider font-sans mb-3">
        Budget Limits
      </p>
      <div className="space-y-3">
        {CATEGORIES.map((category) => {
          const budget = budgetMap.get(category);
          const currentLimit = budget?.budget ?? 0;
          const isEditing = editingCategory === category;

          return (
            <div key={category} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-sm">{getCategoryIcon(category)}</span>
                <span className="text-accent text-sm capitalize">{category}</span>
              </div>

              {isEditing ? (
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    value={editValue}
                    onChange={(e) => setEditValue(e.target.value)}
                    className="w-20 bg-surface-2 border border-border-strong rounded-lg px-2 py-1 text-primary font-mono text-sm outline-none focus:border-accent"
                    min={0}
                    autoFocus
                  />
                  <Button
                    variant="primary"
                    size="sm"
                    isLoading={isSaving}
                    onClick={() => handleSave(category)}
                  >
                    Save
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={handleCancel}
                    disabled={isSaving}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm text-secondary">
                    {formatCurrency(currentLimit)}
                  </span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleEdit(category, currentLimit)}
                  >
                    Edit
                  </Button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </Card>
  );
}
