# Zapis i odczyt

Python sprawdza poprzednika i powiązania po wyłącznym utworzeniu pliku .pending. Publikuje cały łańcuch przez atomową zamianę JSON. Po awarii procesu przed zamianą administrator może usunąć .pending po sprawdzeniu, że zapis już nie trwa. Rozdzielenie katalogów chroni historię przy wymianie przebiegu. ID starszych wyników zachowują pochodzenie decyzji, sam magazyn przechowuje tylko ostatni przebieg.

API odczytuje [kontrakt](../../RESULTS-STORE.md) i sprawdza kolejność wersji. React wyświetla powiązanie ze starszym przebiegiem. Plan akceptuje decyzję dla aktualnego przebiegu jako „Co dalej” wyłącznie po sprawdzeniu pozostałych elementów wniosku.
