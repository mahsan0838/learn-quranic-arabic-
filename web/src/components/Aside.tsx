import type { Aside as AsideData, AsideKind } from '../types';

const LABELS: Record<AsideKind, string> = {
  plural: 'plural',
  dual: 'dual',
  feminine: 'feminine',
  variant: 'also',
  breakdown: 'from',
  usage: 'with',
};

// The bracketed form printed after a word in the booklet, shown small under the word.
export function Aside({ aside, className = '' }: { aside?: AsideData; className?: string }) {
  if (!aside) return null;
  return (
    <span className={`aside ${className}`} dir="ltr">
      <span className="aside-k">{LABELS[aside.kind]}</span>
      <bdi className="arabic aside-ar" lang="ar" dir="rtl">
        {aside.text}
      </bdi>
    </span>
  );
}
