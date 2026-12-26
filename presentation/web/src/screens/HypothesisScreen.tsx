import type { Benchmark, Overview } from '../api';
import { api, type HypothesisDetail } from '../api';
import { Command, Disclaimer, ErrorNotice, Loading, PageHead, SyntheticNotice } from '../components';
import { QF } from '../design-system';
import { isSynthetic, percent, range, ratio, sha } from '../format';
import { useResource, type Resource } from '../resource';
import { href, useRoute, type Section, type Tab } from '../route';
import {
  ContrastPanel,
  CostsPanel,
  CpcvPanel,
  DefinitionPanel,
  DiagnosticsPanel,
  EquityPanel,
  HeadlineMetrics,
  HoldoutPanel,
  MonthlyPanel,
  MultipleTestingPanel,
  NarrativePanel,
  PermutationPanel,
  PnlPanel,
  RegimesPanel,
  RunPanel,
  SealPanel,
  SelectionPanel,
  VerdictBanner,
  WalkForwardPanel,
} from './evidence';
import { stages } from './stages';
import { TradeBlotter } from './TradeBlotter';

function Performance({ detail }: { detail: HypothesisDetail }) {
  const run = detail.run!;
  const id = detail.hypothesis.hypothesis;
  const equity = useResource(`equity:${id}`, () => api.equity(id));
  return (
    <>
      <HeadlineMetrics metrics={detail.metrics} hypothesis={detail.hypothesis} />
      {equity.state === 'ready' ? (
        <EquityPanel equity={equity.data} run={run} />
      ) : equity.state === 'failed' ? (
        <ErrorNotice error={equity.error} />
      ) : (
        <Loading />
      )}
      <NarrativePanel narrative={detail.narrative} />
      <CostsPanel metrics={detail.metrics} run={run} />
      <RegimesPanel regimes={detail.regimes} run={run} />
      <DiagnosticsPanel diagnostics={detail.diagnostics} hypothesis={detail.hypothesis} />
      <ContrastPanel run={run} />
      <MonthlyPanel detail={detail} />
      <PnlPanel groups={detail.pnlGroups} run={run} />
    </>
  );
}

function Validation({ detail }: { detail: HypothesisDetail }) {
  const run = detail.run!;
  return (
    <>
      <WalkForwardPanel windows={detail.walkForward} run={run} />
      <SelectionPanel selection={detail.selection} run={run} />
      <CpcvPanel run={run} paths={detail.cpcvPaths} choices={detail.cpcvChoices} />
      <PermutationPanel run={run} />
      <MultipleTestingPanel run={run} />
    </>
  );
}

function Reports({ id, synthetic }: { id: string; synthetic: boolean }) {
  return <QF.Panel title="Local reports" icon="report">
    <p>HTML and CSV files stay on your machine. Generate a report locally from the results store.</p>
    {synthetic && <p>For the bundled demo, run these commands from <code>presentation/fixtures</code>.</p>}
    {/^[A-Za-z0-9_]+$/.test(id) ? ['executive', 'research', 'audit'].map(profile =>
      <p key={profile}><Command>{`uv run quantlab report ${id} --profile ${profile}`}</Command></p>
    ) : <p role="alert">Unsupported report identifier.</p>}
    <p>Keep raw prices and private audit details out of public exports.</p>
  </QF.Panel>;
}

function Quality({ data, overview }: { data: HypothesisDetail; overview?: Resource<Overview> }) {
  const item = overview?.state === 'ready' && overview.data.items.find(row => row.id === data.hypothesis.hypothesis);
  return <>
    {overview?.state === 'failed' && <ErrorNotice error={overview.error} />}
    {item && <QF.Panel title="Workflow" subtitle={`Data: ${item.data} · Stage: ${item.stage}`}>
      {item.actions.map(action => <div className="ql-action" key={action.code}>
        <strong>{action.state === 'blocked' ? 'Blocked' : 'Pending'} · {action.title}</strong>
        <div>{action.reason} <code>{action.code}</code></div>
      </div>)}
      {!item.actions.length && 'Research closed'}
    </QF.Panel>}
    {!data.run ? <p>No runs yet</p> : !data.diagnostics.length ? <p>No diagnostics recorded.</p>
      : <DiagnosticsPanel diagnostics={data.diagnostics} hypothesis={data.hypothesis} />}
  </>;
}

function Decisions({ detail }: { detail: HypothesisDetail }) {
  const route = useRoute();
  const run = detail.run;
  return (
    <QF.Panel title="Research decision">
      {detail.decisions.length === 0 ? <p>No decision recorded.</p> : (
        <ol className="qf-stack">
          {detail.decisions.map(d => (
            <li key={d.version}>
              <strong>{d.version === detail.decisions.length ? 'Current · ' : ''}{d.kind}</strong>
              {' · '}{d.author} · <time dateTime={d.at}>{d.at}</time>
              <p>{d.reason}</p>
              {d.condition && <p>Reassess: {d.condition}</p>}
              {d.idea && <a href={href.hypothesis(d.idea, route)}>Follow-up: {d.idea}</a>}
              <small> Version {d.version} · {d.runId === run?.runId ? 'Run' : 'Earlier run'} <code>{d.runId}</code></small>
            </li>
          ))}
        </ol>
      )}
    </QF.Panel>
  );
}

