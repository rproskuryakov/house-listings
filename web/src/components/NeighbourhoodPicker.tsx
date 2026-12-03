import { useState } from 'react';
import type { City } from '../lib/types';

interface Props {
  city: City | undefined;
  districts: number[];
  subdistricts: number[];
  onChange: (districts: number[], subdistricts: number[]) => void;
}

function toggle(list: number[], id: number): number[] {
  return list.includes(id) ? list.filter((x) => x !== id) : [...list, id].sort((a, b) => a - b);
}

export default function NeighbourhoodPicker({ city, districts, subdistricts, onChange }: Props) {
  const [open, setOpen] = useState(false);
  if (!city) return null;

  const names = [
    ...city.districts.filter((d) => districts.includes(d.id)).map((d) => d.name),
    ...city.districts.flatMap((d) => d.subdistricts).filter((s) => subdistricts.includes(s.id)).map((s) => s.name),
  ];
  const summary = names.length === 0 ? 'All neighbourhoods' : names.length <= 2 ? names.join(', ') : `${names.length} selected`;

  return (
    <div className="picker">
      <button type="button" className="picker-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
        {summary} <span aria-hidden>▾</span>
      </button>
      {open && (
        <div className="picker-panel">
          <div className="picker-actions">
            <button type="button" className="link" onClick={() => onChange([], [])}>
              Clear
            </button>
            <button type="button" className="link" onClick={() => setOpen(false)}>
              Done
            </button>
          </div>
          {city.districts.map((d) => {
            const whole = districts.includes(d.id);
            return (
              <fieldset key={d.id} className="picker-district">
                <legend>
                  <label>
                    <input
                      type="checkbox"
                      checked={whole}
                      onChange={() =>
                        onChange(
                          toggle(districts, d.id),
                          // Picking a whole district makes its individual sub-districts redundant.
                          subdistricts.filter((s) => !d.subdistricts.some((x) => x.id === s)),
                        )
                      }
                    />
                    <strong>{d.name}</strong>
                  </label>
                </legend>
                {d.subdistricts.map((s) => (
                  <label key={s.id} className="picker-sub">
                    <input
                      type="checkbox"
                      disabled={whole}
                      checked={whole || subdistricts.includes(s.id)}
                      onChange={() => onChange(districts, toggle(subdistricts, s.id))}
                    />
                    {s.name}
                  </label>
                ))}
              </fieldset>
            );
          })}
        </div>
      )}
    </div>
  );
}
