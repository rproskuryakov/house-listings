// Shapes shared with the Python search Worker (search/src/models.py and service.py).

export interface Listing {
  source: 'ssge' | 'myhome';
  source_id: string;
  url: string;
  title: string;
  poster_id: string | null;
  city_id: number | null;
  city: string | null;
  district_id: number | null;
  district: string | null;
  subdistrict_id: number | null;
  subdistrict: string | null;
  street: string | null;
  street_number: string | null;
  price_gel: number | null;
  price_usd: number | null;
  area_m2: number | null;
  rooms: number | null;
  bedrooms: number | null;
  floor: number | null;
  floors_total: number | null;
  furnished: boolean | null;
  created_at: string | null;
  image_urls: string[];
  site_flags: Record<string, unknown>;
}

export interface Cluster {
  primary: Listing;
  copies: Listing[];
}

export type SourceStatus = 'ok' | 'partial' | 'error';

export interface SearchResponse {
  clusters: Cluster[];
  sources: Record<string, SourceStatus>;
  errors: Record<string, string[]>;
  page: number;
  hasMore: boolean;
}

export interface Subdistrict {
  id: number;
  name: string;
}

export interface District {
  id: number;
  name: string;
  subdistricts: Subdistrict[];
}

export interface City {
  slug: string;
  name: string;
  ssgeId: number;
  districts: District[];
}

export interface Locations {
  cities: City[];
}

export type Currency = 'USD' | 'GEL';
export type Sort = 'newest' | 'price_asc' | 'price_desc' | 'price_m2_asc';

export interface SearchFilters {
  city: string;
  districts: number[];
  subdistricts: number[];
  price: { min?: number; max?: number; currency: Currency };
  rooms: number[];
  area: { min?: number; max?: number };
  floor: { min?: number; max?: number };
  notFirstFloor: boolean;
  notLastFloor: boolean;
  furnished: boolean | null;
  sort: Sort;
  page: number;
}
