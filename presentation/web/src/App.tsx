import { ComparisonScreen } from './screens/ComparisonScreen';
import { useState } from 'react';
import { OverviewScreen } from './screens/OverviewScreen';
import { api } from './api';
import './app.css';
import { QF, type NavItem } from './design-system';
import { useResource } from './resource';
import { href, useRoute } from './route';
import { HypothesisScreen } from './screens/HypothesisScreen';
import { RegistryScreen } from './screens/RegistryScreen';

const NAV: NavItem[] = [
  { group: 'Research' },
  { key: 'overview', label: 'Overview', icon: 'flask', href: href.overview },
  { key: 'registry', label: 'Hypothesis registry', icon: 'registry', href: href.registry },
];

export function App() {
  const route = useRoute();
  const [filters, setFilters] = useState({ market: '', strategy: '' });
  const health = useResource('health', api.health);
  const meta =
    health.state !== 'ready'
      ? 'Read-only'
      : health.data.exists
        ? `Read-only · schema v${health.data.schemaVersion ?? '—'}`
        : 'No results store yet';
  return (
    <QF.AppShell
      active={route.screen === 'overview' ? 'overview' : 'registry'}
      nav={NAV}
      search={false}
      workspace="Results store"
      workspaceMeta={meta}
      crumbs={
        route.screen === 'overview' ? ['Results store', 'Overview'] : route.screen === 'registry'
          ? ['Results store', 'Hypothesis registry']
          : ['Results store', 'Hypothesis registry', route.id]
      }
      style={{ minHeight: '100vh' }}
    >
      {route.screen === 'overview' ? <OverviewScreen filters={filters} onChange={setFilters} /> :
        route.screen === 'comparison' ? <ComparisonScreen ids={route.id} /> : route.screen === 'registry' ? <RegistryScreen /> : <HypothesisScreen key={route.id} id={route.id} />}
    </QF.AppShell>
  );
}
