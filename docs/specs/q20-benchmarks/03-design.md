# Przepływ danych

CLI przekazuje do reporting/benchmarks.py te same świece i przebieg co do oceny strategii. Python wybiera kolumny po identyfikatorach i wyrównuje je do dat wyceny. Zapisuje agregaty w [magazynie](../../RESULTS-STORE.md) albo w nowym rekordzie otwarcia. Rejestr kopiuje je do odpowiedniej partycji q18. API odczytuje JSON, React formatuje go w szczegółach i porównaniu oraz w eksporcie CSV.

Historyczne rekordy pozostają bez zmian. Brak sekcji oznacza brak zapisanego benchmarku. Nie pobieramy danych do rekonstrukcji. Testy w tests/reporting/test_benchmarks.py sprawdzają wzory, dryf wag, brak sesji i różne waluty. Przykład dla N=2, s=(1%,5%), b=(0%,2%) daje Active 4%, TE 2%, IR 2, alpha 2%, beta 2.
