import re
from datetime import date, timedelta
from itertools import pairwise
from unittest.mock import Mock, patch

import pytest

from quantlab import cli
from quantlab.core.data import tiingo
from quantlab.core.data.corporate_actions import with_events
from quantlab.core.data.events import CashDividend, Split
from quantlab.core.data.identity import Listing
from quantlab.core.data.provider import DataSourceUnavailableError
from quantlab.core.data.tiingo import TiingoProvider
from quantlab.core.universe import Instrument

# Shaped like Tiingo's documented end-of-day responses, with synthetic numbers: the
# cloud environment that wrote the adapter cannot reach api.tiingo.com, and raw
# prices are never committed (DATA-SOURCES rule 5). A 4:1 split on Monday
# 2020-08-31 and a 0.80 dividend going ex on Wednesday 2020-09-02.
_PRICES = [
    ("2020-08-27", 400.0, 0.0, 1.0),
    ("2020-08-28", 404.0, 0.0, 1.0),
    ("2020-08-31", 102.0, 0.0, 4.0),
    ("2020-09-01", 103.0, 0.0, 1.0),
    ("2020-09-02", 102.5, 0.8, 1.0),
    ("2020-09-03", 104.0, 0.0, 1.0),
]
_START, _END = date(2020, 8, 27), date(2020, 9, 30)
_SYN = Instrument(id="syn", symbol="SYN", asset_class="equity", quote_asset="USD")


def _row(day: str, close: float, dividend: float, split: float) -> dict:
    return {
        "date": f"{day}T00:00:00.000Z",
        "close": close,
        "high": close * 1.01,
        "low": close * 0.99,
        "open": close * 0.995,
        "volume": 1_000_000,
        "adjClose": close * 0.9,
        "adjHigh": close * 0.91,
        "adjLow": close * 0.89,
        "adjOpen": close * 0.9,
        "adjVolume": 1_000_000,
        "divCash": dividend,
        "splitFactor": split,
    }


def _meta(end_date: str | None) -> dict:
    return {
        "ticker": "SYN",
        "name": "Synthetic Corp",
        "exchangeCode": "NYSE",
        "startDate": "2010-01-04",
        "endDate": end_date,
        "description": "A synthetic company.",
    }


def _response(status_code: int, body: object) -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = body
    response.raise_for_status.side_effect = None if status_code < 400 else Exception("http")
    return response


def _tiingo(prices: list[tuple] | None = _PRICES, last: str | None = "2026-09-23") -> Mock:
    """requests.get answering like Tiingo: prices and metadata by URL; 404 when unknown."""

    def get(url: str, params=None, headers=None, timeout=None) -> Mock:
        if url.endswith("/prices"):
            if prices is None:
                return _response(404, {"detail": "Error: Ticker 'SYN' not found"})
            return _response(200, [_row(*row) for row in prices])
        return _response(200, _meta(last)) if prices is not None else _response(404, {})

    return Mock(side_effect=get)


@pytest.fixture(autouse=True)
def _offline(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)  # the disk cache lives under the working directory
    monkeypatch.setenv(tiingo.API_KEY_VARIABLE, "test-key")
    monkeypatch.setenv(tiingo.INTERVAL_VARIABLE, "0")
    monkeypatch.setattr(tiingo, "_last_request_at", None)
    monkeypatch.setattr(tiingo, "_today", lambda: date(2026, 9, 24))
    monkeypatch.setattr(tiingo, "_month", lambda: "2026-09")
    monkeypatch.delenv(tiingo.MONTHLY_SYMBOLS_VARIABLE, raising=False)


def test_fetch_gives_the_raw_bars_of_the_range() -> None:
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        bars = TiingoProvider().fetch(_SYN, _START, _END)

    assert [bar.ts for bar in bars] == [date.fromisoformat(row[0]) for row in _PRICES]
    assert [bar.close for bar in bars] == [row[1] for row in _PRICES]
    assert bars[0].adj_close == pytest.approx(360.0)  # Tiingo's own, for reference only
    assert {bar.source for bar in bars} == {"tiingo"}
    assert all(bar.unadjusted_close is None for bar in bars)  # raw until the data layer
    (url,) = get.call_args.args
    assert url == "https://api.tiingo.com/tiingo/daily/SYN/prices"
    assert get.call_args.kwargs["params"]["startDate"] == "2020-08-27"
    assert get.call_args.kwargs["params"]["endDate"] == "2020-09-30"
    assert get.call_args.kwargs["headers"]["Authorization"] == "Token test-key"


