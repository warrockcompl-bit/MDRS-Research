> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.221 — poprawność instrukcji geometrii pilota

Baza: oficjalne v0.220 (SHA-256 ZIP `4d60a65c50227ca8602fafdf1acd823d09fe20ef6818192ca3f5afd4dd0a4518`, manifest `b93c245484a7f3c491643ecad56b0a99e398bcc570c94c2eca604206bedbc8e1`). Zasady `PROJECT_RULES.md` bez zmian; przypięta wersja PDS 1.11.9 zachowana, niezweryfikowana ponownie.

## Błąd i rozwiązanie

Rejestrator dotychczas dobierał instrukcję ułożenia wyłącznie na podstawie klasy `truth`. W v0.220 wszystkie trzy warunki z monetą mają `truth=nonferrous`, chociaż jeden wymaga monety izolowanej bez żelaza, a dwa różnią się odstępem od gwoździa. Stara etykieta „moneta obok zelaza” mogła skłonić do wykonania niewłaściwego pomiaru. To zagrożenie dla interpretacji wyników, nie dowód, że dotychczas wykonano taki błędny pomiar.

Dla planu o dokładnym SHA-256 `dfc5ae21d43e3ac871f9584f5dd943b6509f72f463a945128bae0d13b64f1969` instrukcje są teraz przypisane do pięciu scenariuszy. Pierwsza obserwacja pary prosi o przygotowanie nowego ułożenia, druga o jego zachowanie. Przy wznawianiu w połowie pary zachowano poprzednie ostrzeżenie. Na początku sesji jest informacja o odłączeniu USB i zastosowaniu wcześniej ustalonych wymiarów. Pozostałe plany zachowują wcześniejsze instrukcje. Nie zmieniono planu, harmonogramu, klasyfikacji, formatu SQLite, eksportu, weryfikacji ani parametrów detektora.

## Testy i ograniczenia

Nowe przypadki obejmują całą interaktywną sesję (40 obserwacji, pięć warunków, 20 komunikatów o zmianie i 20 o zachowaniu geometrii) i wznowienie pojedynczej obserwacji w połowie pary. Testy są syntetyczne. Osobno odzyskano już wcześniej znany raport fizycznej inwentaryzacji z biblioteki (6818 B, SHA-256 `d652157021b4755b98c98a9a2efdf1d587732f73c8bd9e426aa829bc8c0f3ecf`), wykonano test `test_xterra_identity_v167.py::test_physical_report` z GCC i Clang i zachowano wyłącznie zagregowane wyniki. Nie jest to nowy odczyt urządzenia; prywatny plik nie jest dołączony. Brak oryginalnego PCAPNG pozostaje odnotowany w raporcie v0.193. Nie ponawiano zamkniętych skanów ani zapytań serwisowych.

Brak nowego materiału formatowego/wykonywalnego Control Pod: odzyskanie firmware pozostaje BLOCKED. Windows, rzeczywiste próby detekcji i Flash NOT_RUN. Dowody regresji w `regression_evidence_v221/`.
