/**
 * PySage100 mark: an original design (stacked ledger rows inside a bracket),
 * deliberately unrelated to any Sage logo.
 */
export function LogoMark({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect x="1" y="1" width="30" height="30" rx="8" fill="#0b3d2a" />
      <path d="M10 8H7.5v16H10" fill="none" stroke="#5fd39a" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M22 8h2.5v16H22" fill="none" stroke="#5fd39a" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="12" y="10" width="8" height="2.4" rx="1.2" fill="#ffffff" />
      <rect x="12" y="14.8" width="8" height="2.4" rx="1.2" fill="#5fd39a" />
      <rect x="12" y="19.6" width="5" height="2.4" rx="1.2" fill="#ffffff" />
    </svg>
  );
}