def test_dividends_and_splits_come_from_the_price_rows() -> None:
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo()):
        events = TiingoProvider().events(_SYN, _START, _END)

    assert events.actions == [
        Split(instrument_id="syn", ex_date=date(2020, 8, 31), ratio=4.0),
        CashDividend(instrument_id="syn", ex_date=date(2020, 9, 2), amount=0.8),
    ]
    assert events.delisting is None  # still trading in 2026


def test_adjusted_bars_carry_total_returns_across_the_split_and_the_dividend() -> None:
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo()):
        provider = TiingoProvider()
        bars = provider.fetch(_SYN, _START, _END)
        events = provider.events(_SYN, _START, _END)

    adjusted = with_events({"syn": bars}, {"syn": events}).bars["syn"]
    returns = [b.close / a.close - 1.0 for a, b in pairwise(adjusted)]

    assert returns[1] == pytest.approx(102.0 * 4 / 404.0 - 1.0)  # no -75% on the split
    assert returns[3] == pytest.approx((102.5 + 0.8) / 103.0 - 1.0)  # dividend included
    assert [bar.raw_close for bar in adjusted] == [row[1] for row in _PRICES]


def test_prices_that_stop_inside_the_range_are_a_delisting_with_unknown_return() -> None:
    last_day = [row for row in _PRICES if row[0] <= "2020-09-03"]
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo(last_day, last="2020-09-03")):
        events = TiingoProvider().events(_SYN, _START, _END)

    assert events.delisting is not None
    assert events.delisting.date == date(2020, 9, 4)  # the day after the last price
    assert events.delisting.delisting_return is None  # Tiingo does not say


def test_a_delisting_after_the_range_is_not_reported_in_it() -> None:
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo(last="2021-03-01")):
        events = TiingoProvider().events(_SYN, _START, _END)

    assert events.delisting is None


def test_responses_are_cached_so_events_reuse_the_prices_and_a_rerun_asks_nothing() -> None:
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        provider = TiingoProvider()
        first = provider.fetch(_SYN, _START, _END)
        provider.events(_SYN, _START, _END)
        assert get.call_count == 2  # prices once, metadata once
        second = TiingoProvider().fetch(_SYN, _START, _END)
        TiingoProvider().events(_SYN, _START, _END)

    assert get.call_count == 2
    assert first == second


def test_a_last_price_date_before_the_end_is_final_once_seen_after_it() -> None:
    stopped = [row for row in _PRICES if row[0] <= "2020-09-01"]
    get = _tiingo(stopped, last="2020-09-01")
    with patch("quantlab.core.data.tiingo.requests.get", get):
        TiingoProvider().events(_SYN, _START, _END)
        TiingoProvider().events(_SYN, _START, _END)

    assert get.call_count == 2  # seen on 2026-09-24, long after the range: asked once


def test_a_last_price_date_seen_before_the_end_passed_is_asked_again(monkeypatch) -> None:
    get = _tiingo(last="2020-09-10")
    with patch("quantlab.core.data.tiingo.requests.get", get):
        monkeypatch.setattr(tiingo, "_today", lambda: date(2020, 9, 10))
        TiingoProvider().events(_SYN, _START, _END)
        monkeypatch.setattr(tiingo, "_today", lambda: date(2026, 9, 24))
        TiingoProvider().events(_SYN, _START, _END)

    metadata_requests = [c for c in get.call_args_list if not c.args[0].endswith("/prices")]
    assert len(metadata_requests) == 2


def test_an_unknown_ticker_gives_no_bars_and_no_events() -> None:
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo(prices=None)):
        provider = TiingoProvider()
        bars = provider.fetch(_SYN, _START, _END)
        events = provider.events(_SYN, _START, _END)

    assert bars == []
    assert events.actions == []
    assert events.delisting is None


def test_without_a_key_the_source_is_unavailable_and_run_stops_before_fetching(
    monkeypatch,
) -> None:
    monkeypatch.delenv(tiingo.API_KEY_VARIABLE)

    with pytest.raises(DataSourceUnavailableError, match="TIINGO_API_KEY"):
        TiingoProvider()
    universe = cli.Universe.load("mvp-crypto").model_copy(update={"source": "tiingo"})
    with pytest.raises(cli.typer.Exit):
        cli._provider(universe)


def test_a_reached_request_limit_says_the_download_resumes_from_the_cache() -> None:
    with (
        patch(
            "quantlab.core.data.tiingo.requests.get",
            Mock(return_value=_response(429, {"detail": "limit"})),
        ),
        pytest.raises(DataSourceUnavailableError, match="cached, so rerun later"),
    ):
        TiingoProvider().fetch(_SYN, _START, _END)


