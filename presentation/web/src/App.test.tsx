import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { App } from './App';
import { captured, stubApi } from './test/api';
import overview from './test/api/overview.json';

function show(hash: string) {
  window.location.hash = hash;
  const stub = stubApi({
    '/api/health': { exists: true },
    '/api/overview': overview,
    '/api/hypotheses': captured.registry,
    '/api/hypotheses/demo_portfolio': captured.portfolio,
    '/api/hypotheses/demo_momentum': captured.momentum,
    '/api/hypotheses/demo_reversal': captured.reversal,
    '/api/comparison': ['demo_momentum', 'demo_select'].map(id =>
      ({ id, training: { source: 'synthetic', pairs: {} }, holdout: null })),
  });
  const fetch = vi.fn(stub.fetch);
  vi.stubGlobal('fetch', fetch);
  render(<App />);
  return fetch;
}

it('keeps the workflow reason visible and returns from history to the filtered overview', async () => {
  const user = userEvent.setup();
  show('#/overview?strategy=strategy_portfolio');
  await user.click(await screen.findByText('Inspect diagnostics →'));
  expect(await screen.findByText('Workflow')).toBeVisible();
  expect(screen.getByText(/overlaps the unopened holdouts/)).toBeVisible();
  expect(screen.getByRole('region')).toHaveFocus();
  expect(screen.getByRole('link', { name: 'Data quality' })).toHaveAttribute('aria-current', 'page');
  await user.click(screen.getByText('Decision history'));
  expect(await screen.findByText('No decision recorded.')).toBeVisible();
  await user.click(screen.getByRole('link', { name: 'Overview' }));
  expect(await screen.findByLabelText('Strategy')).toHaveValue('strategy_portfolio');
});

it('restores a comparison and returns from local report instructions without losing selection', async () => {
  const user = userEvent.setup();
  const fetch = show('#/?status=rejected&ids=demo_momentum,demo_select');
  await user.click(await screen.findByText('Compare 2 hypotheses →'));
  await user.click(await screen.findByText('Report · demo_momentum →'));
  expect(await screen.findByText('uv run quantlab report demo_momentum --profile audit')).toBeVisible();
  expect(screen.getByText('Synthetic data, not a research result')).toBeVisible();
  window.history.back();
  await user.click(await screen.findByText('← Registry'));
  expect(await screen.findByLabelText('Compare demo_select')).toBeChecked();
  expect(screen.getByLabelText('Compare demo_momentum')).toBeChecked();
  expect(within(screen.getByRole('table')).getAllByRole('checkbox')).toHaveLength(2);
  for (const [url, options] of fetch.mock.calls as [string, RequestInit?][]) {
    expect(url).toMatch(/^\/api\//);
    expect(options?.method ?? 'GET').toBe('GET');
  }
});

it('shows missing reports and identifies the demo even without a run', async () => {
  show('#/reports/demo_reversal');
  expect(await screen.findByText(/Reports are unavailable/)).toBeVisible();
  expect(screen.getByText('Synthetic demo')).toBeVisible();
  expect(screen.queryByText(/uv run/)).toBeNull();
});

it('links to existing validation evidence without fetching trades or equity', async () => {
  const fetch = show('#/h/demo_momentum?tab=validation');
  expect(await screen.findByText('Validation')).toHaveAttribute('aria-current', 'page');
  expect(screen.getByText('Permutation test')).toBeVisible();
  expect(fetch.mock.calls.some(([url]) => /trades|equity/.test(String(url)))).toBe(false);
});

it('offers recovery from a malformed link without looking up an ID', async () => {
  const fetch = show('#/h/%ff');
  expect(screen.getByRole('alert')).toHaveTextContent('Invalid address');
  expect(screen.getByText('Open the registry')).toHaveAttribute('href', '#/');
  expect(fetch.mock.calls.some(([url]) => String(url).includes('hypotheses'))).toBe(false);
});
