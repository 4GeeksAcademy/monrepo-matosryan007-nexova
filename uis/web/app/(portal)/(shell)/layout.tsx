import BackofficeShell from '@/components/backoffice/BackofficeShell';

/** Signed-in area: sidebar + auth gate. Covers /backoffice/* and /account/*. */
export default function ShellLayout({ children }: { children: React.ReactNode }) {
  return <BackofficeShell>{children}</BackofficeShell>;
}
