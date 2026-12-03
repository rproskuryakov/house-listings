import type { Cluster, Currency } from '../lib/types';

const SOURCE_NAMES: Record<string, string> = { ssge: 'ss.ge', myhome: 'myhome.ge' };

function money(value: number | null, currency: Currency): string | null {
  if (value === null) return null;
  return currency === 'USD' ? `$${Math.round(value).toLocaleString('en-US')}` : `${Math.round(value).toLocaleString('en-US')} ₾`;
}

function age(iso: string | null): string | null {
  if (!iso) return null;
  const days = Math.floor((Date.now() - Date.parse(iso)) / 86_400_000);
  if (Number.isNaN(days)) return null;
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  return `${days} days ago`;
}

export default function ResultCard({ cluster, currency }: { cluster: Cluster; currency: Currency }) {
  const l = cluster.primary;
  const main = currency === 'USD' ? l.price_usd : l.price_gel;
  const other = currency === 'USD' ? money(l.price_gel, 'GEL') : money(l.price_usd, 'USD');
  const perM2 = main !== null && l.area_m2 ? money(main / l.area_m2, currency) : null;
  const facts = [
    l.rooms !== null ? `${l.rooms} rooms` : null,
    l.area_m2 !== null ? `${l.area_m2} m²` : null,
    l.floor !== null ? `floor ${l.floor}${l.floors_total ? ` of ${l.floors_total}` : ''}` : null,
    l.furnished === true ? 'furnished' : l.furnished === false ? 'unfurnished' : null,
  ].filter(Boolean);
  const place = [l.subdistrict, l.district].filter(Boolean).join(', ');
  const street = [l.street, l.street_number].filter(Boolean).join(' ');

  return (
    <article className="card">
      <a className="card-photo" href={l.url} target="_blank" rel="noopener noreferrer">
        {l.image_urls[0] ? (
          <img src={l.image_urls[0]} alt="" loading="lazy" referrerPolicy="no-referrer" />
        ) : (
          <span className="no-photo">No photo</span>
        )}
      </a>
      <div className="card-body">
        <div className="card-price">
          <strong>{money(main, currency) ?? 'Price on request'}</strong>
          {other && <span className="muted"> · {other}</span>}
          {perM2 && <span className="muted"> · {perM2}/m²</span>}
        </div>
        <div className="card-facts">{facts.join(' · ')}</div>
        <div className="card-place">
          {place}
          {street && <span className="muted"> · {street}</span>}
        </div>
        <div className="card-meta muted">
          <span className="badge">{SOURCE_NAMES[l.source] ?? l.source}</span>
          {age(l.created_at) && <span>posted {age(l.created_at)}</span>}
          <a href={l.url} target="_blank" rel="noopener noreferrer">
            Open listing ↗
          </a>
        </div>
      </div>
    </article>
  );
}
