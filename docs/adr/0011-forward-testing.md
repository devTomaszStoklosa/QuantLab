# 0011. Obserwacja po rejestracji i symulacja egzekucji

Status: Proposed

## Context

Backtest q2 pozwala ponownie przeliczyć historię. W obserwacji forward liczy się to, co badacz mógł wiedzieć w danej sesji. Późniejsze poprawki danych nie mogą zmienić pierwotnych decyzji. Przed rozważeniem usługi sprawdzamy tę zasadę lokalnie na danych syntetycznych.

## Decision

- **Rejestracja.** Syntetyczna decyzja q19 `paper_candidate` z 1 stycznia 2025 UTC wskazuje hipotezę i przebieg. Uruchomienie wymaga osobnego wywołania CLI. Wersja eksperymentu wiąże decyzję, instrument, strategię, jej parametry, kapitał, koszty i model egzekucji. Zmiana reguły lub jej implementacji wymaga nowej wersji i osobnej historii. Program sprawdza zgodność zapisanych parametrów przy wznowieniu.
- **Obserwacja.** Dzień UTC jest sesją, także w weekend. Pierwsza świeca przypada dzień po rejestracji. Po zamknięciu t znamy cenę zamknięcia i wyznaczamy sygnał na podstawie ostatnich trzech zamknięć. Brak kolejnej sesji wstrzymuje przetwarzanie do uzupełnienia luki. Zachowujemy pierwszą wersję świecy oraz osobny ślad każdej odmiennej korekty z datą ostatniej przetworzonej sesji.
- **Egzekucja.** Przy odbiorze kompletnej świecy t+1 symulujemy najpierw pełną realizację zlecenia z t po cenie otwarcia t+1. Wielkość znamy już na zamknięciu t. Koszt wynosi 5 pb od wartości realizacji. Potem wyceniamy portfel po zamknięciu t+1. Ostatnie zlecenie czeka na kolejną świecę.
- **Kontrola.** Po obserwacji uruchamiamy backtest q2 na zaakceptowanych sesjach. Porównujemy stan i realizacje do ostatniej wyceny. Wynik kontroli nie wpływa na sygnały, wyniki badań ani werdykty.

## Consequences

Lokalny SQLite pozwala zatwierdzić zdarzenie i punkt wznowienia w jednej transakcji. Zgodnie z [ADR-0010](0010-public-repo-data-boundary.md) katalog `paper/` pozostaje poza Git. Prototyp ma jednego użytkownika i jeden proces zapisujący. Nie obsługuje rachunku maklerskiego, depozytu zabezpieczającego, pożyczki papierów ani płynności. Przy pełnej ekspozycji luka na otwarciu i prowizja mogą dać ujemną gotówkę.

Strumień odtwarza upływ czasu. Nie dowodzi skuteczności strategii w przyszłości. Przejście na rzeczywisty zegar, źródło rynkowe lub brokera wymaga osobnej decyzji i spełnienia [warunków q23](../specs/q23-paper-trading/03-design.md).
