> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.23 — controlled comparative measurement protocol

No physical detector or measured waveform is included. All examples are synthetic. The objective is to distinguish practical performance from the unverified hypothesis of a software-only Multi-IQ restriction.

## Passive transmit measurement
- Use a galvanically isolated, passive pickup loop at fixed distance and orientation; do not connect directly to the detector's driven coil or use a grounded oscilloscope probe across a bridge output. Use appropriate attenuation and equipment input limits. No opening or modification is needed.
- Prefer a real 192 ksample/s capture chain with known analog bandwidth and anti-alias filtering; a 48 ksample/s audio input cannot characterize signals through 50 kHz. A 96 ksample/s chain is also inadequate for that entire band. Do not upsample to imply greater bandwidth. Disable AGC, filtering and noise cancellation when possible.
- Capture 16-bit PCM WAV with fixed gain, detector stationary, coil away from metal, each factory profile/frequency separately. Capture baseline with detector off. Record actual sample rate, gain, coil, firmware, sensitivity, ground/noise cancel, mode, device revision and geometry. Repeat after repositioning and on another session.
- Run `python bench_analysis.py spectrum capture.wav --windows 8 --high 50000`. Use a lower high limit if capture bandwidth is lower. Compare peak persistence, harmonic candidates and clipping. A PWM or square-wave transmitter has multiple harmonics without necessarily processing multiple frequency channels. Aliasing, interference and gain changes can mimic peaks. No claim about RX or DSP can be made from TX alone.

## Paired detection trial
- Compare matched conditions: for Pro/Elite/Equinox use the same compatible physical EQX coil if available; otherwise record the coil and treat detector+coil as a system. Nokta uses its own coil. Compare factory settings first, then separately tuned profiles. Do not equate numerical sensitivity/recovery scales across vendors.
- Establish clean ground, dry and mineralized soil, coin, small nonferrous target, iron-adjacent coin, and blank controls. Record actual depth, target geometry, spacing, sweep speed, soil/moisture, coil height, EMI, settings and session in a separate log. Randomize order and independent target placement; blind the operator to the target/blank condition where feasible.
- Define hit before test (repeatable signal at the marked target according to a fixed sweep rule). For blank use hit=1 for false alarm. Record target ID only if observed on a hit. Use at least 20 independent paired placements per condition as a starting pilot, more for precision. Repeated sweeps of the same placement are not independent trials.
- Copy `bench_template.csv`, fill two rows per scenario/trial, one per configuration. Use identical trial IDs for the paired conditions. Run `python bench_analysis.py paired data.csv Pro Elite` (replace labels as needed). Results include hit rate, Wilson intervals, discordant pair counts, and median/MAD of ID within each model. Raw IDs are not comparable across dissimilar scales. No real-world performance result until actual trials are collected.

## Purchase decision
A working factory feature is stronger evidence than a hypothetical modification. Do not cross-flash, populate a footprint, or buy a detector solely for an unverified unlock. Revisit firmware investigation only if an official new package, readable board/BOM, or normal runtime trace provides new evidence. No required expenditure or physical detector for the offline tools.

## v0.40 — configuration isolation supplement
See `GROUND_TUNING_v040.md` for mode-local versus global settings, nonpersistent Nokta settings, and the Ground Suppressor coin/blank pilot. Use the actual setting values at each session and after power cycles; preserve the original paired protocol. For multi-configuration classification, use the existing v0.38 `classification_bench.py` interface and matched placements. Do not interpret an iron-only response as coin detection in a mixed placement.

## v0.41 — paired uncertainty
`classification_bench.py` now reports `paired_difference_ci_95` for each metric and stratum (A minus B). The bounds use the discordant counts and are conservative for independent identically distributed paired placements. They are not simultaneous across multiple metrics or model comparisons. See `PAIRED_UNCERTAINTY_v041.md` for interpretation and synthetic examples.

## v0.47 — measured sweep-speed and passive audio/ID supplement
See `SWEEP_AUDIO_EVIDENCE_v047.md` for an independent methodology source, a low-cost timed gate, predeclared pass acceptance, recovery-speed interaction pilot, and limits of phone audio/video. Preserve the existing paired placement schema. No physical data supplied; no raw I/Q inferred from emitted audio.

## v0.50 -- tuned comparison at a common false-alarm constraint
See `FIELD_COMPARISON_v050.md`. Select settings on independent pilot placements, freeze before validation, predeclare the same blank and iron-only false-call constraints for all models, and report uncertainty. Keep factory baseline separate. Noise Cancel after Pro frequency changes; record GB calibration and value. No physical test performed.