function Evidence({ detail, tab }: { detail: HypothesisDetail; tab: Tab }) {
  const { hypothesis: h, run } = detail;
  if (!run && tab !== 'all') return <p>No runs yet</p>;
  if (tab === 'performance') return <Performance detail={detail} />;
  if (tab === 'validation') return <Validation detail={detail} />;
  const trades = run && <TradeBlotter key={h.hypothesis} id={h.hypothesis} instruments={detail.tradeInstruments} />;
  if (tab === 'trades') return trades;
  return (
    <>
      <QF.Panel>
        <QF.StageRail stages={stages(detail)} />
      </QF.Panel>
      <VerdictBanner {...detail} />
      <QF.Panel title="Exploratory benchmarks (annualized)">
        {run ? <BenchmarkTable label="Training" rows={run.benchmarks} /> : <p>No stored run</p>}
        {h.holdout && <BenchmarkTable label="Opened holdout" rows={h.holdout.benchmarks} />}
      </QF.Panel>
      <Decisions detail={detail} />
      <div className="ql-workspace">
        <div className="qf-stack">
          {run ? (
            <><Performance detail={detail} /><Validation detail={detail} /></>
          ) : (
            <QF.Callout tone="info" title="No runs yet">
              Nothing in the results store for this hypothesis. Its training run writes it:{' '}
              <Command>{`uv run quantlab run ${h.hypothesis}`}</Command>
            </QF.Callout>
          )}
        </div>
        <div className="qf-stack">
          <DefinitionPanel hypothesis={h} />
          <SealPanel hypothesis={h} />
          <HoldoutPanel hypothesis={h} />
          {run && <RunPanel run={run} />}
        </div>
      </div>
      {trades}
    </>
  );
}

type Props = { id: string; section?: Section; tab?: Tab; overview?: Resource<Overview> };

export function HypothesisScreen({ id, section, tab = 'all', overview }: Props) {
  const route = useRoute();
  const detail = useResource(`hypothesis:${id}`, () => api.hypothesis(id));

  if (detail.state === 'loading') return <Loading />;
  if (detail.state === 'failed') return <ErrorNotice error={detail.error} />;

  const trades = route.screen === 'hypothesis' ? route.trades : undefined;
  const h = detail.data.hypothesis;
  const run = detail.data.run;
  return (
    <>
      <PageHead
        eyebrow={<a href={href.registry(route)}>Hypothesis registry</a>}
        title={<span className="qf-num">{h.hypothesis}</span>}
        sub={
          <>
            <QF.StatusBadge status={h.status} />
            <QF.PartitionTag partition="holdout" sealed={!h.holdout}>
              {h.holdout ? 'Holdout opened' : 'Holdout sealed'}
            </QF.PartitionTag>
            <span>{h.strategy}</span>
            <span className="qf-num">training {range(h.trainingStart, h.trainingEnd)}</span>
            <span>
              frozen at <code className="qf-code">{sha(h.frozenAtCommit)}</code>
            </span>
          </>
        }
      />
      {run && isSynthetic(run.dataSource) && <SyntheticNotice />}
      <nav className="ql-links" aria-label="Study views">
        <a href={href.hypothesis(id, route, undefined, trades)} aria-current={!section && tab === 'all' ? 'page' : undefined}>All evidence</a>
        {run && (['performance', 'validation', 'trades'] as const).map(value =>
          <a key={value} href={href.hypothesis(id, route, value, trades)}
            aria-current={!section && value === tab ? 'page' : undefined}>{value[0].toUpperCase() + value.slice(1)}</a>)}
        <a href={href.section('quality', id, route)} aria-current={section === 'quality' ? 'page' : undefined}>Diagnostics</a>
        <a href={href.section('journal', id, route)} aria-current={section === 'journal' ? 'page' : undefined}>Decision history</a>
        <a href={href.section('reports', id, route)} aria-current={section === 'reports' ? 'page' : undefined}>Local reports</a>
      </nav>
      {section === 'quality' && <Quality data={detail.data} overview={overview} />}
      {section === 'reports' && (run ? <Reports id={id} synthetic={isSynthetic(run.dataSource)} />
        : <p>No stored run. Reports are unavailable.</p>)}
      {section === 'journal' && <Decisions detail={detail.data} />}
      {!section && <Evidence detail={detail.data} tab={tab} />}
      <Disclaimer />
    </>
  );
}

function BenchmarkTable({ label, rows }: { label: string; rows?: Benchmark[] | null }) {
  if (!rows?.length) return <p>{label} · No benchmark saved for this partition</p>;
  return <div className="qf-table-wrap">
    <table className="qf-table" aria-label={label + ' benchmarks'}>
      <caption>{label}</caption>
      <thead><tr>{['Benchmark', 'Fee', 'Sessions', 'Active', 'Tracking error', 'IR', 'Alpha', 'Beta']
        .map(header => <th key={header}>{header}</th>)}</tr></thead>
      <tbody>{rows.map(b => <tr key={b.definition ?? b.reason}>
        <th scope="row">{b.definition ?? 'Unavailable'}</th>
        <td>{b.feeBps == null ? '—' : b.feeBps + ' bps'}</td>
        <td>{b.covered == null ? '—' : <>{b.covered}/{b.expected}<br />{b.start} – {b.end}</>}</td>
        {b.reason ? <td colSpan={5}>{b.reason}</td> : <>
          <td>{percent(b.active ?? null)}</td><td>{percent(b.trackingError ?? null)}</td>
          <td>{ratio(b.informationRatio ?? null)}</td><td>{percent(b.alpha ?? null)}</td>
          <td>{ratio(b.beta ?? null)}</td>
        </>}
      </tr>)}</tbody>
    </table>
  </div>;
}
