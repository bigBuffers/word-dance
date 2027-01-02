import '@/pwa/install';
import { installShell } from '@/pwa/shell';
import { StrictMode, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import App from '@/App';
import { warmLandingCode } from '@/tabCode';
import '@/components/ui/ui.css';
import '@/styles/global.css';

const container = document.getElementById('root');
if (!container) throw new Error('index.html is missing <div id="root">');

// Vite puts the base styles after the static splash for first paint. Restore
// their normal cascade order before any route appends its styles to <head>.
for (const link of document.body.querySelectorAll(':scope > link[rel="stylesheet"]')) document.head.append(link);

// The child auth effect starts /me before the first route's code can compete for a connection.
function Entry() {
  useEffect(warmLandingCode, []);
  return <App />;
}

createRoot(container).render(
  <StrictMode>
    <Entry />
  </StrictMode>,
);

if (import.meta.env.PROD) installShell();
