# Kryteria odbioru

- REQ-1501. Bez rekordu krok jest zablokowany bez względu na liczbę obserwacji. Po otwarciu brak kompletnego zamknięcia daje `pending`, powód i polecenie przygotowania szkicu.
- REQ-1502. Jeden znacznik zgodny z ID i rekordem, poprawny status, uzasadnienie i dalszy krok dają `done`. Duplikaty, sprzeczności i tekst zastępczy wymagają poprawy.
- REQ-1503. Plan jest idempotentny. Krok pozostaje ręczny również w trybie `--run`. Zachowujemy osiem historycznych wniosków oraz kolejność obserwacji.
