import { zh } from '@/i18n/zh';

const favicon = document.querySelector('link[rel="icon"]')?.getAttribute('href') ?? '/favicon.svg';

export function BrandName() {
  return (
    <>
      <img width="34" height="34" src={favicon} alt={zh.app.mascot} title={zh.app.mascot} aria-hidden="true" />
      {zh.app.name}
    </>
  );
}
