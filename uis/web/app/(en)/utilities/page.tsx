import type { Metadata } from 'next';
import CandidateUtilities from '@/components/demo/CandidateUtilities';

export const metadata: Metadata = {
  title: 'Nexova Candidate Utilities',
  description: 'Interactive test page for Nexova candidate management utilities (Milestone 2).',
  robots: { index: false },
};

export default function UtilitiesPage() {
  return <CandidateUtilities />;
}
