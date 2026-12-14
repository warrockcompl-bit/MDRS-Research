> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.21 — zdjęcia PCB i pasywna analiza widma
Data: 2026-11-28.

## Nowe źródła zweryfikowane wizualnie
- https://device.report/m/faabee68dd15a70d4891f02f109e8530ddf580e4f7c87c5501d610281373ad50.pdf — jednokartkowy dokument EMC Technologies, FCC Z4C-0054A, dwie fotografie stron płytki. Naklejka 5909-0366, widoczna antena PCB i pola testowe. Odczytano obraz strony, nie uzyskano wystarczająco czytelnych oznaczeń głównego MCU. Numer naklejki nie jest zweryfikowanym numerem serwisowym części ani potwierdzeniem rewizji wszystkich egzemplarzy.
- https://pluspda.ru/blog/diy/109344.html — fotorelacja naprawy Equinox 900 z 17 listopada 2026; zweryfikowano fotografie otwartej obudowy i widoczne oznaczenia TXH/TXL, TP500, TP606. Nie potwierdzono pinoutu, parametrów elektrycznych ani zgodności PCB Pro/Elite. Nie należy podłączać przyrządów na podstawie samych oznaczeń.
- https://www.lovecpokladu.cz/en/home/performance-comparison-of-the-new-minelab-multi-frequency-detector-series-9825 — opis porównania TX Elite i Equinox oraz sugestia pasywnej pętli pomiarowej z komentarza z 26 czerwca 2024. Metoda wymaga odpowiedniego pasma i kalibracji; nie jest to własny pomiar.
- https://usa.minelab.com/x-terra-pro-software-upgrade oraz https://www.minelab.com/security-vulnerability — sprawdzone ponownie; nie znaleziono publicznego pakietu Elite. Dokument zdjęciowy Pro FCC 6366015 nadal niedostępny w sprawdzonych kanałach.

## Nowy analizator `tx_spectrum.py`
Tylko lokalne pliki WAV PCM 16-bit. Nie uruchamia aktualizatora ani nie komunikuje się z urządzeniem. FFT radix-2, okno Hann, usuwanie DC, interpolacja maksimum, względne poziomy dB, ostrzeżenie o prawdopodobnym przesterowaniu. Biblioteka standardowa Python.

Przykład (dla nagrania o częstotliwości próbkowania 192 kHz):
```
python tx_spectrum.py capture.wav --n 32768 --low 1000 --high 50000 --count 8
```
Domyślnie pierwszy kanał, pierwsze 32768 próbek. Do analizy innych odcinków używać `--start` (indeks ramki). Górna granica musi być poniżej Nyquista. Do analizy do 50 kHz wymagane próbkowanie powyżej 100 kS/s oraz potwierdzone pasmo analogowe i filtr antyaliasingowy; 192 kS/s jest przykładem, nie gwarancją. Użyć pasywnej sondy indukcyjnej oraz odpowiedniego, bezpiecznego wejścia pomiarowego. Nie podłączać TX detektora bezpośrednio do wejścia audio. Ten sam uchwyt, cewka, geometria, wzmocnienie i warunki w kolejnych pomiarach. Amplituda odbierana zależy też od częstotliwości i charakterystyki sondy; nie jest napięciem TX. Piki FFT mogą być harmonicznymi lub zakłóceniami. Nie przesądzają samodzielnie o Multi-IQ. Brak automatycznego progu odrzucania szumu; słabe piki wymagają interpretacji.

## Walidacja
7 testów syntetycznych PASS, w tym dwa tony 15/42 kHz, odczyt WAV stereo, Nyquist, clipping i brak sygnału. Brak pomiarów fizycznego wykrywacza. Dotychczasowe moduły niezmienione; nie powtarzano ich testów. Nie odzyskano niezaszyfrowanego firmware, głównego MCU ani zgodności Pro/Elite. Nie uruchamiano aktualizatorów.
