import { useCallback, useEffect, useRef, useState } from 'react';
import { DEFAULT_FILTERS, SORTS, filtersFromParams, filtersToParams } from '../lib/filters';
import type { Currency, Locations, SearchFilters, SearchResponse, Sort } from '../lib/types';
import NeighbourhoodPicker from './NeighbourhoodPicker';
import ResultCard from './ResultCard';

const ROOM_OPTIONS = [1, 2, 3, 4, 5];
const SOURCE_NAMES: Record<string, string> = { ssge: 'ss.ge', myhome: 'myhome.ge' };

function toNumber(value: string): number | undefined {
  if (value.trim() === '') return undefined;
  const n = Number(value);
  return Number.isFinite(n) && n >= 0 ? n : undefined;
}

interface Props {
  locations: Locations;
  initialQuery: string;
}

export default function SearchApp({ locations, initialQuery }: Props) {
  const [draft, setDraft] = useState<SearchFilters>(() => filtersFromParams(new URLSearchParams(initialQuery)));
  const [active, setActive] = useState<SearchFilters>(draft);
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestId = useRef(0);

  const city = locations.cities.find((c) => c.slug === draft.city);

  const run = useCallback(async (filters: SearchFilters, pushHistory: boolean) => {
    const id = ++requestId.current;
    setActive(filters);
    setLoading(true);
    setError(null);
    if (pushHistory) {
      const qs = filtersToParams(filters).toString();
      window.history.pushState(null, '', qs ? `?${qs}` : window.location.pathname);
    }
    try {
      const res = await fetch('/api/search', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(filters),
      });
      const body = (await res.json()) as SearchResponse & { error?: string };
      if (id !== requestId.current) return; // a newer search has started
      if (!res.ok) throw new Error(body.error ?? `Search failed (HTTP ${res.status})`);
      setResult(body);
    } catch (err) {
      if (id !== requestId.current) return;
      setResult(null);
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    run(draft, false);
    const onPop = () => {
      const f = filtersFromParams(new URLSearchParams(window.location.search));
      setDraft(f);
      run(f, false);
    };
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const update = (patch: Partial<SearchFilters>) => setDraft((d) => ({ ...d, ...patch }));

  const submit = (e: { preventDefault(): void }) => {
    e.preventDefault();
    run({ ...draft, page: 1 }, true);
  };

  const goToPage = (page: number) => {
    const next = { ...active, page };
    setDraft(next);
    run(next, true);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const failedSources = Object.entries(result?.sources ?? {}).filter(([, s]) => s !== 'ok');

  return (
    <div className="app">
      <form className="filters" onSubmit={submit}>
        <label className="field">
          <span>City</span>
          <select value={draft.city} onChange={(e) => update({ city: e.target.value, districts: [], subdistricts: [] })}>
            {locations.cities.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.name}
              </option>
            ))}
          </select>
        </label>

        <div className="field">
          <span>Neighbourhood</span>
          <NeighbourhoodPicker
            city={city}
            districts={draft.districts}
            subdistricts={draft.subdistricts}
            onChange={(districts, subdistricts) => update({ districts, subdistricts })}
          />
        </div>

        <div className="field">
          <span>Price per month</span>
          <div className="range">
            <input
              type="number"
              min={0}
              inputMode="numeric"
              placeholder="min"
              value={draft.price.min ?? ''}
              onChange={(e) => update({ price: { ...draft.price, min: toNumber(e.target.value) } })}
            />
            <input
              type="number"
              min={0}
              inputMode="numeric"
              placeholder="max"
              value={draft.price.max ?? ''}
              onChange={(e) => update({ price: { ...draft.price, max: toNumber(e.target.value) } })}
            />
            <select
              aria-label="Currency"
              value={draft.price.currency}
              onChange={(e) => update({ price: { ...draft.price, currency: e.target.value as Currency } })}
            >
              <option value="USD">USD</option>
              <option value="GEL">GEL</option>
            </select>
          </div>
        </div>

        <div className="field">
          <span>Rooms</span>
          <div className="chips">
            {ROOM_OPTIONS.map((r) => (
              <button
                key={r}
                type="button"
                className={draft.rooms.includes(r) ? 'chip on' : 'chip'}
                aria-pressed={draft.rooms.includes(r)}
                onClick={() =>
                  update({
                    rooms: draft.rooms.includes(r) ? draft.rooms.filter((x) => x !== r) : [...draft.rooms, r].sort(),
                  })
                }
              >
                {r === 5 ? '5+' : r}
              </button>
            ))}
          </div>
        </div>

        <div className="field">
          <span>Area, m²</span>
          <div className="range">
            <input
              type="number"
              min={0}
              placeholder="min"
              value={draft.area.min ?? ''}
              onChange={(e) => update({ area: { ...draft.area, min: toNumber(e.target.value) } })}
            />
            <input
              type="number"
              min={0}
              placeholder="max"
              value={draft.area.max ?? ''}
              onChange={(e) => update({ area: { ...draft.area, max: toNumber(e.target.value) } })}
            />
          </div>
        </div>

        <div className="field">
          <span>Floor</span>
          <div className="range">
            <input
              type="number"
              min={0}
              placeholder="min"
              value={draft.floor.min ?? ''}
              onChange={(e) => update({ floor: { ...draft.floor, min: toNumber(e.target.value) } })}
            />
            <input
              type="number"
              min={0}
              placeholder="max"
              value={draft.floor.max ?? ''}
              onChange={(e) => update({ floor: { ...draft.floor, max: toNumber(e.target.value) } })}
            />
          </div>
          <div className="checks">
            <label>
              <input type="checkbox" checked={draft.notFirstFloor} onChange={(e) => update({ notFirstFloor: e.target.checked })} />
              Not first
            </label>
            <label>
              <input type="checkbox" checked={draft.notLastFloor} onChange={(e) => update({ notLastFloor: e.target.checked })} />
              Not last
            </label>
          </div>
        </div>

        <label className="field">
          <span>Furnished</span>
          <select
            value={draft.furnished === null ? 'any' : draft.furnished ? 'yes' : 'no'}
            onChange={(e) => update({ furnished: e.target.value === 'any' ? null : e.target.value === 'yes' })}
          >
            <option value="any">Any</option>
            <option value="yes">Furnished</option>
            <option value="no">Unfurnished</option>
          </select>
        </label>

        <label className="field">
          <span>Sort</span>
          <select value={draft.sort} onChange={(e) => update({ sort: e.target.value as Sort })}>
            {SORTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>

        <div className="field actions">
          <button type="submit" className="primary" disabled={loading}>
            {loading ? 'Searching…' : 'Search'}
          </button>
          <button type="button" className="link" onClick={() => setDraft({ ...DEFAULT_FILTERS, city: draft.city })}>
            Reset
          </button>
        </div>
      </form>

      <section className="results" aria-live="polite" aria-busy={loading}>
        {error && <p className="notice error">{error}</p>}
        {failedSources.map(([source, status]) => (
          <p key={source} className="notice warn">
            {SOURCE_NAMES[source] ?? source} {status === 'error' ? 'could not be reached' : 'returned only part of the results'}.
            Results may be incomplete.
          </p>
        ))}
        {result && !error && (
          <>
            <p className="muted summary">
              {result.clusters.length === 0
                ? 'No listings on this page match the filters.'
                : `${result.clusters.length} listings · page ${result.page}`}
            </p>
            <div className={loading ? 'grid stale' : 'grid'}>
              {result.clusters.map((c) => (
                <ResultCard key={`${c.primary.source}:${c.primary.source_id}`} cluster={c} currency={active.price.currency} />
              ))}
            </div>
            <nav className="pager">
              <button type="button" disabled={loading || result.page <= 1} onClick={() => goToPage(result.page - 1)}>
                ← Previous
              </button>
              <span className="muted">Page {result.page}</span>
              <button type="button" disabled={loading || !result.hasMore} onClick={() => goToPage(result.page + 1)}>
                Next →
              </button>
            </nav>
          </>
        )}
        {!result && loading && <p className="muted summary">Searching…</p>}
      </section>
    </div>
  );
}
