# q17 — Projekt

Komenda registry odczytuje stan repozytorium i wywołuje build_plan bez wykonawcy. Pierwszy niedokończony krok wyznacza etap. Walidacja audytu pochodzi z q16, a ocena wpisu w dzienniku z q15. Wspólne kroki uniwersum dotyczą hipotez oczekujących na trening. Stan ready oznacza brak blokady danych w planie i nie potwierdza dostępności sieci.

Python grupuje ID dla całego rejestru, obu filtrów z osobna oraz ich par. Zapisuje [migawkę](../../RESULTS-STORE.md) przez podmianę pliku. API weryfikuje zgodność z rejestrem i zwraca jedną wersję danych. React wybiera gotowe liczniki, przechowuje wybór w App i korzysta z istniejących adresów szczegółów. Trasa `#/overview` pozostawia `#/` dla rejestru.

Zgodnie z ADR-0010 do repozytorium trafia tylko syntetyczny przykład. Test pipeline porównuje jego treść, xUnit sprawdza kontrakt HTTP, a Vitest używa odpowiedzi z tego samego magazynu.
