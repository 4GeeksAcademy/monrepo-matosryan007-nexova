import HomePage from '@/components/public/HomePage';
import { publicMetadata } from '@/lib/public/metadata';

export const metadata = publicMetadata('es', 'home');

export default function SpanishHomePage() {
  return <HomePage locale="es" />;
}
