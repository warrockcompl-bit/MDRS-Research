> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.20 — praktyczna ocena rozbudowy i punkt decyzyjny
Data weryfikacji: 2026-11-28. Aktualizacja dokumentacji; kod v0.19 bez zmian.

## Zweryfikowane źródła publiczne
- Minelab FAQ: https://www.minelab.com/faq-global/ oraz https://uk.minelab.com/faq-uk/ — Pro, Elite i VANQUISH 60 obsługują V8X/V10X/V12X oraz EQX 06/11/15. Pro/Elite mają firmowe audio (nie standardowe Bluetooth); 460/560 obsługują LE Audio LC3, 360 nie ma audio bezprzewodowego. W 360 Iron Bias jest stały (2), w 460 regulowany 0–2, w 560 −1–2. Deklaracje producenta, nie własny test.
- https://www.minelab.com/blog/article/minelab-coil-compatibility-find-the-right-coil-for-your-detector — Equinox obsługuje EQX, nie VX. Artykuł opisuje starszą rodzinę Vanquish x40; dla x60 używać FAQ.
- https://coiltek.com.au/coils/nox-series/ — aktualnie wymienione 10×5 i 18 cali NOX, zgodne z Equinox 600/700/800/900, Pro, Elite i Vanquish 360/460/560. Nie zakładać dostępności historycznych rozmiarów.
- https://www.lovecpokladu.cz/home/jak-vyrobit-bezdratovy-modul-ze-sluchatek-ml85-a-ml80-9484 — udokumentowany projekt przeniesienia elektroniki słuchawek do drukowanej obudowy modułu audio. Dla Pro używać zgodnej elektroniki ML85; ML80 nie jest zamiennikiem zgodnym z Pro. Nie testowano samodzielnie.
- https://www.geotech1.com/forums/forum/technology/coils/444307-coil-equinox-for-minelab-vanquish — wypowiedź z 2026-01-07: przykładowe indukcyjności TX 150 µH (Pro) i 100 µH (Equinox). Nie jest to specyfikacja wszystkich cewek ani dowód identyczności płyt.
- https://www.geotech1.com/forums/forum/technology/tech-forum/453141-minelab-multi-iq-vs-multi-iq-or-why-x-terra-elite-and-equinox-coils-don-t-work-on-the-manticore — dodatkowy pomiar EQX 11 119 µH; omówienie przebiegów TX. Źródło społecznościowe, brak własnej walidacji.
- https://www.minelab.com/security-vulnerability — nadal brak Elite i Vanquish x60 w publicznej tabeli aktualizacji; x40 1.1 nie jest aktualizacją x60. FAQ deklaruje obsługę aktualizacji x60, ale nie znaleziono pakietu w dostępnej publicznej treści. Nie dowodzi braku pakietu w kanałach serwisowych.
- https://uk.minelab.com/vanquish-360 — V10X w komplecie, Multi-IQ, stałe Iron Bias, 5 poziomów czułości.

## Test rozstrzygający (plan, niewykonany)
Jeśli możliwe jest pożyczenie Pro i Elite: użyć tej samej fizycznej cewki V12X; zapisać wersje firmware, ustawienia, poziom baterii, warunki i tło EMI. Pasywną małą cewką pomiarową w stałym uchwycie zbierać sygnał TX bez połączenia elektrycznego z detektorem. Porównać tryb 15 kHz Park/Field obu urządzeń, następnie Multi-IQ Elite; zanotować częstotliwości, widmo i amplitudę względną. Widmo nie ujawnia samo w sobie algorytmu odbiorczego i nie dowodzi możliwości odblokowania. Następnie na wspólnej cewce i w tym samym gruncie porównać powtarzalność sygnału i ID tych samych przedmiotów z żelazem i bez, przy kontrolowanej głębokości, kierunku oraz prędkości ruchu. Wykonać serię powtórzeń i odnotować fałszywe sygnały; bez przypisywania hipotetycznych wyników.

## Status decyzji
Nie ma potwierdzonego odblokowania Multi-IQ, odzyskanego plaintextu ani zidentyfikowanego głównego MCU. W tym środowisku brak Wine/Windows. Dalsze iteracje kodu statycznego nie są warunkiem zakupu. Pro: interesujący badawczo i konfigurowalny fabrycznie. Vanquish 360: fabryczne Multi-IQ przy mniejszej konfiguracji, ten sam ekosystem cewek. Simplex Ultra: konfigurowalny, odmienny ekosystem. Wybór powinien zakładać wyłącznie funkcje fabryczne. Nie uruchomiono aktualizatorów, nie wykonano pomiarów sprzętowych i nie testowano modyfikacji.
