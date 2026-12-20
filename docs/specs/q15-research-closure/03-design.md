# Projekt i weryfikacja

`research.documentation` grupuje sekcje dziennika według ID. `read_state` zapisuje liczbę wpisów i powód braku zamknięcia. [Format CLI](../../CLI-REFERENCE.md#plan) wiąże ID z commitem otwarcia. Wynik bramki pochodzi ze znacznika i jest porównywany z lokalnym przebiegiem, gdy jest dostępny. Bez magazynu badacz odpowiada za poprawne przepisanie bramki. Funkcja `concluded_status` łączy ją z werdyktem rekordu.

W ośmiu dawnych wpisach dodano tylko znacznik przed wnioskiem. Tekst po nagłówku wniosku stanowi uzasadnienie aż do sekcji „Co dalej”. Zgodnie z ADR-0010 testy używają danych syntetycznych. Nie publikujemy danych rynkowych ani nie powtarzamy otwarć.

Test `uv run pytest -q tests/test_plan_command.py` sprawdza m.in. przejście dla `mom_v1` od dwóch obserwacji (`blocked`) przez zapis otwarcia (`pending`) do ręcznie uzupełnionego wniosku (`done`).
