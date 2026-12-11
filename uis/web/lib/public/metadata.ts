import type { Metadata } from 'next';
import { SITE_URL, content, paths, type Locale } from './content';

/** Per-page SEO metadata (replaces the legacy <Seo> component). Titles are "<title> | Nexova". */
export function publicMetadata(locale: Locale, page: 'home' | 'talent'): Metadata {
  const c = content[locale][page === 'home' ? 'home' : 'talent'];
  const ogTitle = page === 'home' && 'heading' in c ? c.heading : c.title;
  const url = (l: Locale) => `${SITE_URL}${paths[l][page]}`;
  return {
    title: { absolute: `${c.title} | Nexova` },
    description: c.description,
    openGraph: { type: 'website', title: `${ogTitle} | Nexova`, description: c.description },
    alternates: {
      canonical: url(locale),
      languages: { en: url('en'), es: url('es'), 'x-default': url('en') },
    },
  };
}