def test_the_command_reports_an_unavailable_source_in_one_line(monkeypatch, capsys) -> None:
    def fail() -> None:
        raise DataSourceUnavailableError("Tiingo's request limit is reached")

    monkeypatch.setattr(cli, "app", fail)

    with pytest.raises(SystemExit) as exit_:
        cli.entry()

    assert exit_.value.code == 1
    assert capsys.readouterr().err == "Error: Tiingo's request limit is reached\n"


def test_requests_are_spaced_by_the_configured_interval(monkeypatch) -> None:
    monkeypatch.setenv(tiingo.INTERVAL_VARIABLE, "90")
    clock = iter([1000.0, 1030.0, 1120.0])  # first request, second one asks, second one sent
    sleeps = []
    monkeypatch.setattr(tiingo.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(tiingo.time, "sleep", sleeps.append)

    with patch("quantlab.core.data.tiingo.requests.get", _tiingo()):
        provider = TiingoProvider()
        provider.fetch(_SYN, _START, _END)
        provider.fetch(_SYN, _START, _END + timedelta(days=1))

    assert sleeps == [60.0]  # 90 s apart: 30 s had passed


def test_the_default_spacing_keeps_within_the_free_tiers_hourly_and_daily_limits() -> None:
    assert 3600 / tiingo.DEFAULT_INTERVAL_SECONDS <= 50
    assert 86400 / tiingo.DEFAULT_INTERVAL_SECONDS <= 1000


def _etf(symbol: str) -> Instrument:
    return Instrument(id=symbol.lower(), symbol=symbol, asset_class="equity", quote_asset="USD")


def test_a_run_stops_before_the_month_s_ticker_limit_and_resumes_next_month(
    monkeypatch,
) -> None:
    monkeypatch.setenv(tiingo.MONTHLY_SYMBOLS_VARIABLE, "2")
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        provider = TiingoProvider()
        provider.fetch(_etf("AAA"), _START, _END)
        provider.events(_etf("AAA"), _START, _END)  # the same ticker's metadata
        provider.fetch(_etf("BBB"), _START, _END)
        asked = get.call_count
        with pytest.raises(DataSourceUnavailableError, match="2 different tickers a month"):
            provider.fetch(_etf("CCC"), _START, _END)
        assert get.call_count == asked  # stopped before asking Tiingo
        # What is cached asks nothing, so it counts nothing and still serves.
        assert len(provider.fetch(_etf("AAA"), _START, _END)) == len(_PRICES)

        monkeypatch.setattr(tiingo, "_month", lambda: "2026-10")
        assert len(provider.fetch(_etf("CCC"), _START, _END)) == len(_PRICES)


def test_a_run_cut_by_the_month_s_limit_leaves_nothing_of_its_tickers_for_the_next(
    monkeypatch,
) -> None:
    """Each ticker's prices and metadata are asked in one pass, so a ticker counted in
    a month is never counted again the next month for the same run."""
    monkeypatch.setenv(tiingo.MONTHLY_SYMBOLS_VARIABLE, "2")
    universe = Mock(cash=None)
    universe.instruments_between.return_value = [_etf("AAA"), _etf("BBB"), _etf("CCC")]
    parameters = Mock(missing_delisting_return=0.0)
    parameters.fetch_start.side_effect = lambda start, universe: start
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        provider = TiingoProvider()
        with pytest.raises(DataSourceUnavailableError, match="2 different tickers a month"):
            cli._fetch_market_data(provider, universe, parameters, _START, _END)
        assert get.call_count == 4  # prices and metadata of AAA and BBB

        monkeypatch.setattr(tiingo, "_month", lambda: "2026-10")
        market = cli._fetch_market_data(provider, universe, parameters, _START, _END)

    assert sorted(market.bars) == ["aaa", "bbb", "ccc"]
    assert tiingo.read_cached_json("tiingo", "symbols", "2026-10") == ["CCC"]


def test_each_request_is_announced_and_cached_answers_say_nothing() -> None:
    lines = []
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo()):
        provider = TiingoProvider(progress=lines.append)
        provider.fetch(_SYN, _START, _END)
        provider.events(_SYN, _START, _END)  # prices from the cache, then the metadata
        provider.fetch(_etf("BBB"), _START, _END)
        TiingoProvider(progress=lines.append).fetch(_SYN, _START, _END)

    spacing = "(0 s between requests)"
    assert lines == [
        f"Tiingo: SYN prices 2020-08-27..2020-09-30, ticker 1 of 500 this month {spacing}",
        f"Tiingo: SYN last price date, ticker 1 of 500 this month {spacing}",
        f"Tiingo: BBB prices 2020-08-27..2020-09-30, ticker 2 of 500 this month {spacing}",
    ]


