import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/manrope';
import '@fontsource/cormorant-garamond/latin-500.css';
import '@fontsource/cormorant-garamond/latin-500-italic.css';
import '@fontsource/cormorant-garamond/latin-600.css';
// Full per-weight files, not the arabic-only ones: arabic-*.css declares no
// unicode-range, so brackets, '+' and '.' were drawn from the Arabic subset,
// whose bracket glyphs don't mirror in RTL text (`أُنْثَى (إِنَاث)` showed with
// the opening bracket reversed). 400.css/700.css give each subset its range.
import '@fontsource/amiri/400.css';
import '@fontsource/amiri/700.css';
import '@fontsource/reem-kufi/arabic-500.css';
import '@fontsource/reem-kufi/arabic-600.css';
import './styles/tokens.css';
import './styles/base.css';
import './styles/ui.css';
import './styles/pages.css';
import { App } from './App';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
