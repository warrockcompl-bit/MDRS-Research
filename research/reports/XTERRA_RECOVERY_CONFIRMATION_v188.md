> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# X-Terra Pro — plan potwierdzający Recovery Speed v0.188

**Stan 4 grudnia 2026: plan i analiza offline. Próby fizyczne: NOT_RUN.**

## Pilotaż i badanie potwierdzające

Pilotaż v0.187 ma 60 par, po 20 w każdej kategorii. Służy do sprawdzenia zaślepienia celu, czasu zmiany ustawienia, powtarzalności ruchu cewki, rozpoznawania klas i jakości zapisu. Raport `--descriptive` podaje liczby kompletnych par, wskazania obu konfiguracji i rozbieżności. Niekompletna para nie wchodzi do mianownika. Nawet przy idealnych wynikach potrzeba co najmniej 291 par łącznie, aby wszystkie progi były osiągalne dla tych reguł analizy. Ta liczba wynika z testu wykonalności.

Plan `field_plan_recovery_confirmation_v188.json` obejmuje **1600 nowych, niezależnych ułożeń** i **3200 wpisów odpowiedzi**. Identyfikatory `C188-…` są odrębne od pilotażowych. Wstępny cel projektowy to dolna granica mocy co najmniej 90% w scenariuszu projektowym. Liczebność zaokrąglono do pełnych bloków 50 par i dodano zapas względem kandydatów osiągających około 90% w sprawdzanej siatce. Progi i klasy są zgodne z planem v0.187.

| Kategoria | Pary | Reguła PASS |
|---|---:|---|
| Puste miejsce | 400 | Górna granica częstości jakiegokolwiek sygnału przy RS3 ≤ 5% |
| Samo żelazo | 550 | Górna granica częstości odpowiedzi `nonferrous` lub `mixed` przy RS3 ≤ 5% |
| Moneta obok żelaza | 650 | Dolna granica dla jakiegokolwiek sygnału przy RS3 ≥ 90%, a dla decyzji o kopaniu przy RS3 ≥ 80%. Dolna granica różnicy RS3–RS2 dla sygnału ≥ −5 p.p., a dla decyzji o kopaniu ≥ +5 p.p. |

Walidator dodatkowo raportuje dla decyzji o kopaniu próg niepogorszenia −5 p.p. Przejście progu poprawy +5 p.p. na tym samym przedziale automatycznie spełnia próg niepogorszenia. Odpowiedź `mixed` liczy się do zadeklarowanej decyzji o kopaniu. Wskaźnik dowolnego sygnału może zawierać odpowiedź samego żelaza.

## Obliczenia mocy

Utrzymano 20 jednostronnych granic i korektę Bonferroniego, czyli α = 0,0025 na granicę. Dla kontroli i minimów bezwzględnych sumujemy prawdopodobieństwo liczebności spełniających dany próg z rozkładu dwumianowego. Dla różnicy w parach liczymy dolną granicę częstości korzyści minus górną granicę częstości strat. Prawdopodobieństwo przejścia tego warunku dostajemy, sumując po możliwej liczbie strat i używając warunkowego rozkładu dwumianowego liczby korzyści w pozostałych parach. Narzędzie wyznacza granice metodą Cloppera–Pearsona, używaną też w walidatorze.

Zakres mocy wspólnej ograniczono od dołu przez 1 minus sumę prawdopodobieństw nieprzejścia odrębnych kryteriów, a od góry przez najmniejszą moc pojedynczego kryterium. To uwzględnia, że sygnał i decyzja o kopaniu pochodzą z tych samych par. Dolna granica równa zero oznacza, że ta metoda nie daje dodatniej gwarancji. Model zakłada niezależne ułożenia i stały rozkład odpowiedzi wewnątrz kategorii. Zależność obu przejść na tym samym ułożeniu uwzględnia macierz 3 × 3. Jej wiersze odpowiadają RS2, kolumny RS3, a klasy w kolejności to brak sygnału, sygnał bez decyzji o kopaniu, decyzja o kopaniu. Parametry są przyjętymi scenariuszami.

