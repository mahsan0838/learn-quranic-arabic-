import type { VerbForms } from '../types';

const LABELS: [keyof VerbForms, string][] = [
  ['past', 'Past'],
  ['present', 'Present'],
  ['imperative', 'Command'],
  ['active_participle', 'Doer'],
  ['verbal_noun', 'Noun'],
];

// The five forms the booklet lists for each verb. `printed` holds forms the booklet
// prints differently (likely misprints); the standard form is shown, the printed one below it.
export function WordForms({
  forms,
  printed,
  compact = false,
}: {
  forms: VerbForms;
  printed?: Partial<VerbForms>;
  compact?: boolean;
}) {
  return (
    <dl className={`forms${compact ? ' forms--compact' : ''}`}>
      {LABELS.map(([key, label]) => (
        <div key={key}>
          <dt>{label}</dt>
          <dd className="arabic" lang="ar">
            {forms[key]}
          </dd>
          {!compact && printed?.[key] && (
            <dd className="forms-printed" title="The booklet prints this form differently; the standard form is shown above.">
              booklet: <bdi className="arabic" lang="ar" dir="rtl">{printed[key]}</bdi>
            </dd>
          )}
        </div>
      ))}
    </dl>
  );
}
