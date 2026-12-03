// Filters live in the page URL so a search can be bookmarked or sent to someone.

import type { Currency, SearchFilters, Sort } from './types';

export const SORTS: { value: Sort; label: string }[] = [
  { value: 'newest', label: 'Newest' },
  { value: 'price_asc', label: 'Price: low to high' },
  { value: 'price_desc', label: 'Price: high to low' },
  { value: 'price_m2_asc', label: 'Price per m²: low to high' },
];

export const DEFAULT_FILTERS: SearchFilters = {
  city: 'tbilisi',
  districts: [],
  subdistricts: [],
  price: { currency: 'USD' },
  rooms: [],
  area: {},
  floor: {},
  notFirstFloor: false,
  notLastFloor: false,
  furnished: null,
  sort: 'newest',
  page: 1,
};

function num(v: string | null): number | undefined {
  if (v === null || v.trim() === '') return undefined;
  const n = Number(v);
  return Number.isFinite(n) && n >= 0 ? n : undefined;
}

function nums(v: string | null): number[] {
  if (!v) return [];
  return [...new Set(v.split(',').map(Number).filter((n) => Number.isInteger(n) && n > 0))].sort((a, b) => a - b);
}

export function filtersFromParams(params: URLSearchParams): SearchFilters {
  const currency: Currency = params.get('currency') === 'GEL' ? 'GEL' : 'USD';
  const sort = SORTS.some((s) => s.value === params.get('sort')) ? (params.get('sort') as Sort) : 'newest';
  const furnished = params.get('furnished');
  return {
    city: params.get('city') || DEFAULT_FILTERS.city,
    districts: nums(params.get('districts')),
    subdistricts: nums(params.get('subdistricts')),
    price: { min: num(params.get('priceMin')), max: num(params.get('priceMax')), currency },
    rooms: nums(params.get('rooms')).filter((r) => r <= 5),
    area: { min: num(params.get('areaMin')), max: num(params.get('areaMax')) },
    floor: { min: num(params.get('floorMin')), max: num(params.get('floorMax')) },
    notFirstFloor: params.get('notFirstFloor') === '1',
    notLastFloor: params.get('notLastFloor') === '1',
    furnished: furnished === 'yes' ? true : furnished === 'no' ? false : null,
    sort,
    page: Math.max(1, Math.min(50, Math.trunc(num(params.get('page')) ?? 1))),
  };
}

export function filtersToParams(f: SearchFilters): URLSearchParams {
  const p = new URLSearchParams();
  const set = (k: string, v: string | number | undefined | null) => {
    if (v !== undefined && v !== null && v !== '') p.set(k, String(v));
  };
  set('city', f.city);
  if (f.districts.length) set('districts', f.districts.join(','));
  if (f.subdistricts.length) set('subdistricts', f.subdistricts.join(','));
  set('priceMin', f.price.min);
  set('priceMax', f.price.max);
  if (f.price.currency !== 'USD') set('currency', f.price.currency);
  if (f.rooms.length) set('rooms', f.rooms.join(','));
  set('areaMin', f.area.min);
  set('areaMax', f.area.max);
  set('floorMin', f.floor.min);
  set('floorMax', f.floor.max);
  if (f.notFirstFloor) set('notFirstFloor', 1);
  if (f.notLastFloor) set('notLastFloor', 1);
  if (f.furnished !== null) set('furnished', f.furnished ? 'yes' : 'no');
  if (f.sort !== 'newest') set('sort', f.sort);
  if (f.page > 1) set('page', f.page);
  return p;
}
