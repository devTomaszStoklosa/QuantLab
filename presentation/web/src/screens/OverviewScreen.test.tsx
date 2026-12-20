import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { App } from '../App';
import { captured, stubApi } from '../test/api';
import overview from '../test/api/overview.json';

function show(body: unknown) {
  window.location.hash = '#/overview';
  vi.stubGlobal('fetch', stubApi({
    '/api/overview': body,
    '/api/hypotheses/demo_reversal': captured.reversal,
    '/api/health': { exists: true },
  }).fetch);
  render(<App />);
}

it('filters counts and evidence together and keeps both filters on return', async () => {
  const user = userEvent.setup();
  show(overview);
  expect(await screen.findByText(/Synthetic data/)).toBeVisible();
  await user.selectOptions(screen.getByLabelText('Market'), 'mvp-crypto');
  expect(screen.queryByText('demo_xsmom')).toBeNull();
  await user.selectOptions(screen.getByLabelText('Strategy'), 'short_term_reversal');
  expect(screen.getByText('Stage · train 1')).toBeVisible();
  expect(screen.getByText('Verdict · proposed 1')).toBeVisible();
  expect(screen.getByText('missing_training')).toBeVisible();
  await user.click(screen.getByRole('link', { name: 'demo_reversal' }));
  expect(await screen.findByText('No runs yet')).toBeVisible();
  window.history.back();
  expect(await screen.findByLabelText('Strategy')).toHaveValue('short_term_reversal');
  expect(screen.getByLabelText('Market')).toHaveValue('mvp-crypto');
  await user.click(screen.getByRole('button', { name: 'Clear' }));
  for (const row of overview.items) expect(screen.getByText(row.id)).toBeVisible();
});

it('shows an empty registry', async () => {
  show({ items: [], total: 0 });
  expect(await screen.findByText('No hypotheses in the results store')).toBeVisible();
});

it.each([[404, 'Overview snapshot missing'], [409, 'Overview is stale'], [503, 'Cannot read overview']] as const)(
  'shows the API problem for %i', async (status, title) => {
    show(new Response(JSON.stringify({ title }), { status }));
    expect(await screen.findByText(title)).toBeVisible();
  });
