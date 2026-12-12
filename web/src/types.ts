export type VerbForms = {
  past: string;
  present: string;
  imperative: string;
  active_participle: string;
  verbal_noun: string;
};

// The bracketed form the booklet prints after a word: "أُنْثَى (إِنَاث)" -> plural إِنَاث.
export type AsideKind = 'plural' | 'dual' | 'feminine' | 'variant' | 'breakdown' | 'usage';
export type Aside = { kind: AsideKind; text: string };

// One entry of vocab.json, as built by scripts/build_vocab.py.
export type Word = {
  id: number;
  arabic: string; // the word itself, without the bracketed form
  aside?: Aside;
  english: string;
  urdu: string | null;
  grammatical_info: string;
  frequency: number | null;
  category: string;
  page: number;
  forms?: VerbForms;
  // What the booklet prints differently (likely misprints): verb forms or the English gloss.
  // `forms` and `english` hold the corrected text.
  printed?: Partial<VerbForms> & { english?: string };
};

export type Grade = 'again' | 'good' | 'easy';

export type SrsState = {
  box: number;
  due: number;
  reviews: number;
  lapses: number;
  lastReviewed: number;
};

export type SrsMap = Record<number, SrsState>;

export type Language = 'english' | 'urdu';
