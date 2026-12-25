# Reguły decyzji (#194)

Badacz podaje hipotezę z rejestru, ID aktualnego przebiegu, autora i uzasadnienie. Dostępne są archive, monitor (z warunkiem), research_further (z ID innej hipotezy w rejestrze), paper_candidate i data_review. Żaden typ nie uruchamia zleceń.

Pierwsza wersja ma numer 1. Przy każdej zmianie badacz wskazuje poprzednią wersję. Z dwóch prób zapisu na tej samej wersji wygrywa jedna. Walidacja i szkic narracji nie dopisują wpisów. Ekran pokazuje historię od najstarszej decyzji, oznacza bieżącą lub informuje o braku wpisu.

Test demo przechodzi od monitor do archive i porównuje pliki wyników i otwarcia bajt po bajcie. Testy API i ekranu korzystają z tej samej historii.
