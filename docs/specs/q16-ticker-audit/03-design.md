# Projekt kontroli

Python porównuje identyfikator hipotezy, dostawcę, granice obu okresów, wersję reguł, SHA-256 serializacji JSON modelu Universe, wykluczenia i przycięte przedziały członkostwa byłych członków. Zmiany formatowania YAML nie wpływają na odcisk. Ponowienie audytu przy zmienionych metadanych zastępuje decyzje nowym szkicem. Recenzja jest lokalnym plikiem zaufanego badacza. Walidacja działa offline i nie sprawdza aktualności katalogu dostawcy w sieci.

CLI oraz plan korzystają z validate_review. Tiingo udostępnia osobny odczyt cached_bars bez zapisu i bez pobierania brakujących cen. Metadane mają własny cache. Zgodnie z ADR-0010 pliki robocze pozostają lokalne. Do results_store trafiają tylko zagregowane diagnostyki odczytywane przez API .NET. UI rozpoznaje brak wpisu w archiwalnym przebiegu jako unknown.

Testy w tests/test_ticker_audit.py używają fikcyjnej historii zmian i dostawcy, który zgłasza błąd przy próbie pobrania cen.
