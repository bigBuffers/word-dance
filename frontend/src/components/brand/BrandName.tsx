import { zh } from '@/i18n/zh';

export function BrandName() {
  return (
    <>
      <img width="34" height="34" src="/favicon.svg" alt={zh.app.mascot} title={zh.app.mascot} aria-hidden="true" />
      {zh.app.name}
    </>
  );
}
