# 0012. Recenzja wersji wniosku badawczego

Status: Proposed

## Context

Zamknięcie w dzienniku (q15) i decyzja o dalszym kroku (q19) pochodzą od badacza. Zespół chce znać autora niezależnej oceny konkretnej wersji, także po poprawkach. [ADR-0006](0006-dotnet-react-presentation-layer-only.md) pozostawia API prezentacji tylko do odczytu. [ADR-0010](0010-public-repo-data-boundary.md) ogranicza zawartość publiczną również w komentarzach i załącznikach.

## Decision

Dla małego zespołu rekomendujemy PR na GitHubie. Osobny serwis na tym etapie jest zbędny.

| Kryterium | GitHub PR | Osobny serwis zapisu |
|---|---|---|
| Uprawnienia | Istniejące konta, jeden wskazany recenzent. Zespół ręcznie sprawdza jego niezależność i aktualny SHA. | Trzeba wdrożyć logowanie, role, rozdział obowiązków i odbieranie dostępu. Możliwe reguły per badanie. |
| Audyt | Identyfikator PR, recenzji, konto, czas, commit i decyzja w historii. Opis PR jest edytowalny. Samo scalenie niczego nie poświadcza. | Można wymusić spójność z wersją q19 przy zapisie. Potrzebne są dziennik zdarzeń, retencja, kopie i testy odtworzenia. |
| Koszt | Istniejący hosting i ręczna kontrola przy każdej zmianie. | Rozwój, hosting, monitoring, aktualizacje i obsługa incydentów. |
| Prywatność | Loginy, komentarze i materiał widoczne publicznie, również w kopiach repozytorium. | Widoczność można zawęzić, ale operator odpowiada za dane i logi. |
| ADR-0010 | Tylko publiczny wniosek, identyfikatory i dozwolone agregaty. Raport Audit q21 pozostaje lokalny. | Prywatność serwera nie daje prawa do redystrybucji cen. Domyślnie ta sama granica, każda zmiana wymaga weryfikacji licencji i nowego ADR. |

## Consequences

[Prototyp q24](../specs/q24-research-review/03-design.md) odtwarza reguły na syntetycznej historii. Nie uwierzytelnia osób ani nie blokuje merge. GitHub pozwala edytować treści, dlatego dowodem jest recenzja przypięta do wersjonowanego materiału, a nie aktualny opis PR. Brak dowodu oznacza brak niezależnej zgody.

Wrócimy do decyzji, jeśli recenzenci nie będą mogli korzystać z GitHuba, potrzebne będą prywatne dyskusje, niezmienna retencja audytowa lub atomowa kontrola wersji przy zapisie q19. Wtedy najpierw sprawdzimy, czy wystarczą mechanizmy GitHuba. Jeśli nie, zaprojektujemy oddzielny serwis z własną autoryzacją i polityką retencji, zachowując API prezentacji tylko do odczytu.
