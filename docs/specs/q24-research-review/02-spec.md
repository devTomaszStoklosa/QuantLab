# Role i reguły recenzji

Jedna historia obejmuje jedną hipotezę i jednego autora. W zespole wskazujemy jednego innego recenzenta. Każdy pozostały uczestnik jest czytelnikiem. Wszyscy mogą czytać historię w każdym stanie. Tabela wylicza wszystkie dopuszczalne operacje.

| Zdarzenie | Stan przed → po | Autor | Recenzent | Czytelnik |
|---|---|---|---|---|
| draft | początek lub dowolny poza archived → draft | tak | — | — |
| submit | draft → in_review | tak | — | — |
| comment | każdy aktywny → bez zmian | tak | tak | tak |
| request_changes | in_review → changes_requested | — | tak | — |
| approve | in_review → approved | — | tak | — |
| withdraw | approved → in_review | — | tak | — |
| archive | approved → archived | tak | — | — |
| archive (tylko solo) | in_review → archived | tak | brak roli | — |

- Klucz oceny to ID hipotezy, dodatnia wersja decyzji q19 i pełny SHA commitu zawierającego materiał. Każdy nowy commit wymaga nowego draftu, nawet bez zmiany decyzji. Wersja nie może maleć, SHA nie może się powtórzyć w kolejnym drafcie. Pozostałe zdarzenia wskazują dokładnie bieżącą parę wersji i SHA.
- Po prośbie o poprawki autor publikuje nowy draft. Po wycofaniu zgody recenzent może ocenić ponownie tę samą wersję. Historia zachowuje poprzednie oceny. Komentarz nie zastępuje decyzji.
- Archiwizacja zamyka historię. Późniejsze zmiany wymagają nowego PR z odnośnikiem do poprzedniego, bez dziedziczenia zgody. Archiwizacja recenzji jest niezależna od rodzaju decyzji q19.
- Wariant solo wymaga jawnego `"reviewer": null`. Autor zgłasza materiał do własnego przeglądu i archiwizuje go bez stanu approved. Przejście na tryb zespołowy wymaga nowej historii.
- Recenzja dotyczy jakości opisu. Żadne zdarzenie nie zapisuje werdyktu, nie otwiera holdoutu i nie zmienia decyzji badacza.
