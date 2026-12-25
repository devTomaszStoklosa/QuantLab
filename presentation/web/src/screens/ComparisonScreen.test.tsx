import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { App } from '../App';
import { captured, stubApi } from '../test/api';
import { RegistryScreen } from './RegistryScreen';

it('links in selection order', async () => {
  vi.stubGlobal('fetch', stubApi({ '/api/hypotheses': captured.registry }).fetch);
  render(<RegistryScreen />);
  const user = userEvent.setup();
  await user.click(await screen.findByLabelText('Compare demo_pairs'));
  await user.click(screen.getByLabelText('Compare demo_momentum'));
  expect(screen.getByText('Compare 2 hypotheses →')).toHaveAttribute('href', '#/comparison?ids=demo_pairs,demo_momentum');
});

it.each([true, false])('restores URL, partitions and CSV, compatible=%s', async compatible => {
  window.location.hash = '#/comparison?ids=b,a';
  const pair = { compatible, warnings: compatible ? [] : ['benchmark: BIL vs none'] };
  const series = [{ ts: '2020-01-01', equity: 1, drawdown: 0 }, { ts: '2020-01-02', equity: 1.1, drawdown: 0 }];
  const partition = { benchmarks: [{ definition: 'buy-hold-v1', feeBps: 0, reason: 'Missing benchmark sessions' }], start: '2020-01-01', returns: 'total', status: 'testing', cagr: null, sharpe: 0 };
  const stub = stubApi({
    '/api/health': { exists: true },
    '/api/comparison?ids=b%2Ca': [
      { id: 'b', training: { ...partition, pairs: { a: pair } }, holdout: null, series },
      { id: 'a', training: { ...partition, pairs: { b: pair } }, holdout: { ...partition, pairs: {} }, series },
    ],
  });
  vi.stubGlobal('fetch', stub.fetch);
  render(<App />);
  const table = await screen.findByRole('table', { name: 'Training' });
  const matrix = within(table).getAllByRole('row').map(row => Array.from(row.children, cell => cell.textContent));
  expect(matrix[1].slice(1,5)).toEqual(['b', 'testing', '—', '0.00']);
  const csv = decodeURIComponent(screen.getByText('Export Training CSV').getAttribute('href')!.split(',')[1]);
  expect(csv).toBe(matrix.map(row => '"' + row.join('","') + '"').join('\r\n'));
  expect(csv).toContain('buy-hold-v1 · 0 bps · Missing benchmark sessions');
  expect(csv.includes('BIL')).toBe(!compatible);
  expect(within(screen.getByRole('table', { name: 'Opened holdouts' })).queryByText('b')).toBeNull();
  expect(screen.queryAllByRole('img', { name: /^Training/ })).toHaveLength(compatible ? 2 : 0);
});
