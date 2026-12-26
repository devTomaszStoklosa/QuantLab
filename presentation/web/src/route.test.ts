import { describe, expect, it } from 'vitest';
import { href, parseRoute } from './route';

describe('routes', () => {
  const context = { market: 'S&P 500', strategy: 'a+b', status: 'testing' as const, ids: ['b', 'a'] };

  it('keeps the original registry, comparison and hypothesis links', () => {
    expect(parseRoute('')).toEqual({ screen: 'registry' });
    expect(parseRoute('#/')).toEqual({ screen: 'registry' });
    expect(parseRoute('#/h/demo_momentum')).toEqual({ screen: 'hypothesis', id: 'demo_momentum' });
    expect(parseRoute('#/comparison?ids=b,a')).toEqual({ screen: 'comparison', ids: ['b', 'a'] });
    expect(parseRoute(href.hypothesis('a b/c'))).toEqual({ screen: 'hypothesis', id: 'a b/c' });
  });

  it('round-trips filters, ordered selection and the evidence tab', () => {
    expect(parseRoute(href.registry(context))).toEqual({ screen: 'registry', ...context });
    expect(parseRoute(href.overview(context))).toEqual({ screen: 'overview', ...context });
    expect(parseRoute(href.comparison(context.ids, context))).toEqual({ screen: 'comparison', ...context });
    expect(parseRoute(href.hypothesis('abc', context, 'validation'))).toEqual({
      screen: 'hypothesis', id: 'abc', tab: 'validation', ...context,
    });
  });

  it('restores instrument and side on the trades tab', () => {
    const trades = { instrument: 'btc-usdt', side: 'short' as const };
    expect(parseRoute(href.hypothesis('abc', context, 'trades', trades))).toEqual({
      screen: 'hypothesis', id: 'abc', tab: 'trades', trades, ...context,
    });
  });

  it.each(['quality', 'journal', 'reports'] as const)('links to %s with or without a study', screen => {
    expect(parseRoute(href.section(screen))).toEqual({ screen });
    expect(parseRoute(href.section(screen, 'abc', context))).toEqual({ screen, id: 'abc', ...context });
  });

  it.each(['#/somewhere/else', '#/h/', '#/h/%20', '#/h/%E0%A4', '#/h/%2e%2e', '#/quality/%00',
    '#/reports/%', '#/comparison?ids=a,,b', '#/comparison?ids=b,b', '#/comparison?ids=a,b,c,d,e,f',
    '#/h/demo?tab=missing', '#/overview?market=%ff', '#/?status=unknown'])('rejects %s', hash => {
    expect(parseRoute(hash)).toEqual({ screen: 'invalid' });
  });
});
