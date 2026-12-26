# Reguły symulacji (#198)

Eksperyment `demo_paper_v1` ma 10 000 jednostek kapitału i jeden syntetyczny instrument SYN. W sesjach 2–13 stycznia 2025 stosuje momentum z okresem dwóch sesji. Dwie pierwsze sesje służą rozgrzewce. Znak zwrotu wyznacza wagę +1, 0 lub −1. Rebalans odbywa się codziennie według [ADR-0011](../../adr/0011-forward-testing.md).

## Kryteria odbioru

- Zmiana zamknięcia siódmej sesji zachowuje pierwsze sześć punktów wznowienia oraz realizację na siódmym otwarciu. Pierwszy zakup to 10 000 / 104 jednostek po 104,5 z kosztem 0,05% wartości.
- Przerwanie po sześciu sesjach, ponowienie szóstej i dokończenie daje identyczne zdarzenia jak pojedynczy przebieg. Duplikat jest obojętny. Korekta trafia do dziennika raz i nie wpływa na pozycje.
- Luka zatrzymuje egzekucję. Wznowienie wymaga kolejnej brakującej świecy. Zmiana parametrów pod tym samym identyfikatorem kończy się błędem.
- Raport oznaczony „SYMULACJA” pokazuje pozycję w jednostkach, gotówkę, kapitał, koszty, liczbę oczekujących zleceń i korekt. Realizacje są identyczne z q2, różnice sald i maksymalna różnica kapitału zaokrąglają się do zera przy sześciu miejscach po przecinku.
- CLI działa offline, bez brokera, holdoutu, danych rynkowych i zapisu do historycznego magazynu. Testy można uruchomić przez `uv run pytest -q tests/test_paper.py`.
