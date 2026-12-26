import { benchmarkText } from './benchmarks';
import { api, type ComparisonRow, type EquityPoint, type Partition } from '../api';
import { Disclaimer, ErrorNotice, Loading, PageHead, SyntheticNotice } from '../components';
import { QF } from '../design-system';
import { cost, isSynthetic, percent, probability, ratio } from '../format';
import { useResource } from '../resource';
import { href, useRoute } from '../route';

const headers = ['Partition', 'Hypothesis', 'Status', 'Net CAGR', 'Sharpe', 'Max drawdown',
  'Volatility', 'Costs', 'p-value', 'Start', 'End', 'Currency', 'Returns', 'Benchmark',
  'Calendar', 'Periods/year', 'Cost model', 'Exploratory benchmarks (annualized)', 'Warnings'];

function cells(label: string, id: string, p: Partition) {
  const warnings = Object.entries(p.pairs).filter(([, pair]) => !pair.compatible)
    .map(([peer, pair]) => peer + ': ' + pair.warnings.join(', '));
  if (!p.start) warnings.unshift('No stored run');
  else if (!p.returns) warnings.unshift('Missing return metadata');
  return [label, id, p.status, percent(p.cagr ?? null), ratio(p.sharpe ?? null),
    percent(p.maxDrawdown ?? null), percent(p.volatility ?? null), cost(p.costs ?? null),
    probability(p.pValue ?? null), p.start, p.end, p.currency, p.returns, p.benchmark,
    p.calendar, p.annualization, p.costModel, benchmarkText(p.benchmarks), warnings.join(' · ') || null].map(v => String(v ?? '—'));
}

function Section({ title, rows }: { title: string; rows: string[][] }) {
  const csv = [headers, ...rows].map(row => row.map(v => '"' + v.replaceAll('"', '""') + '"').join(',')).join('\r\n');
  return <QF.Panel>
    <h2>{title}</h2>
    {!rows.length ? <p>No opened holdouts.</p> : <>
      <a download={title + '.csv'} href={'data:text/csv;charset=utf-8,' + encodeURIComponent(csv)}>Export {title} CSV</a>
      {rows.some(row => row.at(-1) !== '—') &&
        <p role="alert">Comparison limited. {rows.filter(row => row.at(-1) !== '—').map(row => row[1] + ' — ' + row.at(-1)).join(' • ')}</p>}
      <div className="qf-table-wrap">
        <table className="qf-table" aria-label={title}>
          <thead><tr>{headers.map(h => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>{rows.map(row => <tr key={row[1]}>{row.map((v,i) =>
            <td key={headers[i]} style={headers[i].startsWith('Exploratory') ? { whiteSpace: 'normal', minWidth: '26rem' } : undefined} className={i >= 3 && i <= 8 ? 'is-num' : 'ql-nowrap'}>{v}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </>}
  </QF.Panel>;
}

const colors = ['#3683df', '#de843b', '#229774', '#b776ce', '#dc5267'];

function Plot({ rows, field }: { rows: (ComparisonRow & { series: EquityPoint[] })[]; field: 'equity' | 'drawdown' }) {
  const points = rows[0].series;
  const values = rows.flatMap(r => r.series.map(p => p[field]));
  const low = values.reduce((a,b) => Math.min(a,b));
  const high = values.reduce((a,b) => Math.max(a,b));
  const format = field === 'equity' ? ratio : percent;
  const title = field === 'equity' ? 'Training equity' : 'Training drawdown';
  return <QF.Panel>
    <h3>{title}</h3>
    {rows.map((r,i) => <span key={r.id} style={{ marginRight: 16 }}><b style={{color: colors[i]}}>━ </b>{r.id}</span>)}
    <svg viewBox="0 0 820 225" width="100%" role="img" aria-label={title} fill="currentColor">
      <text x="0" y="20">{format(high)}</text><text x="0" y="190">{format(low)}</text>
      {rows.map((r,i) => <polyline key={r.id} stroke={colors[i]} strokeWidth="1.6" fill="none"
        points={r.series.map((p,j) => [80 + 730*j/(points.length-1), 15 + 170*(high-p[field])/(high-low || 1)].join(',')).join(' ')} />)}
      <text x="80" y="215">{points[0].ts}</text><text x="810" textAnchor="end" y="215">{points.at(-1)?.ts}</text>
    </svg>
  </QF.Panel>;
}

export function ComparisonScreen({ ids }: { ids: string }) {
  const route = useRoute();
  const resource = useResource(ids, () => api.comparison(ids));
  if (resource.state === 'loading') return <Loading />;
  if (resource.state === 'failed') return <ErrorNotice error={resource.error} />;
  const rows = resource.data;
  const compatible = rows.length >= 2 && rows.every((r): r is ComparisonRow & { series: EquityPoint[] } =>
    !!r.series && r.series.length > 1 && rows.every(peer => peer.id === r.id || r.training.pairs[peer.id]?.compatible));
  return <>
    <PageHead eyebrow="Hypothesis registry" title="Comparison" sub="Results in selection order. Each partition is evaluated separately." />
    <a href={href.registry(route)}>← Registry</a>
    {rows.some(r => isSynthetic(r.training.source)) && <SyntheticNotice />}
    <nav className="ql-links" aria-label="Reports">
      {rows.map(row => <a key={row.id} href={href.section('reports', row.id, route)}>Report · {row.id} →</a>)}
    </nav>
    {!rows.length && <p>No hypotheses to compare.</p>}
    <Section title="Training" rows={rows.map(r => cells('Training', r.id, r.training))} />
    {compatible && <><Plot rows={rows} field="equity" /><Plot rows={rows} field="drawdown" /></>}
    <Section title="Opened holdouts" rows={rows.flatMap(r => r.holdout ? [cells('Opened holdouts', r.id, r.holdout)] : [])} />
    <Disclaimer />
  </>;
}