## v0.186 — harmonogram prób sparowanych

Zapisz w planie dwie konfiguracje i identyfikatory niezależnych ułożeń. Dla pilotażu można porównać dwa fabryczne ustawienia szybkości reakcji X‑Terra Pro przy tej samej cewce, częstotliwości, czułości i regule przemiatania. Zachowaj osobne kategorie dla pustego miejsca, samego żelaza i monety obok żelaza. `field_plan_example_v120.json` zawiera przykładowe etykiety i służy do przećwiczenia procedury.

```powershell
$plan = 'field_plan_example_v120.json'
$digest = (Get-FileHash -Algorithm SHA256 $plan).Hash
python field_schedule.py $plan --sha256 $digest --seed 186 -o proby.csv
```

W rzeczywistym porównaniu zachowaj plan, zapisany przed pomiarami skrót SHA-256, wybraną liczbę `--seed` i oryginalny harmonogram. W każdym ułożeniu dwa wiersze występują obok siebie. Przy parzystej liczbie prób w kategorii obie konfiguracje zaczynają równie często, a przy nieparzystej różnica wynosi jeden. Arkusz zawiera kolumnę `truth`; jeśli próba ma być zaślepiona, oryginał zachowuje osoba przygotowująca ułożenia.

Na kopii arkusza wpisz w kolumnie `response` po jednej odpowiedzi z listy `none`, `ferrous`, `nonferrous`, `mixed`, `unclassified`. W analizie częściowej pomiń niewykonane wiersze. Wartość `none` oznacza wykonaną próbę bez sygnału. Zachowaj oryginalną kolejność w harmonogramie i odnotuj odstępstwa w dzienniku prób.

```powershell
python field_validation.py $plan obserwacje.csv --sha256 $digest -o wynik.json
```

Na potrzeby formalnego porównania istniejący `field_preflight.py` pozwala wcześniej sprawdzić, czy plan może spełnić założone progi nawet przy idealnych wynikach. Przykład z 20 parami w każdej kategorii służy do pilotażu.

<!-- Historical branch A (v0.187-v0.215) -->

## v0.187 — rejestrator pilotażu

Rozpakuj cały ZIP, uruchom `START_XTERRA_PILOT.cmd` (Windows) lub `python field_recorder.py`. Przy pierwszym uruchomieniu opisz rzeczywiste wartości A/B (np. Recovery 1 i Recovery 3) oraz wspólne ustawienia i geometrię. Nie zmieniaj innych parametrów w ramach porównania. Domyślny plan ma 60 par; jest to pilotaż, nie kwalifikacja poprawy. W każdym ułożeniu wykonaj oba wskazane przebiegi przed zmianą ułożenia. Używaj różnych niezależnych ułożeń, nie traktuj powtórzeń tego samego przemiatania jako kolejnych prób. Rejestrator ujawnia kategorię celu, więc domyślnie nie jest to próba zaślepiona.

Po każdym przebiegu wpisz cyfrę: `0` brak sygnału, `1` żelazo, `2` sygnał nieżelazny, `3` mieszany, `4` sygnał nieokreślony. `q` kończy bieżącą sesję. Każda zatwierdzona odpowiedź jest oddzielną transakcją SQLite. Ponowne uruchomienie w tym samym katalogu wznawia tę samą sesję. Przerwanie w połowie pary wymaga zachowania lub wiernego odtworzenia ułożenia; nie usuwaj selektywnie prób. Pomyłki i odstępstwa zapisz oddzielnie; rejestrator nie edytuje zatwierdzonych odpowiedzi. Przy nieudanej inicjalizacji nie nadpisuje istniejącego pliku sesji.

Plik `pilot-v187.sqlite3` jest źródłem danych. Przy wyjściu tworzony jest osobny katalog `pilot-export-*` z planem, harmonogramem, ukończonymi obserwacjami i raportem. Nieukończone wiersze nie są zastępowane odpowiedzią `none`. Można odtworzyć eksport poleceniem `python field_recorder.py --export-only`. Dla nowego niezależnego pilotażu użyj innej ścieżki `--session`. Można wskazać inny plan przez `--plan`, niezależnie zapisany skrót przez `--sha256` i ziarno przez `--seed` przed rozpoczęciem sesji. Zapisane plan i harmonogram pozostają niezmienne przy wznowieniu.

Rejestrator nie komunikuje się z wykrywaczem, nie sprawdza jego ustawień i nie potwierdza fizycznej poprawy. Testy dotyczą zapisów syntetycznych. Po rzeczywistym pilotażu prześlij katalog eksportu lub jego ZIP; nie trzeba podłączać USB.

