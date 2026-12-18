// Every call to the /inventory endpoints lives here; no component calls fetch directly.
// It reuses the backoffice `request()`, so these calls get the same behaviour for free:
//  * the Bearer token is attached; a 401 clears it, and the app shell then redirects to /login;
//  * failures become an ApiError with a message that is safe to show (4xx: the plain text our API
//    wrote, e.g. "Insufficient stock for asset ..."; 5xx and network failures: fixed friendly text).
import { readJson } from '../errors';
import { request } from './api';
import type { Asset, AssetEntry, AssetExit, NewEntry, NewExit, Orders } from './inventoryTypes';

const JSON_HEADERS = { 'Content-Type': 'application/json' };

export async function listAssets(signal?: AbortSignal): Promise<Asset[]> {
  return readJson(await request('/inventory/products', { signal }));
}

export async function getAsset(id: number, signal?: AbortSignal): Promise<Asset> {
  return readJson(await request(`/inventory/products/${id}`, { signal }));
}

/** Register a delivery. Adds stock. */
export async function registerEntry(body: NewEntry, signal?: AbortSignal): Promise<AssetEntry> {
  const res = await request('/inventory/orders/inbound', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return readJson(res);
}

/** Register an allocation or consumption. Removes stock; the API answers 400 if it would exceed what is available. */
export async function registerExit(body: NewExit, signal?: AbortSignal): Promise<AssetExit> {
  const res = await request('/inventory/orders/outbound', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return readJson(res);
}

export async function listOrders(signal?: AbortSignal): Promise<Orders> {
  return readJson(await request('/inventory/orders', { signal }));
}
