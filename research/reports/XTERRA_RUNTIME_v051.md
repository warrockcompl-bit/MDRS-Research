> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# X-Terra Pro — obserwacja dynamiczna v0.51

Źródło: `offline-observation_v051.json`, raport użytkownika z uruchomienia niezmienionego aktualizatora Windows. SHA-256 raportowanego EXE zweryfikowano względem dostarczonego pliku i `results.json`. Kod zakończenia 0. Zaobserwowano utworzenie dwóch plików tymczasowych o rozmiarze 2 019 400 B oraz ich usunięcie. Czasy obserwacji: 54–105 ms i 105–156 ms (polling 50 ms, nie rzeczywiste czasy operacji).

Oba rozmiary odpowiadają dokładnie wcześniej wydobytym kontenerom MLB v3. Hipoteza: aktualizator wypakowuje oba zasoby podczas uruchamiania. Nie potwierdzono zgodności bajtowej, odszyfrowania, miejsca wykonywania deszyfrowania, protokołu USB ani stanu zabezpieczeń urządzenia. Raport metadanych nie weryfikuje odłączenia urządzenia i sieci.

`xterra_reference_hashes_v051.json` zawiera SHA-256 pełnych kontenerów z oryginalnego EXE na podstawie zapisanych wcześniej offsetów i rozmiarów. To wzorce dla porównania przyszłych obserwacji, nie dowód treści plików tymczasowych.

Priorytet: X-Terra Pro; pozostałe modele jako odniesienie. Nie powtarzać uruchomienia obserwatora metadanych. Następny rozstrzygający dowód: identyfikacja interfejsów USB po podłączeniu fizycznego egzemplarza, bez zapisu firmware. Ewentualny odczyt sum kontrolnych plików tymczasowych wymaga osobnej obserwacji zawartości; nie jest warunkiem rozpoczęcia diagnostyki USB. Nie wykonywać aktualizacji tylko w celu zdobycia danych bez potrzeby i planu odzyskania.

Zmiany dokumentacyjne, kod i testy bez zmian.
