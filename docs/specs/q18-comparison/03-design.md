# Projekt q18

Python zapisuje kontekst podczas przebiegu i przy przyszłych otwarciach. Przy odświeżeniu rejestru łączy metryki podstawowego modelu kosztów z kontekstem i wylicza zgodność osobno w obu partycjach. Skrót kolejnych dat wykrywa różne sesje nawet przy identycznych granicach okresu. Szczegóły zawiera [kontrakt v4](../../RESULTS-STORE.md).

DuckDB odczytuje projekcję rejestru z parametrami ID. API ogranicza pary do wybranych hipotez i sprawdza znacznik otwarcia. Dla zgodnego treningu pobiera z magazynu daty, kapitał i obsunięcia po sprawdzeniu identyfikatora przebiegu. React używa wspólnej macierzy tekstu do tabeli i CSV.

Testy na danych syntetycznych obejmują kontrakt Python–Parquet, granice API, brak wycieku, URL, wykresy i eksport. W demo dodanie `demo_xsmom` do pary z historii wyłącza wykresy. Zgodnie z ADR-0010 rzeczywiste szeregi pozostają lokalne.
