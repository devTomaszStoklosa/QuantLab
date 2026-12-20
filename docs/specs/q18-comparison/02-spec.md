# Wymagania q18

1. Rejestr zachowuje kolejność zaznaczeń także po filtrowaniu. Adres `#/comparison?ids=demo_pairs,demo_momentum` odtwarza widok bez stanu sesji.
2. `GET /api/comparison?ids=a,b` przyjmuje 2–5 różnych ID. Puste ID, powtórzenie i zła liczność dają 400, ID spoza rejestru daje 404.
3. Tabele pokazują status, CAGR netto, Sharpe, maksymalne obsunięcie, zmienność, koszty, p-value oraz kontekst zwrotu. CSV każdej sekcji zachowuje kolejność, format, ostrzeżenia i znak braku (—). Zero ma wartość liczbową.
4. Wspólne wykresy kapitału i obsunięcia wymagają zgodności każdej pary i dostępności serii. Rozbieżności lub brak metadanych wywołują ostrzeżenia. Widok nie szereguje wyników.
5. Zapieczętowany holdout nie ma wiersza, metadanych ani flag par. Zapis otwarcia dostarcza tylko agregaty. Widok nie pobiera cen, nie otwiera holdoutu i nie rekonstruuje wyboru parametru (#106) ani krzywej.
