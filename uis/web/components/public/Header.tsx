import Link from 'next/link';
import { content, paths, type Locale } from '@/lib/public/content';
import MobileMenu from './MobileMenu';

interface HeaderProps {
  locale: Locale;
  page: 'home' | 'talent';
}

const linkClass =
  'hover:text-teal-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-teal-700';

export default function Header({ locale, page }: HeaderProps) {
  const c = content[locale];

  const links = (
    <>
      <Link className={linkClass} href={paths[locale].home} aria-current={page === 'home' ? 'page' : undefined}>
        {c.nav.home}
      </Link>
      <Link className={linkClass} href={`${paths[locale].home}#services`}>
        {c.nav.services}
      </Link>
      <Link className={linkClass} href={paths[locale].talent} aria-current={page === 'talent' ? 'page' : undefined}>
        {c.nav.talent}
      </Link>
      <Link className={linkClass} href={`${paths[locale][page]}#contact`}>
        {c.nav.contact}
      </Link>
    </>
  );

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-5 px-5 py-5 sm:px-8">
        <Link className="text-2xl font-black tracking-tight text-teal-900" href={paths[locale].home}>
          Nexova<span className="text-amber-600">.</span>
        </Link>

        <nav aria-label={c.nav.label} className="hidden items-center gap-x-6 text-sm font-bold lg:flex">
          {links}
        </nav>

        <div className="flex items-center gap-5">
          <div role="group" className="flex gap-3 text-sm font-bold" aria-label={c.language}>
            <Link href={paths.en[page]} lang="en" hrefLang="en" aria-current={locale === 'en' ? 'page' : undefined}>EN</Link>
            <span aria-hidden="true">/</span>
            <Link href={paths.es[page]} lang="es" hrefLang="es" aria-current={locale === 'es' ? 'page' : undefined}>ES</Link>
          </div>

          <MobileMenu label={c.nav.label} menuLabel={c.nav.menu}>{links}</MobileMenu>
        </div>
      </div>
    </header>
  );
}
