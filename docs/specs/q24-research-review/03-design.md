# Prototyp recenzji przez GitHub PR

[ADR-0012](../../adr/0012-research-review.md) rekomenduje pozostanie przy PR. [Macierz przejść](02-spec.md) obowiązuje niezależnie od tego, jakie przyciski pokazuje GitHub.

## Proces zespołowy

1. Autor sprawdza lokalny raport Audit [q21](../q21-reports/02-spec.md) i historię q19. Do commitu trafiają wniosek q15, identyfikatory, wersja decyzji i dozwolone agregaty. W opisie PR autor wypełnia [szablon](pr-template.md) po utworzeniu commitu. SHA materiału to head PR, odrębny od commitu otwarcia holdoutu.
2. Przy zgłoszeniu do oceny autor wskazuje recenzenta. Ten porównuje diff i wniosek z publicznym materiałem. Jeśli potrzebuje lokalnych danych, a nie ma do nich legalnego dostępu, odnotowuje ograniczenie i wstrzymuje zgodę.
3. Dla każdej oceny zachowujemy link do recenzji GitHub, konto, czas, hipotezę, wersję i SHA. Approve i Request changes odpowiadają zdarzeniom recenzenta. Wycofanie zgody dokumentujemy osobnym wpisem recenzenta z odnośnikiem do poprzedniej oceny, bez kasowania historii. Zwykła dyskusja to comment.
4. Po każdym pushu autor ponownie zgłasza materiał. Przed zamknięciem sprawdza aktualny head, wersję q19 i ostatnią ważną zgodę. Zmiana wniosku wymaga commitu, sama edycja opisu PR nie wystarczy. Po archiwizacji zachowujemy link do PR.

## Demo offline

Z katalogu repozytorium po `uv sync` uruchom:

```sh
uv run python -m quantlab.research.review docs/specs/q24-research-review/demo.json
uv run pytest -q tests/test_research_review.py
```

[Historia](demo.json) używa fikcyjnych loginów i SHA. Agregaty w szablonie pochodzą z syntetycznego magazynu `presentation/fixtures/results`. Każde zdarzenie dziedziczy ID hipotezy z nagłówka. Loginy podajemy małymi literami. Kolejność w tablicy określa chronologię.

Wynik dla `demo_momentum team` (13 zdarzeń, SHA skrócone w tabeli):

| Wersja i commit | Przebieg | Wynik |
|---|---|---|
| v1 a… | Anna zgłasza szkic. Ola komentuje. Jan prosi o poprawki. | Po komentarzu nadal in_review, potem changes_requested. |
| v1 b… | Anna poprawia materiał i ponawia zgłoszenie. Jan zatwierdza, wycofuje zgodę i zatwierdza ponownie. | approved → in_review → approved |
| v2 c… | Anna zmienia decyzję. Jan ocenia nową wersję po ponownym zgłoszeniu. Anna zamyka PR. | draft → in_review → approved → archived |

W kopii pliku zmień SHA w zdarzeniu 12 na SHA z wersji 1. Walidator zwróci kod 2 i `Event 12: missing or stale evidence`. Przy poprawnej historii wypisuje wszystkie przejścia i zwraca 0.

Moduł [review.py](../../../src/quantlab/research/review.py) tylko odczytuje plik i odtwarza stany. Nie sprawdza autentyczności kont, kompletności listy zdarzeń ani zgodności SHA i wersji z zewnętrznymi systemami. Wynik demo nie jest dowodem rzeczywistej recenzji. Nie są potrzebne tokeny, wysłanie PR ani zmiany w API.