def test_the_lab_s_tiingo_announces_each_request_on_stderr_with_the_time(capsys) -> None:
    with patch("quantlab.core.data.tiingo.requests.get", _tiingo()):
        cli._PROVIDERS["tiingo"]().fetch(_SYN, _START, _END)

    captured = capsys.readouterr()
    assert re.fullmatch(
        r"\d\d:\d\d:\d\d Tiingo: SYN prices 2020-08-27\.\.2020-09-30, ticker 1 of 500 "
        r"this month \(0 s between requests\)\n",
        captured.err,
    )
    assert captured.out == ""


def test_the_default_budget_is_the_free_plan_s_monthly_tickers() -> None:
    assert tiingo.DEFAULT_MONTHLY_SYMBOLS == 500
    assert TiingoProvider()._monthly_symbols == 500


def test_a_listing_says_which_company_tiingo_files_under_the_ticker() -> None:
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        listing = TiingoProvider().listing(_SYN)

    assert listing == Listing(
        name="Synthetic Corp",
        start=date(2010, 1, 4),
        end=date(2026, 9, 23),
        description="A synthetic company.",
    )
    (url,) = get.call_args.args
    assert url == "https://api.tiingo.com/tiingo/daily/SYN"


def test_a_listing_and_the_last_price_date_share_one_cached_answer() -> None:
    lines = []
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        provider = TiingoProvider(progress=lines.append)
        provider.events(_SYN, _START, _END)  # prices, then the metadata
        provider.listing(_SYN)
        TiingoProvider().listing(_SYN)

    assert get.call_count == 2
    assert lines[-1].startswith("Tiingo: SYN last price date, ticker 1 of 500")


def test_metadata_cached_before_names_were_kept_is_asked_again(monkeypatch) -> None:
    tiingo.write_cached_json(
        "tiingo", {"endDate": "2026-09-23", "fetchedOn": "2026-09-20"}, "meta", "SYN"
    )
    lines = []
    get = _tiingo()
    with patch("quantlab.core.data.tiingo.requests.get", get):
        listing = TiingoProvider(progress=lines.append).listing(_SYN)
        TiingoProvider().listing(_SYN)

    assert listing is not None and listing.name == "Synthetic Corp"
    assert get.call_count == 1  # then cached in full
    assert lines == ["Tiingo: SYN listing, ticker 1 of 500 this month (0 s between requests)"]


@pytest.mark.parametrize(
    ("prices", "expected"),
    [
        (None, None),
        (
            _PRICES,
            Listing(
                name="Synthetic Corp",
                start=date(2010, 1, 4),
                end=date(2020, 9, 3),
                description="A synthetic company.",
            ),
        ),
    ],
    ids=["ticker unknown now", "ticker taken over since"],
)
def test_names_asked_for_old_metadata_keep_the_last_price_date_runs_delist_from(
    prices, expected
) -> None:
    """A rerun dates the delisting as the first run did, whatever Tiingo files under the
    ticker now (#126)."""
    tiingo.write_cached_json(
        "tiingo", {"endDate": "2020-09-03", "fetchedOn": "2026-09-20"}, "meta", "SYN"
    )
    get = _tiingo(prices=prices)
    with patch("quantlab.core.data.tiingo.requests.get", get):
        provider = TiingoProvider()
        listing = provider.listing(_SYN)
        events = provider.events(_SYN, _START, _END)

    assert listing == expected
    assert events.delisting is not None
    assert events.delisting.date == date(2020, 9, 4)  # the day after the cached last price
    cached = tiingo.read_cached_json("tiingo", "meta", "SYN")
    assert (cached["endDate"], cached["fetchedOn"]) == ("2020-09-03", "2026-09-20")
    metadata_requests = [c for c in get.call_args_list if not c.args[0].endswith("/prices")]
    assert len(metadata_requests) == 1  # the names, then settled from the cache


def test_a_ticker_tiingo_does_not_know_has_no_listing_and_is_asked_once() -> None:
    get = _tiingo(prices=None)
    with patch("quantlab.core.data.tiingo.requests.get", get):
        assert TiingoProvider().listing(_SYN) is None
        assert TiingoProvider().listing(_SYN) is None

    assert get.call_count == 1


def test_audit_cache_miss_neither_requests_nor_writes_prices(tmp_path) -> None:
    with patch("quantlab.core.data.tiingo.requests.get") as request:
        assert TiingoProvider().cached_bars(_SYN, _START, _END) == []
        request.assert_not_called()
    assert not (tmp_path / "data").exists()
