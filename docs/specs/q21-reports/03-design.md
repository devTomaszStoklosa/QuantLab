# Odczyt i eksport

Moduł reporting.report buduje Snapshot z rejestru, run, metrics, regimes, diagnostics i historii q19. Nie czyta transakcji ani krzywej kapitału. Porównuje identyfikator q18, schemat, daty, model kosztów i powtórzone metryki obu okresów. Tolerancja względna 1e-12 i bezwzględna 1e-14 uwzględniają zaokrąglenia w danych demonstracyjnych. Zmiana pliku Parquet w trakcie odczytu przerywa eksport. Tabele pomocnicze bez własnego ID korzystają ze wspólnej publikacji katalogu przebiegu przez write_run.

HTML korzysta z formatowania narrative i tabel tear_sheet. Tekst lokalny kodujemy jako HTML. CSV zawiera jeden wiersz agregatów z surowymi ułamkami. Apostrof zabezpiecza tekst zaczynający się po pominięciu białych znaków od znaku formuły. Liczby ujemne pozostają liczbami.

Testy w tests/test_offline_report.py używają wyłącznie syntetycznego magazynu z presentation/fixtures/results. Wydruk executive sprawdzamy w Chromium na A4, także z długim tytułem i polskimi znakami.