## v0.188 — różnicowy pomiar TX ON/OFF

Dla dwóch nagrań PCM16 WAV z identycznym torem i geometrią użyj `python -B tx_baseline.py detector-on.wav detector-off.wav --high 50000` (tylko jeżeli zweryfikowana częstotliwość próbkowania i pasmo analogowe umożliwiają ten zakres). Narzędzie porównuje minimalną amplitudę ON z maksymalną OFF w niepokrywających się oknach. Więcej szczegółów w [raporcie v0.188](XTERRA_TX_BASELINE_v188.md). Nie jest to pomiar wewnętrznego RX ani potwierdzenie Multi-IQ.

<!-- Historical branch B (v0.187-v0.194) -->

## v0.187 — pilotaż Recovery Speed 2 i 3

W X‑Terra Pro wybierz Park 1, 10 kHz i tę samą cewkę. W planie `A_RS2` oznacza Recovery Speed **2** (domyślne dla Park 1), a `B_RS3` oznacza **3**. Przełączaj jedynie Recovery Speed w Park 1. Ustaw i zapisz wspólne parametry przed startem, w tym czułość, dyskryminację, audio, Noise Cancel i Ground Balance. Jeśli do rozróżnienia odpowiedzi żelaznej używasz All Metal, pozostaw go włączonego w obu konfiguracjach. Próby wykonuj w zwykłym trybie detekcji na akumulatorze, po odłączeniu przewodu USB. [Instrukcja Minelab, s. 32](https://www.minelab.com/__files/f/550233/X-TERRA%20PRO%20Instruction%20Manual%20EN.pdf#page=32) · [Ustawienia domyślne, s. 51](https://www.minelab.com/__files/f/501541/X-TERRA%20PRO%20Instruction%20Manual%20EN.pdf#page=51).

**Przed wyjściem.** Plan obejmuje po 20 niezależnych ułożeń dla pustego miejsca, samego żelaza i monety obok żelaza. Przed pierwszym ułożeniem zanotuj wersję oprogramowania, cewkę, ustawienia, grunt i wilgotność, monetę i element żelazny, głębokość, odstęp, orientację, wysokość cewki i tempo. Dla żelaza bez monety utrzymaj tę samą geometrię żelaza co w próbach mieszanych. Ustal sposób i liczbę ruchów cewką, np. cztery przejścia po zaznaczonej osi, dwa w każdym kierunku. Określ z góry zasadę powtarzalności i rozpoznawania klas. Krótką kalibrację wykonaj na osobnych ułożeniach.

```powershell
$plan = 'field_plan_recovery_pilot_v187.json'
$digest = (Get-FileHash -Algorithm SHA256 $plan).Hash.ToLowerInvariant()
$seed = Get-Random -Minimum 1 -Maximum ([long]::MaxValue)
$freeze = @("plan_sha256=$digest", "seed=$seed", "python_version=$(python --version)")
New-Item -Path 'zamrozenie.txt' -Type File -Value ($freeze -join [Environment]::NewLine) -ErrorAction Stop | Out-Null
python field_schedule.py $plan --sha256 $digest --seed $seed -o harmonogram.csv
python field_pilot.py prepare $plan --sha256 $digest --seed $seed -o operator.csv
```

**W terenie.** Osoba przygotowująca ułożenia przechowuje harmonogram, plan i seed. Operator dostaje tylko `operator.csv`. Arkusz operatora ukrywa cel, lecz pokazuje ustawienie. Przy pracy samodzielnej opisz pomiar jako niezaślepiony. Osoba przygotowująca próby używa obu kolejnych wierszy harmonogramu na tym samym ułożeniu. Utrzymaj pozycję celu i geometrię podczas zmiany szybkości, a następnie przygotuj nowe ułożenie dla następnej pary. Zapisuj zakłócenia oraz odstępstwa z identyfikatorem `run`. Powtórzone ruchy nad tym samym ułożeniem wchodzą do jednej odpowiedzi.

Pracuj na kopii `operator.csv` zapisanej jako `operator-wypelniony.csv`. Uzupełniaj wyłącznie `response`: `none` oznacza wykonaną próbę bez kwalifikującego się sygnału, `ferrous` powtarzalną odpowiedź żelazną, `nonferrous` powtarzalną odpowiedź nieżelazną, `mixed` powtarzalną odpowiedź obu rodzajów, a `unclassified` wykrytą odpowiedź bez ustalonej klasy. Pozostaw puste pole przy niewykonanym przejściu i zachowaj jego wiersz. Jeśli używasz arkusza kalkulacyjnego, przy imporcie i eksporcie wybierz UTF‑8 oraz przecinek jako separator.

**Po pomiarze.** Użyj zapisanych wartości `$digest` i `$seed` z pliku zamrożenia. `collect` sprawdza powiązanie arkusza z planem i harmonogramem oraz kolejność i konfiguracje wszystkich przejść. Wygenerowany CSV zawiera tylko wypełnione odpowiedzi. Zachowaj też oryginalny arkusz operatora i dziennik.

```powershell
$plan = 'field_plan_recovery_pilot_v187.json'
$freeze = Get-Content 'zamrozenie.txt' -Raw | ConvertFrom-StringData
$digest = $freeze.plan_sha256
$seed = $freeze.seed
python field_pilot.py collect $plan operator-wypelniony.csv --sha256 $digest --seed $seed -o obserwacje.csv
$observationsDigest = (Get-FileHash -Algorithm SHA256 obserwacje.csv).Hash
python field_validation.py $plan obserwacje.csv --sha256 $digest --observations-sha256 $observationsDigest --descriptive -o wynik.json
```

Po 20 parach na kategorię oceń wykonalność procedury i obejrzyj liczby fałszywych wskazań dla kontroli oraz rozbieżności par dla monety obok żelaza. Sam sygnał w próbie mieszanej może pochodzić od żelaza. Rozpatruj osobno odpowiedzi `nonferrous` i `mixed`, które analizator liczy jako decyzje o kopaniu. `field_preflight.py` potwierdza, że 60 par nie wystarczy do spełnienia wszystkich progów z tego planu nawet przy idealnych wynikach. Wnioski o przewadze wymagają osobnego zamrożonego planu i nowych ułożeń. Nie używaj tych danych jednocześnie do strojenia konfiguracji i potwierdzania wyniku.

## v0.188 — badanie potwierdzające Recovery Speed 2 i 3

Plan, analiza mocy i polecenia (historical reference not included in this edition) określają 1600 nowych par w trzech kategoriach. Po pilotażu można ocenić czas, wykonalność i jakość procedury. Przed pierwszą próbą potwierdzającą zapisz ustawienia, warunki badania, regułę odpowiedzi, plan i harmonogram. Dane z obu etapów mają odrębne identyfikatory i obieg.

## v0.217 — kontrola sesji i eksportu

Przy wznowieniu jawnie wskazane `--plan`, `--sha256` i `--seed` muszą być zgodne z zamrożoną sesją. Bez tych argumentów rejestrator nadal używa zapisanych danych. Weryfikacja otrzymanego katalogu eksportu bez bazy SQLite: `python -B field_recorder.py --verify-export <katalog> --sha256 <niezależnie zapisany skrót planu> --seed <seed>`. PASS oznacza spójność danych i odtworzenie raportu, nie potwierdzenie pomiaru fizycznego. Zob. `XTERRA_FIELD_SESSION_INTEGRITY_v217.md`.

## v0.219 — raport pilotażu i potwierdzenie

Dla dokładnych, opublikowanych planów v113, v120 (domyślny), v187 i v205 rejestrator i samodzielny analizator automatycznie tworzą `DESCRIPTIVE_PARTIAL` lub `DESCRIPTIVE_COMPLETE`, również bez przełącznika `--descriptive`. W raporcie znajdziesz liczbę ukończonych par, liczby wskazań A/B oraz różnice par; brak odpowiedzi i nieukończona para nie są liczone jako brak sygnału. Żaden wynik pilotażu nie jest werdyktem kwalifikacji. Plan potwierdzający v188 zachowuje dotychczasowe progi i analizę. Dla własnego planu eksploracyjnego użyj samodzielnego analizatora z `--descriptive`. Starsze eksporty są weryfikowane historycznie, a `--export-only` pozwala uzyskać nowy raport z tej samej sesji. [Szczegóły](XTERRA_PILOT_REPORTING_v219.md).


## v0.220 — oddzielna próba zasięg/separacja

Opcjonalny pilot 20 par (40 obserwacji), 5 warunków po 4 pary. USB odłączone; osobny launcher `START_XTERRA_RANGE_SEPARATION_PILOT.cmd`. Przed pomiarami zapisz wymiary, ustawienia i geometrię. Nie łącz wyników separacji z utratą sygnału monety izolowanej. Raport wyłącznie opisowy. [Procedura](XTERRA_RANGE_SEPARATION_PILOT_v220.md).
