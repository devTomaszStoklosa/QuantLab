# q22 · Nawigacja w React

`route.ts` czyta fragment adresu przez `useSyncExternalStore` i nasłuchuje `hashchange`. Funkcje `href` kodują parametry w kolejności wyboru. Walidacja kodowania poprzedza `URLSearchParams`, który sam zastąpiłby uszkodzone znaki. Historia przeglądarki przechowuje kolejne wybory.

`App` buduje menu QuantForge i przekazuje migawkę Overview do listy i diagnostyki. Zmiana widoku przenosi fokus do obszaru treści, zmiana filtrów pozostawia go na kontrolce. Bez ID dziennik, jakość i raporty proponują wybór z rejestru. Szczegóły wykorzystują wspólne panele dowodów. Widoki decyzji, diagnostyki i raportów nie pobierają transakcji ani krzywej kapitału.

Wszystkie odczyty korzystają z istniejących endpointów GET. Komendy raportu przyjmują ID zgodne z walidacją eksportera. Zgodnie z ADR-0010 do dokumentacji trafiają wyłącznie [diagnostyka demo](quality360.png) i [instrukcje raportów demo](reports1280.png) z syntetycznego magazynu.
