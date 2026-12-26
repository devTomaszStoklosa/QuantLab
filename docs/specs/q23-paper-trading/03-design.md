# Projekt prototypu (#198)

`quantlab.paper` korzysta z syntetycznej decyzji `Decision` q19. Generator przekazuje po jednej świecy. `BarFeed` udostępnia okno trzech sesji. `NextBarExecution`, `FullFill` i `Portfolio` z q2 rozliczają poprzednie zlecenie, a `TimeSeriesMomentum` i standardowe wagi q2 wyznaczają kolejne. W raporcie pełny przebieg q2 kończy się na ostatniej wycenie. Porównujemy gotówkę z przepływami z realizacji, bo pole cash w migawce q2 jest znormalizowane.

## Trwałość

W `paper/journal.sqlite3` tabela `experiments` przechowuje rejestrację. Kluczem `sessions` jest wersja eksperymentu, instrument i dzień UTC. Wiersz zawiera świecę, sygnały, realizacje, oczekujące zlecenia, ilość, gotówkę, kapitał i koszty narastająco. Zapis kończy się przed pobraniem kolejnej świecy. Po restarcie odczytujemy dziennik, przywracamy okno cen, pozycję, gotówkę i oczekujące zlecenie. Tabela `corrections` rozszerza klucz o treść poprawki. Oryginał pozostaje w `sessions`.

## Koszt utrzymania i warunki dalszego wdrożenia

Demo korzysta z biblioteki standardowej i istniejących zależności. Nie wymaga abonamentu ani stale działającej usługi. Przybywa jeden wiersz na sesję oraz jeden na unikalną korektę. Wznowienie i raport wczytują całą historię do pamięci. Dłuższy eksperyment wymaga pomiaru czasu odtworzenia, limitów retencji, kopii zapasowych i testu odzyskiwania.

Przed kolejnym etapem wymagane są:

- [ ] zatwierdzenie źródła, licencji, kalendarza rynku, strefy czasowej i momentu publikacji świec,
- [ ] powiązanie z aktualną decyzją q19, wersją kodu i niezmiennym zestawem parametrów,
- [ ] kontrola gotówki, krótkiej sprzedaży, limitów pozycji, poślizgu i częściowych realizacji,
- [ ] uzgodnienie z q2 na dłuższej próbie, testy awarii, niezależny przegląd korekt i rozbieżności,
- [ ] wyznaczenie opiekuna, budżetu danych i infrastruktury, monitoringu luk oraz procedury zatrzymania.

Podłączenie brokera, rzeczywiste zlecenia i wdrożenie ciągłe pozostają poza zakresem.
