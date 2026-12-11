import TalentPage from '@/components/public/TalentPage';
import { publicMetadata } from '@/lib/public/metadata';

export const metadata = publicMetadata('en', 'talent');

export default function ApplicationPage() {
  return <TalentPage locale="en" />;
}