| Scenariusz | Fałszywy sygnał puste / żelazo, RS3 | Decyzja o kopaniu RS2 → RS3 | Zakres mocy łącznej |
|---|---:|---:|---:|
| Sprzyjający | 0,5% / 1% | 75% → 92% | 99,81–99,84% |
| Projektowy | 1% / 1,5% | 75% → 90% | **92,37–95,91%** |
| Mniejszy zysk | 1% / 1,5% | 80% → 90% | 22,36–28,53% |
| Więcej fałszywych wskazań | 2,5% / 3% | 75% → 90% | 0–23,18% |
| Zysk na granicy progu | 1% / 1,5% | 85% → 90% | 0–0,00365% |

W scenariuszu projektowym RS3 daje sygnał w 98% ułożeń mieszanych. Szanse przejścia osobno to 97,92% dla pustej kontroli, 95,91% dla żelaza, 98,54% dla poprawy decyzji o kopaniu i ponad 99,99% dla pozostałych trzech odrębnych kryteriów. Jeżeli po pilotażu zakładany efekt +15 p.p. lub niskie fałszywe wskazania są niewiarygodne, przelicz i zamroź nowy plan przed zebraniem danych potwierdzających. Dwadzieścia par na kategorię daje mało informacji o rzadkich fałszywych wskazaniach. W szczególności zero fałszywych wskazań w pilocie słabo uzasadnia założenie o częstości 1%.

## Wykonanie

