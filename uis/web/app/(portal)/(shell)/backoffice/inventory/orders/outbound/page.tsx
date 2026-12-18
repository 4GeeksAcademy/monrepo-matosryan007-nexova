import { Suspense } from 'react';
import InventoryOrderForm from '@/components/backoffice/InventoryOrderForm';

// The form reads ?asset=<id> (set by the buttons on the products page), so it sits inside Suspense.
export default function Page() {
  return <Suspense><InventoryOrderForm kind="outbound" /></Suspense>;
}
