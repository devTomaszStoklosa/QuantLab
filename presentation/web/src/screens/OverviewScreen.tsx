import type { Overview, Summary } from '../api';
import { Disclaimer, ErrorNotice, Loading, PageHead, SyntheticNotice } from '../components';
import { QF } from '../design-system';
import type { Resource } from '../resource';
import { href, useRoute } from '../route';

type Filters = { market: string; strategy: string };

function breakdown(summary: Summary | undefined, key: 'stage' | 'verdict' | 'data') {
  return Object.entries(summary?.[key] ?? {}).map(([value, count]) => `${value} ${count}`).join(' · ') || '—';
}

export function OverviewScreen({ resource, filters, onChange }: { resource: Resource<Overview>; filters: Filters; onChange: (value: Filters) => void }) {
  const route = useRoute();
  if (resource.state === 'loading') return <Loading />;
  if (resource.state === 'failed') return <ErrorNotice error={resource.error} />;
  const { items, source, generatedAt, synthetic, dataVersion } = resource.data;
  if (!items.length) return <PageHead title="Overview" sub="No hypotheses in the results store" />;
  const rows = items.filter(row => (!filters.market || row.market === filters.market)
    && (!filters.strategy || row.strategy === filters.strategy));
  const summary = resource.data.summaries.find(group =>
    group.market === filters.market && group.strategy === filters.strategy);
  return (
    <>
      <PageHead title="Overview" sub={<span title={dataVersion}>{source} · Updated {generatedAt}</span>} />
      {synthetic && <SyntheticNotice />}
      <div className="ql-filters">
        {(['market', 'strategy'] as const).map(key => (
          <label key={key}>{key === 'market' ? 'Market' : 'Strategy'}
            <select value={filters[key]} onChange={event => onChange({ ...filters, [key]: event.target.value })}>
              <option value="">All</option>
              {Array.from(new Set(items.map(item => item[key]))).sort().map(value =>
                <option key={value}>{value}</option>)}
            </select>
          </label>
        ))}
        <QF.Button variant="secondary" onClick={() => onChange({ market: '', strategy: '' })}>Clear</QF.Button>
      </div>
      <QF.Panel title={`${summary?.total ?? 0} ${summary?.total === 1 ? 'hypothesis' : 'hypotheses'} · ${summary?.blocked ?? 0} blocked`} icon="registry">
        <div>Stage · {breakdown(summary, 'stage')}</div>
        <div>Verdict · {breakdown(summary, 'verdict')}</div>
        <div>Data · {breakdown(summary, 'data')}</div>
      </QF.Panel>
      {!rows.length && <p>No hypotheses match these filters.</p>}
      {rows.map(row => (
        <QF.Panel key={row.id} title={<a href={href.hypothesis(row.id, route)}>{row.id}</a>}
          subtitle={`${row.market} · ${row.strategy} · Data: ${row.data}`} tag={<QF.StatusBadge status={row.verdict} />}>
          {!row.actions.length && 'Research closed'}
          {row.actions.map(action => (
            <div className="ql-action" key={action.code}>
              <strong>{action.state === 'blocked' ? 'Blocked' : 'Pending'} · {action.title}</strong>
              <div className="qf-muted">{action.reason} <code className="qf-code">{action.code}</code></div>
            </div>
          ))}
          {row.actions.some(action => action.state === 'blocked') &&
            <a href={href.section('quality', row.id, route)}>Inspect diagnostics →</a>}
        </QF.Panel>
      ))}
      <Disclaimer />
    </>
  );
}
