// Inventory types, label tables and display rules (orm-BRIEFING.md, Milestone 5).
// Raw API codes are never rendered: always map through these tables.
export type AssetCategory = 'hardware' | 'peripherals' | 'office_supplies' | 'training_materials';
export type Office = 'Valencia' | 'Miami';
export type ExitType = 'allocation' | 'consumption';

export interface AssetSummary {
  id: number;
  name: string;
  sku: string;
  category: AssetCategory;
  office: Office;
}

/** `current_stock` is computed by the API (entries minus exits). It can be read, never sent. */
export interface Asset extends AssetSummary {
  current_stock: number;
}

export interface AssetEntry {
  id: number;
  asset: AssetSummary;
  quantity: number;
  supplier: string;
  office: Office;
  created_at: string;
  user_uuid: string;
}

export interface AssetExit {
  id: number;
  asset: AssetSummary;
  quantity: number;
  exit_type: ExitType;
  assigned_to: string | null;
  office: Office;
  created_at: string;
  user_uuid: string;
}

export interface Orders {
  entries: AssetEntry[];
  exits: AssetExit[];
}

/** Body of POST /inventory/orders/inbound. */
export interface NewEntry {
  asset_id: number;
  quantity: number;
  supplier: string;
  office: Office;
}

/** Body of POST /inventory/orders/outbound. `assigned_to` is required for an allocation and null for a consumption. */
export interface NewExit {
  asset_id: number;
  quantity: number;
  exit_type: ExitType;
  assigned_to: string | null;
  office: Office;
}

export const CATEGORIES: AssetCategory[] = ['hardware', 'peripherals', 'office_supplies', 'training_materials'];
export const OFFICES: Office[] = ['Valencia', 'Miami'];
export const EXIT_TYPES: ExitType[] = ['allocation', 'consumption'];

export const CATEGORY_LABELS: Record<AssetCategory, string> = {
  hardware: 'Hardware',
  peripherals: 'Peripherals',
  office_supplies: 'Office supplies',
  training_materials: 'Training materials',
};

export const EXIT_TYPE_LABELS: Record<ExitType, string> = {
  allocation: 'Allocation to an employee',
  consumption: 'Consumption',
};

/**
 * Stock-level thresholds (units on hand, same for every category):
 *   0        -> "out"     no units left; an exit is impossible
 *   1 to 5   -> "low"     reorder soon (about one week of laptop or mouse requests for a 120-person firm)
 *   6 or more-> "healthy"
 * One shared limit keeps the table easy to read; a per-category limit (e.g. paper reams vs laptops)
 * would be a later refinement and only needs this one function to change.
 */
export const LOW_STOCK_MAX = 5;
export type StockLevel = 'healthy' | 'low' | 'out';

export function stockLevel(units: number): StockLevel {
  if (units <= 0) return 'out';
  return units <= LOW_STOCK_MAX ? 'low' : 'healthy';
}

export const STOCK_LEVEL_LABELS: Record<StockLevel, string> = {
  healthy: 'In stock',
  low: 'Low stock',
  out: 'Out of stock',
};

/** The API sends UTC times without a zone marker; read them as UTC so the browser shows local time. */
export function parseApiDate(iso: string): Date {
  return new Date(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`);
}

export function formatApiDate(iso: string): string {
  return parseApiDate(iso).toLocaleString('en', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}
