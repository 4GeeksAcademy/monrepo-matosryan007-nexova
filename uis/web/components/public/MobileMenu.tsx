"use client";

import { useEffect, useRef, useState, type ReactNode } from 'react';

interface MobileMenuProps {
  label: string;
  menuLabel: string;
  children: ReactNode;
}

/**
 * React implementation of the former vanilla mobile-menu widget.
 */
export default function MobileMenu({ label, menuLabel, children }: MobileMenuProps) {
  const menuRef = useRef<HTMLDetailsElement>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    function closeOnOutsideClick(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) setOpen(false);
    }
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false);
        menuRef.current?.querySelector('summary')?.focus();
      }
    }
    function closeOnDesktop() {
      if (window.matchMedia('(min-width: 1024px)').matches) setOpen(false);
    }
    document.addEventListener('click', closeOnOutsideClick);
    document.addEventListener('keydown', closeOnEscape);
    const media = window.matchMedia('(min-width: 1024px)');
    media.addEventListener('change', closeOnDesktop);
    return () => {
      document.removeEventListener('click', closeOnOutsideClick);
      document.removeEventListener('keydown', closeOnEscape);
      media.removeEventListener('change', closeOnDesktop);
    };
  }, []);

  return (
    <details ref={menuRef} open={open} className="relative lg:hidden">
      <summary onClick={(event) => { event.preventDefault(); setOpen((value) => !value); }} className="flex min-h-11 cursor-pointer list-none items-center rounded-lg border border-slate-300 px-4 text-sm font-bold text-slate-800">
        {menuLabel}
      </summary>
      <nav
        aria-label={label}
        className="absolute right-0 z-40 mt-2 flex w-56 flex-col gap-4 rounded-xl border border-slate-200 bg-white p-5 text-sm font-bold shadow-lg"
      >
        <span onClick={() => setOpen(false)}>{children}</span>
      </nav>
    </details>
  );
}
