import type { Benchmark } from '../api';
import { percent, ratio } from '../format';

export function benchmarkText(rows?: Benchmark[] | null) {
  if (!rows?.length) return 'No benchmark saved for this partition';
  return rows.map(b => {
    const coverage = b.covered == null ? '' : ` · ${b.covered}/${b.expected} sessions (${b.start ?? '—'} – ${b.end ?? '—'})`;
    const name = b.definition ? `${b.definition} · ${b.feeBps} bps${coverage}` : 'Unavailable';
    if (b.reason) return name + ' · ' + b.reason;
    return [name, 'Active ' + percent(b.active ?? null), 'Tracking error ' + percent(b.trackingError ?? null),
      'IR ' + ratio(b.informationRatio ?? null), 'Alpha ' + percent(b.alpha ?? null), 'Beta ' + ratio(b.beta ?? null)].join(' · ');
  }).join(' | ');
}
