import { CONTACT, SITE_URL, type Locale } from '@/lib/public/content';
import Hero from '@/components/public/Hero';
import Layout from '@/components/public/Layout';
import ServicesSection from '@/components/public/ServicesSection';
import WhySection from '@/components/public/WhySection';

const organizationSchema = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: 'Nexova',
  description: 'Human resources consulting and talent acquisition',
  url: SITE_URL,
  foundingDate: '2011',
  address: [
    { '@type': 'PostalAddress', addressCountry: 'ES', addressLocality: 'Valencia', addressRegion: 'Comunidad Valenciana' },
    { '@type': 'PostalAddress', addressCountry: 'US', addressLocality: 'Miami', addressRegion: 'Florida' },
  ],
  contactPoint: {
    '@type': 'ContactPoint',
    telephone: '+34-960-123-456',
    contactType: 'customer service',
    availableLanguage: ['Spanish', 'English'],
  },
  sameAs: [CONTACT.linkedin, CONTACT.instagram],
};

export default function HomePage({ locale }: { locale: Locale }) {
  return (
    <Layout locale={locale} page="home">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(organizationSchema) }} />
      <Hero locale={locale} />
      <ServicesSection locale={locale} />
      <WhySection locale={locale} />
    </Layout>
  );
}
