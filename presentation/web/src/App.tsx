import { useEffect, useRef } from 'react';
import { api } from './api';
import { QF, type NavItem } from './design-system';
import './app.css';
import { useResource } from './resource';
import { href, useRoute } from './route';
import { ComparisonScreen } from './screens/ComparisonScreen';
import { HypothesisScreen } from './screens/HypothesisScreen';
import { OverviewScreen } from './screens/OverviewScreen';
import { RegistryScreen } from './screens/RegistryScreen';

export function App() {
  const route = useRoute();
  const id = 'id' in route ? route.id : undefined;
  const tab = route.screen === 'hypothesis' ? route.tab : undefined;
  const selected = route.ids ?? [];
  const health = useResource('health', api.health);
  const overview = useResource('overview', api.overview);
  const synthetic = overview.state === 'ready' && overview.data.synthetic;
  const meta = health.state !== 'ready' ? 'Read-only'
    : health.data.exists ? `Read-only · schema v${health.data.schemaVersion ?? '—'}`
    : 'No results store yet';
  const nav: NavItem[] = [
    { group: 'Research' },
    { key: 'overview', label: 'Overview', icon: 'flask', href: href.overview(route) },
    { key: 'registry', label: 'Hypothesis registry', icon: 'registry', href: href.registry(route) },
    { key: 'comparison', label: 'Comparison', icon: 'attribution', href: href.comparison(selected, route) },
    { key: 'journal', label: 'Decision journal', icon: 'book', href: href.section('journal', id, route) },
    { key: 'quality', label: 'Data quality', icon: 'data', href: href.section('quality', id, route) },
    { key: 'reports', label: 'Reports', icon: 'report', href: href.section('reports', id, route) },
  ];
  const active = route.screen === 'hypothesis' ? 'registry' : route.screen;
  const title = nav.find(item => item.key === active)?.label ?? 'Unknown address';
  const content = useRef<HTMLDivElement>(null);
  useEffect(() => {
    content.current?.focus({ preventScroll: true });
    if (window.scrollY) window.scrollTo(0, 0);
  }, [route.screen, id, tab]);

  function screen() {
    switch (route.screen) {
      case 'invalid':
        return <div role="alert">Invalid address. <a href={href.registry()}>Open the registry</a></div>;
      case 'overview':
        return <OverviewScreen resource={overview} filters={{ market: route.market ?? '', strategy: route.strategy ?? '' }}
          onChange={filters => { window.location.hash = href.overview({ ...route, ...filters }); }} />;
      case 'registry':
        return <RegistryScreen />;
      case 'comparison':
        return selected.length >= 2 ? <ComparisonScreen ids={selected.join(',')} />
          : <p>Select 2–5 hypotheses in the <a href={href.registry(route)}>registry</a> to compare.</p>;
      case 'hypothesis':
        return <HypothesisScreen id={route.id} tab={tab} />;
      default:
        return id ? <HypothesisScreen id={id} section={route.screen} overview={overview} />
          : <RegistryScreen section={route.screen} title={title} />;
    }
  }

  return (
    <QF.AppShell active={active} nav={nav} search={false}
      workspace={synthetic ? 'Synthetic demo' : 'Results store'} workspaceMeta={meta}
      crumbs={['Results store', title, ...(id ? [id] : [])]} style={{ minHeight: '100vh' }}>
      <div className="qf-stack ql-content" ref={content} tabIndex={-1} aria-label={id ?? title} role="region">
        {screen()}
      </div>
    </QF.AppShell>
  );
}
