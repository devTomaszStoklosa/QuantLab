# Definicje i miary

Wybór wynika z uniwersum ustalonego przed uruchomieniem. Zmiana zasad wymaga nowej wersji. Źródło i walutę dziedziczymy z badania.

- buy-hold-v1 inwestuje cały kapitał na pierwszym zamknięciu w market_proxy, bez opłat i dalszych zleceń. W krypto jest to BTC (Binance, USDT), dla akcji i ETF SPY (Tiingo, USD). W demo źródło jest syntetyczne.
- equal-daily-v1 dla BTC/ETH (USDT) ustala po 50% na każdym zamknięciu na następny okres. Koszt to 10 pb razy suma bezwzględnych zmian wag po dryfie, w tym wejście z gotówki. Odejmujemy go od zwrotu następnej sesji. Bez końcowej likwidacji.
- Używamy cen po korektach splitów i dywidend silnika. Gdy gotówką jest BIL, obie serie są już wyrażone w jednostkach BIL. W pozostałych przypadkach stopa wolna od ryzyka wynosi zero. Nie przeliczamy walut. Brak ceny na którejkolwiek sesji portfela wyklucza cały wariant. Nie interpolujemy.
- Dalsze warianty wymagają zamrożenia wag i kalendarza, np. kwartalny portfel ETF 60/40 lub równoważone akcje ze składem historycznym i obsługą wycofań.

Dla co najmniej dwóch prostych zwrotów netto strategii s i benchmarku b liczymy a = s − b. N oznacza liczbę sesji w roku. Active = N średnia(a), TE = √N odchylenie próbki(a), IR = Active / TE. Beta = cov(s,b) / var(b), alpha = N średnia(s − beta b). Active, TE i alpha to ułamki roczne, beta i IR są bezwymiarowe. Zerowy mianownik daje null, bez beta również alpha jest null.
