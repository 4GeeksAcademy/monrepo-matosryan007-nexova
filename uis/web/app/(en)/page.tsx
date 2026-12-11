import HomePage from '@/components/public/HomePage';
import { publicMetadata } from '@/lib/public/metadata';

export const metadata = publicMetadata('en', 'home');

export default function Home() {
  return <HomePage locale="en" />;
}
