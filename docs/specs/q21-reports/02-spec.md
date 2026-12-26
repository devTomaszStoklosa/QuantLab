# Zakres raportów

- Executive pokazuje status hipotezy, osobny werdykt holdoutu, CAGR, Sharpe, maksymalne obsunięcie oraz rodzaj i wersję decyzji. Zamknięty holdout nie ujawnia wyników. Brak wartości oznaczamy jako n/a w HTML i puste pole w CSV.
- Research dodaje walidację, koszty, benchmarki osobno dla obu okresów oraz reżimy treningu.
- Audit lokalnie dodaje parametry, diagnostykę, commit otwarcia i historię wszystkich decyzji wraz z ID przebiegów. Braku z #106 nie uzupełniamy przez ponowne otwarcie.
- Eksport publiczny dopuszcza wyłącznie identyfikatory hipotezy i przebiegu, schemat, okresy, etykietę danych, statusy, wersję i rodzaj decyzji, agregaty, znane reżimy oraz stałe komunikaty. Nie przenosi uzasadnień, źródeł, parametrów ani opisów benchmarków. Pliki pozostają lokalne.
