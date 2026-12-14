# MDRS Research — badania Minelab X-Terra Pro i DSP wykrywaczy metali

[English](README.md) · [Pobierz v0.1.0](https://github.com/warrockcompl-bit/MDRS-Research/releases/tag/v0.1.0) · [Wyniki badań](research/STATUS.md) · [FAQ / najczęstsze pytania](docs/FAQ.md) · [Uruchomienie](docs/REPRODUCE.md)

Niezależny projekt badawczy poświęcony wykrywaczom metali: formatom aktualizacji firmware, elektronice, algorytmom VLF/DSP, demodulacji I/Q, śledzeniu gruntu, identyfikacji i separacji celów. Głównym urządzeniem jest **Minelab X-Terra Pro**; pozostałe modele są materiałem porównawczym.

**Nie odzyskano wykonywalnego kodu detekcji X-Terra Pro. Nie potwierdzono możliwości odblokowania Multi-IQ, zwiększenia zasięgu ani wgrania własnego firmware.** Publiczne wydanie zawiera oryginalny kod badawczy Python/C99, testy, plany kontrolowanych prób i historyczne wyniki. Nie jest programem do aktualizacji urządzenia.

- [Wyniki i granice dowodów](research/STATUS.md)
- [Indeks raportów](research/INDEX.md) — 145 raportów oraz [pełny katalog narzędzi](docs/TOOL_CATALOG.md)
- [Analiza firmware](docs/FIRMWARE.md), [DSP](docs/DSP.md), [elektronika](docs/HARDWARE.md), [pomiary](docs/MEASUREMENTS.md)
- [Instrukcja uruchomienia](docs/REPRODUCE.md), [testy](docs/VALIDATION.md), [źródła](docs/DATA_SOURCES.md)
- [Otwarte pytania](research/OPEN_QUESTIONS.md), [zasady współpracy](CONTRIBUTING.md)

Poszukujemy współpracy osób mających doświadczenie w STM32, analizie aktualizatorów, pasywnej diagnostyce USB/HID i cyfrowym przetwarzaniu sygnałów. Szczególnie cenne są nowe dowody odnoszące się do dokładnego modelu i rewizji, niezależne odtworzenia wyników oraz falsyfikacja hipotez. Bez obietnic modyfikacji urządzenia i bez publikacji poufnych materiałów producenta.

Wybrane testy publikacyjne: **708 PASS + 263 podtesty** na Linux x86-64. Obejmuje to zachowane wyniki trzech wcześniejszych niezmienionych zestawów i dwa nowe zestawy. Pełna regresja, Windows i pomiary fizyczne nie zostały zakwalifikowane.

## Pierwsze uruchomienie

Pobierz kod z wydania v0.1.0 lub sklonuj repozytorium poleceniem `git clone --branch v0.1.0 --single-branch https://github.com/warrockcompl-bit/MDRS-Research.git`. W katalogu projektu uruchom `python lab/ground_tracking_model.py` (wystarczy standardowy Python). Otrzymasz dziewięć syntetycznych scenariuszy modelu śledzenia gruntu. Nie są to pomiary wykrywacza. [Dalsze przykłady i testy](docs/REPRODUCE.md#worked-examples).

[Audyt po publikacji i dodatkowe testy](docs/PUBLICATION_AUDIT.md) rozdzielają oryginalną kwalifikację wydania od nowych kontroli. Zapraszamy do [zgłaszania wyników](https://github.com/warrockcompl-bit/MDRS-Research/issues/new/choose) i [dyskusji](https://github.com/warrockcompl-bit/MDRS-Research/discussions).

## Jak pomóc w projekcie?

[Zgłoszenie nr 1](https://github.com/warrockcompl-bit/MDRS-Research/issues/1) zbiera wartościowe dowody i niezależne wyniki badań. [Zgłoszenie nr 2](https://github.com/warrockcompl-bit/MDRS-Research/issues/2) jest prostym zadaniem dla nowych współpracowników: odtworzenie przykładu syntetycznego na Windows lub macOS, bez dodatkowego sprzętu. Oba zadania są dobrowolne i nie wymagają modyfikowania wykrywacza.