1. Użyj dwóch osób i kontrolowanego stanowiska w obrębie zdefiniowanego rodzaju gruntu. Przed startem zapisz jeden zakres wnioskowania oraz sposób losowania nowych położeń, orientacji, głębokości i odstępu. Zachowaj porównywalną geometrię żelaza w próbach mieszanych i kontrolnych. Odseparuj pilot, kalibrację, ćwiczenia i ułożenia potwierdzające. Powtórzone przejścia lub ponowne odczytanie tej samej lokalizacji nie tworzą nowych par. Wspólne zakłócenia gruntu, sesji lub stanowiska mogą obniżyć efektywną liczebność.
2. Użyj Park 1, 10 kHz, tej samej cewki i tej samej techniki z [protokołu pilotażowego](BENCH_PROTOCOL.md#v0187--pilotaż-recovery-speed-2-i-3). Zapisz urządzenie, wersję oprogramowania, ustawienia, regułę odpowiedzi, geometrię, sposób kalibracji oraz kryteria przerwania i wznowienia przed pomiarem. Oznacz każdą sesję oraz odstępstwa za pomocą numeru `run` w oddzielnym dzienniku. USB odłączony.
3. Rozłóż kolejny odcinek harmonogramu na **32 bloki po 50 par**, z przerwami wyłącznie między parami. Każdy blok to 100 kolejnych wierszy danych. Można skracać sesje, utrzymując kolejność i tę samą numerację. Przy 1,5–3 minutach na parę daje to 40–80 godzin pracy stanowiska bez kalibracji i przerw. Podmień tę estymację czasem zmierzonym w pilotażu. Jeżeli dostępny czas wyklucza zebranie pełnej próby, wynik pozostaje opisowy lub nierozstrzygający.
4. Koordynator przechowuje harmonogram i seed poza zasięgiem operatora. Operator pracuje na jednej kopii arkusza, uzupełnia tylko kolumnę `response`, a po bloku zachowuje datowaną kopię. Puste pole oznacza nieudokumentowane przejście. `none` oznacza wykonane przejście bez kwalifikującego się sygnału. Analizę potwierdzającą wykonaj raz, po zamknięciu pomiarów. Braki i naruszenia protokołu udokumentuj bez podmieniania prób po obejrzeniu odpowiedzi, zmiany progów lub dobierania dalszych par po analizie.

### Polecenia PowerShell

Uruchom w świeżym katalogu z rozpakowaną paczką. Zweryfikuj paczkę z dostarczonym manifestem. Poniższe sumy pozwalają dodatkowo przypiąć sam plan i scenariusze.

```powershell
$plan = 'field_plan_recovery_confirmation_v188.json'
$digest = '63be78fc9b4f250a24e83346a746d5f19b22d584499464180060c0bbc1573829'
$models = 'field_power_scenarios_v188.json'
if ((Get-FileHash $plan).Hash -ne $digest) { throw 'Błędna suma planu' }
if ((Get-FileHash $models).Hash -ne '71f07c2b18fb6e6f97013fba7beb1206691c11eedbfdea7383b30942f3020558') {
    throw 'Błędna suma scenariuszy'
}
# Opcjonalne przeliczenie mocy wymaga zależności z requirements-audit.txt.
python field_power.py $plan $models --sha256 $digest -o potwierdzenie-moc.json

# Harmonogram i operator działają w standardowej bibliotece Pythona.
$seed = Get-Random -Minimum 1 -Maximum ([long]::MaxValue)
python field_schedule.py $plan --sha256 $digest --seed $seed -o potwierdzenie-master.csv
if ($LASTEXITCODE) { throw 'Błąd harmonogramu' }
python field_pilot.py prepare $plan --sha256 $digest --seed $seed -o potwierdzenie-operator.csv
if ($LASTEXITCODE) { throw 'Błąd arkusza' }
$freeze = @(
    "plan_sha256=$digest"
    "seed=$seed"
    "python_version=$(python --version)"
    "master_sha256=$((Get-FileHash potwierdzenie-master.csv).Hash)"
    "operator_sha256=$((Get-FileHash potwierdzenie-operator.csv).Hash)"
)
New-Item -Path 'potwierdzenie-zamrozenie.txt' -Type File -Value ($freeze -join [Environment]::NewLine) -ErrorAction Stop | Out-Null
Copy-Item potwierdzenie-operator.csv potwierdzenie-wypelnione.csv
```

Po zamknięciu badania użyj tej samej wersji Pythona oraz wartości z zapisu przed badaniem.

```powershell
$plan = 'field_plan_recovery_confirmation_v188.json'
$freeze = Get-Content potwierdzenie-zamrozenie.txt -Raw | ConvertFrom-StringData
if ((python --version) -ne $freeze.python_version) { throw 'Użyj zapisanej wersji Pythona' }
if ((Get-FileHash potwierdzenie-master.csv).Hash -ne $freeze.master_sha256) { throw 'Zmieniony harmonogram' }
if ((Get-FileHash potwierdzenie-operator.csv).Hash -ne $freeze.operator_sha256) { throw 'Zmieniony arkusz źródłowy' }
python field_pilot.py collect $plan potwierdzenie-wypelnione.csv --sha256 $freeze.plan_sha256 --seed $freeze.seed --require-complete -o potwierdzenie-obserwacje.csv
if ($LASTEXITCODE) { throw 'Brak kompletnego, zgodnego arkusza' }
$observationsDigest = (Get-FileHash potwierdzenie-obserwacje.csv).Hash
python field_validation.py $plan potwierdzenie-obserwacje.csv --sha256 $freeze.plan_sha256 --observations-sha256 $observationsDigest -o potwierdzenie-wynik.json
```

Szczegóły metody, progi i prawdopodobieństwa kryteriów są w `field_power_report_v188.json`. Badanie dotyczy ustalonej procedury i rozkładu ułożeń. Pomiary detekcji i operacje Flash pozostają **NOT_RUN**. Mapowanie `USB hardware 3` na zespół Control Pod i format obrazu pozostają **BLOCKED** do uzyskania dowodu zgodnego z rewizją.
