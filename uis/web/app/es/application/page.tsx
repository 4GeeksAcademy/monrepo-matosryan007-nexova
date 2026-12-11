import TalentPage from '@/components/public/TalentPage';
import { publicMetadata } from '@/lib/public/metadata';

export const metadata = publicMetadata('es', 'talent');

export default function SpanishApplicationPage() {
  return <TalentPage locale="es" />;
}
