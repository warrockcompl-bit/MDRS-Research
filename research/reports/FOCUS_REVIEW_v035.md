> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.35 — przegląd decyzyjny i źródła, 2026-11-29

## Fabryczne możliwości i ceny
Źródła pierwotne:
- https://www.noktadetectors.com/metal-detector/simplex-ultra/ — 15 kHz, 30 stopni czułości, SX28, 1.2 kg, pełna regulacja audio, ID depth, recovery, GB auto/manual, 2300 mAh, 3 lata.
- https://www.minelab.com/tech-specs/x-terra-pro/ — 5/10/15 kHz Park/Field, 8 kHz Beach; V12X, 1.3 kg, 5100 mAh, 25 stopni czułości, brak Iron Bias, audio proprietary.
- https://uk.minelab.com/tech-specs/vanquish-360 — Multi-IQ, V10X, 1.16 kg, 5 stopni czułości, 3 tony, 6 segmentów dyskryminacji, bez wireless, 5 m; tabela zawiera wewnętrznie sprzeczne pola wired audio / output i bluetooth, FAQ i opis produktu rozstrzygają brak bezprzewodowego audio.
- https://www.minelab.com/faq-global/ — 360 Iron Bias stały 2, 460/560 auto ground balance, x60 kompatybilne V8X/V10X/V12X i EQX06/11/15; Pro również V8X/V10X/V12X/EQX. Pro proprietary ML85/105/WM09, 360 bez wireless. **Korekta v0.32: 360 NIE posiada Field mode; ogólny FAQ opisuje funkcje całej serii, nie wszystkie modele.** Specyfikacja 360: Park, Beach, All Metal.
- https://usa.minelab.com/x-terra-pro-software-upgrade — wersja 1.79.0-3.3.4, continuous auto noise cancel, oficjalny rollback i odzyskiwanie po przerwaniu fabrycznej aktualizacji; deklaracja producenta nie jest wynikiem własnego testu i nie obejmuje custom firmware.
- https://www.noktadetectors.com/metal-detector-accessories/simplex-ultra-accessories/ — SX24 i SX35.
- https://coiltek.com.au/coils/nox-series/ — wcześniejsze źródło w practical_evidence_v020.md; dodatkowe cewki dla obu Minelabów, brak dowodu na konwersję elektroniki.
Ceny brutto odczytane z MTZ (nie pełny ranking rynku):
- Ultra 1099 PLN, 30 dni 1199 PLN, akcja 27–30.11.2026: https://www.mtzwykrywacze.pl/pl/p/BLACK-WEEK-Cyber-Monday-wykrywacz-metali-Nokta-SIMPLEX-ULTRA/406
- Pro 1275 PLN, 30 dni 1559 PLN: https://www.mtzwykrywacze.pl/pl/p/Minelab-X-Terra-Pro-BLACK-WEEK-Wodoszczelny-PROMOCJA-/273
- 360 999 PLN, 30 dni 1249 PLN: https://www.mtzwykrywacze.pl/pl/p/Minelab-Vanquish-360-BLACK-WEEK-NOWY/377
Nie zweryfikowano końcowej dostępności ani dostawy w koszyku. Rekomendacja ekspercka: Ultra jako domyślny balans wyposażenia, ceny i regulacji; Pro jako alternatywa dla eksperymentów z częstotliwością i cewkami; 360 jako tańsza opcja Multi-IQ bez rozbudowanej konfiguracji. Nie ustalono zwycięzcy głębokości: brak kontrolowanego testu wszystkich trzech.

## Społeczność i narzędzia
- https://www.geotech1.com/forums/forum/technology/coils/444307-coil-equinox-for-minelab-vanquish — post 11 z 7.01.2026: Carl-NC raportuje TX 150 uH Pro i 100 uH Equinox; nie specyfikacja każdej cewki, nie BOM głowicy. Odnaleziono ponownie wcześniej znany wynik.
- https://www.detectorprospector.com/topic/21839-equinox-vanquish-xterra-pro-manticore-coil-hacks/ — dyskusja o własnych cewkach, adapterach i elektronice Equinox z 2023, nie dowód custom FW ani zgodności z 360.
- https://www.reddit.com/r/metaldetecting/comments/1cdyp5g — wynik wyszukiwania wskazuje autora naprawy Equinox 800 i częściowego RE USB, pełny wątek niedostępny w tej sesji, nie znaleziono repozytorium z wynikami. Nie przenosić na Pro.
- https://github.com/takzen/metal-detector-studio — rzeczywisty projekt GPL-3.0, diagnostyka I/Q i ADC przez USB/UART, obsługa własnych profili; lista urządzeń nie obejmuje naszych trzech. Wymaga źródła telemetrii. Nie uruchomiono.
- https://github.com/takzen/metal-detector-dsp — MIT, notebooki i symulacja DSP, nie kod fabryczny. Nie uruchomiono.
- https://github.com/Ronin0000/OpenDD-MF — STM32H723 + pasywna DD; autor oznacza V1 jako w toku/scaffolding; nie zamiennik firmware.
- https://github.com/ARM-software/CMSIS-DSP — optymalizowane jądra Cortex-M; potencjalny materiał referencyjny DSP, brak kodu Nokta.
- https://github.com/icsharpcode/ILSpy — dekompilacja aktualizatora .NET Nokta; https://github.com/NationalSecurityAgency/ghidra — Minelab x86 i porównanie funkcji BSim; https://github.com/desowin/usbpcap — pasywny capture USB na Windows; https://github.com/ReFirmLabs/binwalk — formaty firmware. Nie zainstalowano. Preflight PATH: objdump, openssl i java obecne, ghidra/analyzeHeadless/ilspycmd/dotnet/mono/wine/tshark/binwalk nie znalezione. Brak runtime Windows i sprzętu w środowisku. Nie wykonywać ponownie tego samego skanowania w zastępstwie brakującego dowodu.
Wyszukiwanie publiczne GitHub, GitLab, Codeberg (robots.txt), Geotech, DetectorProspector, Reddit, producentów i sklepów. Brak potwierdzonej gotowej modyfikacji dla dokładnego modelu; wyniki nie są dowodem nieistnienia. Nie pobrano i nie uruchomiono narzędzi zewnętrznych.

## Zachowane wyniki, nie powtarzane
- v0.24: STM32F401VBT6 na zdjęciu Ultra, wspólna płyta serwisowa BT/Ultra. Nie dowód możliwości rozszerzenia Ultra o funkcje Legend. v0.25–29: statyczna analiza aktualizatora, brak plaintextu. Weryfikacja SHA-256 lokalnego ZIP: 61de661b4ae9b2ab28577bc3f983475b3447337d6f7a8980cfebec798a6dddd8.
- v0.22/23: Pro nRF5340 radio, nie procesor detekcji; różna obsada Pro/Equinox. Pro/Elite niepotwierdzona równoważność. SHA-256 oryginalnego EXE Pro: 6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d.
- 360: brak publicznego konkretnego pakietu x60 i czytelnej płyty 360; dokumentacja 460/560 nie rozstrzyga.
- Nie wykonano pomiarów fizycznych i nie odzyskano plaintextu. Modyfikacje pozostają hipotezami. Score/Legend i pakiety referencyjne zachowane bez dalszego priorytetu.
