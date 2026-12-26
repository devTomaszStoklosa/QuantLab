import { useSyncExternalStore } from 'react';
import type { Status } from './api';

const tabs = ['all', 'performance', 'validation', 'trades'] as const;
export type Tab = typeof tabs[number];
export type Section = 'journal' | 'quality' | 'reports';
export type TradeFilters = { instrument?: string; side?: 'long' | 'short' };
export type Filters = { market?: string; strategy?: string; status?: Status; ids?: string[] };
export type Route = Filters & (
  | { screen: 'overview' | 'registry' | 'comparison' | 'invalid' }
  | { screen: 'hypothesis'; id: string; tab?: Tab; trades?: TradeFilters }
  | { screen: Section; id?: string }
);

const invalid: Route = { screen: 'invalid' };
const statuses: Status[] = ['proposed', 'testing', 'confirmed', 'rejected', 'inconclusive'];
const validId = (id: string) => !!id.trim() && id !== '.' && id !== '..' && !/[\x00-\x1f\x7f]/.test(id);

/** Routes live in the URL hash, so the API needs no fallback route for the app. */
export function parseRoute(hash: string): Route {
  if (!hash) return { screen: 'registry' };
  try {
    // URLSearchParams alone silently replaces malformed UTF-8.
    decodeURIComponent(hash);
    const [path, query, extra] = hash.split('?');
    if (extra !== undefined) return invalid;
    const params = new URLSearchParams(query);
    const filters: Filters = {};
    for (const key of ['market', 'strategy'] as const) {
      const value = params.get(key);
      if (value) filters[key] = value;
    }
    const status = params.get('status');
    if (status) {
      const known = statuses.find(value => value === status);
      if (!known) return invalid;
      filters.status = known;
    }
    if (params.has('ids')) {
      const ids = params.get('ids')!.split(',');
      if (ids.length > 5 || new Set(ids).size !== ids.length ||
          ids.some(id => !validId(id) || id !== id.trim())) return invalid;
      filters.ids = ids;
    }
    if (path === '#/') return { screen: 'registry', ...filters };
    if (path === '#/overview') return { screen: 'overview', ...filters };
    if (path === '#/comparison') return { screen: 'comparison', ...filters };

    const match = /^#\/(h|journal|quality|reports)(?:\/([^/#?]+))?$/.exec(path);
    if (!match) return invalid;
    const id = match[2] && decodeURIComponent(match[2]);
    if (id && !validId(id)) return invalid;
    const screen = match[1];
    if (screen === 'h') {
      if (!id) return invalid;
      const tab = tabs.find(value => value === params.get('tab'));
      if (params.has('tab') && !tab) return invalid;
      const instrument = params.get('instrument');
      const side = params.get('side');
      const trades: TradeFilters = {};
      if (instrument) trades.instrument = instrument;
      if (side === 'long' || side === 'short') trades.side = side;
      else if (side) return invalid;
      return { screen: 'hypothesis', id, ...filters, ...(tab && { tab }),
        ...((side || instrument) && { trades }) };
    }
    if (screen === 'journal' || screen === 'quality' || screen === 'reports')
      return { screen, ...filters, ...(id && { id }) };
    return invalid;
  } catch {
    return invalid;
  }
}

function link(path: string, { ids, market, strategy, status }: Filters = {}, tab?: Tab, trades?: TradeFilters) {
  const params = new URLSearchParams();
  if (ids?.length) params.set('ids', ids.join(','));
  if (market) params.set('market', market);
  if (strategy) params.set('strategy', strategy);
  if (status) params.set('status', status);
  if (tab && tab !== 'all') params.set('tab', tab);
  if (trades?.instrument) params.set('instrument', trades.instrument);
  if (trades?.side) params.set('side', trades.side);
  return '#/' + path + (params.size ? '?' + params.toString().replaceAll('%2C', ',') : '');
}

export const href = {
  registry: (filters?: Filters) => link('', filters),
  overview: (filters?: Filters) => link('overview', filters),
  comparison: (ids: string[], filters?: Filters) => link('comparison', { ...filters, ids }),
  hypothesis: (id: string, filters?: Filters, tab?: Tab, trades?: TradeFilters) =>
    link('h/' + encodeURIComponent(id), filters, tab, trades),
  section: (section: Section, id?: string, filters?: Filters) =>
    link(section + (id ? '/' + encodeURIComponent(id) : ''), filters),
};

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange);
  return () => window.removeEventListener('hashchange', onChange);
}

export function useRoute(): Route {
  return parseRoute(useSyncExternalStore(subscribe, () => window.location.hash));
}
