# Przebieg recenzji

1. Uruchom `uv run quantlab audit-tickers xsmom_v1`. Porównaj nazwy i daty w lokalnym CSV z historią emitenta. Mediany obejmują tylko dostępny cache treningu.
2. W `results/ticker-audit-xsmom_v1.json` sprawdź propozycje i uzupełnij pola `decision`. Zgodne nazwy i daty dają propozycję `same_issuer`. Przy wątpliwościach zostaw `pending`. Potwierdzoną zmianę nazwy oznacz `rename`, innego emitenta jako `conflict`, a brak notowań jako `missing`. Wpis `excluded` wymaga wykluczenia w uniwersum.
3. Uzupełnij `author`, `reviewed_on` (RRRR-MM-DD) i `rationale` z uzasadnieniem decyzji dla poszczególnych symboli. Nie edytuj zakresu ani kodów przyczyn.
4. Uruchom `uv run quantlab check-data xsmom_v1`. Konflikt wymaga skorygowania mapowania lub wykluczenia w sp500-renames.yaml, przebudowania uniwersum i ponownej recenzji.

Brak podpisu, decyzja oczekująca, konflikt lub nieaktualny zakres blokują trening i pierwsze otwarcie. Plan wyświetla przyczynę przy treningu. Już zapisane otwarcie pozostaje do odczytu. Inne uniwersa, w tym ETH/BTC, otrzymują N/A.
