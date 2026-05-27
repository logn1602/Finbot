export const CATEGORIES = [
  'food',
  'transport',
  'entertainment',
  'shopping',
  'bills',
  'health',
  'education',
  'other',
] as const;

export type Category = (typeof CATEGORIES)[number];

export const SUGGESTION_CHIPS: { icon: string; label: string }[] = [
  { icon: '💰', label: 'How much did I spend today?' },
  { icon: '📊', label: 'Am I within budget?' },
  { icon: '💡', label: 'Give me a savings tip' },
  { icon: '📈', label: 'How has my spending changed?' },
  { icon: '🔄', label: 'Compare this month to last month' },
];

export const CATEGORY_ICONS: Record<string, string> = {
  food: '🍔',
  transport: '🚗',
  entertainment: '🎬',
  shopping: '🛍️',
  bills: '📄',
  health: '💊',
  education: '📚',
  other: '📦',
};
