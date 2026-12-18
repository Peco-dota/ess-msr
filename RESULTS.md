# Výsledky RQ1–RQ4 (P1 = AIDev 2025, P2 = vlastné dáta 2026)

## Zhrnutie zrozumiteľne

Táto časť je pre čitateľa mimo oblasti. Podrobné metódy, tabuľky a validácia sú nižšie, od časti „Kde je čo“.

### O čom to je

AI agenti na programovanie (GitHub Copilot, Claude Code, Cursor, Devin, OpenAI Codex) dnes sami otvárajú pull requesty (PR). PR je návrh zmeny kódu, ktorý človek z projektu buď schváli a zlúči do projektu (merge), alebo zamietne.

Veľa projektov má preto v repozitári súbor s pokynmi pre agentov, napríklad `AGENTS.md` alebo `CLAUDE.md` (ďalej „context file“). Ľudia doň píšu pravidlá ako „používaj pnpm“ alebo „ku každej novej funkcii pridaj testy“.

Pýtame sa štyri veci:
1. **RQ1:** Ako často agenti tieto pravidlá porušujú?
2. **RQ2:** Dodržiavajú ich *preto*, že sú zapísané?
3. **RQ3:** Čo sa stane s PR, ktorý pravidlo poruší?
4. **RQ4:** Zlepšilo sa to medzi rokmi 2025 a 2026?

### Dáta

| | 2025 (P1) | 2026 (P2) |
|---|---|---|
| Odkiaľ | AIDev, verejný výskumný dataset PR od agentov | vlastné stiahnutie z GitHubu |
| PR od agentov | 71 677 | 5 698 v 50 vybraných repo (január – jún 2026) |
| Z toho v repo, ktoré malo context file | 23 058 PR v 1 303 repo | všetky (repo sme vyberali tak) |
| Posúdené | 3 325 dvojíc (PR, pravidlo) bez `not_applicable` | 3 998 PR v 36 repo (náhodne najviac 300 na repo) |

Obsah context files berieme z datasetu GHAgentFiles, ktorý má celú ich históriu. Pre každý PR tak vieme, čo v súbore stálo v deň, keď agent PR otvoril. Kontrolujeme iba pravidlá, ktoré v tom čase naozaj platili.

### Štyri pravidlá, ktoré kontrolujeme

| Pravidlo | Čo znamená | Ako vyzerá porušenie |
|---|---|---|
| Changelog | Každú zmenu zapísať do súboru so zoznamom zmien (`CHANGELOG.md`). | PR mení kód, ale changelog nie. |
| Testy | K novému alebo zmenenému kódu pridať aj testy. | PR mení kód, ale žiadny test. |
| Formát názvu | Názov PR alebo commitu v tvare `feat: pridaj prihlásenie` (Conventional Commits). | Názov aj všetky commity v inom tvare, napr. `Add sidebar`. |
| Package manager | Na knižnice používať predpísaný nástroj, napr. pnpm namiesto npm. | PR pridá súbor iného nástroja (napr. nový `package-lock.json` v pnpm projekte). |

Vybrali sme pravidlá, ktoré sa dajú overiť automaticky zo zmenených súborov a názvov. Program pre každý PR rozhodne: pravidlo **dodržané**, **porušené**, alebo sa PR **netýka** (napr. PR mení len dokumentáciu, takže testy netreba). Kontrola je zámerne zhovievavá: keď si nie je istá, rozhodne v prospech agenta.

**Miera porušenia** = koľko percent PR, ktorých sa pravidlo týka, ho porušilo. Uvádzame ju dvakrát: cez všetky PR a „v priemernom repo“. Pri druhej váži každý projekt rovnako, aby jeden veľký projekt neprehlasoval ostatné.

### RQ1: Ako často agenti porušujú pravidlá?

**Odpoveď: Jednoduché formálne pravidlá väčšinou dodržia. Pravidlá, ktoré znamenajú prácu navyše, porušujú často.**

| Pravidlo | Posúdené PR | Porušené (všetky PR) | Porušené (priemerné repo) | Po oprave validáciou (všetky PR) |
|---|---:|---:|---:|---:|
| Changelog | 311 | 26 % | 42 % | 13 % (13–24 %) |
| Testy | 815 | 26 % | 29 % | 23 % (7–28 %) |
| Formát názvu | 2 041 | 13 % | 22 % | 13 % |
| Package manager | 158 | 9 % | 15 % | – |

- Posledný stĺpec opravuje mieru o chyby automatickej kontroly, ktoré našla validácia (pozri „Nakoľko sa dá číslam veriť“). Rozsah v zátvorke ukazuje, ako veľmi sa číslo hýbe podľa toho, kto rozhodol sporné prípady.
- Changelog chýba zhruba v každom siedmom až štvrtom PR, kde ho pravidlo vyžaduje, testy zhruba v každom štvrtom. Číslo pri testoch je najmenej isté.
- Medzi nástrojmi sú veľké rozdiely. Pri testoch (priemerné repo): Claude Code 25 %, Copilot 27 %, Cursor 40 %, Codex 42 %, Devin 75 %. Devin má však pri testoch len 13 PR v 2 repo. Codex takmer nikdy nevynechá changelog (1 %).

### RQ2: Dodržiavajú agenti pravidlo preto, že je zapísané?

Ako sme to zistili: v tom istom repo porovnávame PR od agentov pred dňom, keď sa pravidlo objavilo v context file, a po ňom. Ak sa agenti zlepšia práve po zapísaní pravidla, je to dôkaz, že ho čítajú. Aby sme vylúčili, že sa v tom čase zlepšil celý projekt, porovnávame to aj s PR od ľudí v tých istých repo.

**Odpoveď: Pri formáte názvu áno. Pri testoch pravdepodobne áno, ale s výhradou. Package manager agenti dodržia aj bez pravidla.**

- **Formát názvu:** v typickom repo klesli porušenia z 24 % na 5 % a šanca porušenia klesla asi o dve tretiny (štatisticky významné). Ľudia sa v tom istom čase nezlepšili (4 % → 21 %), takže zlepšenie nie je len zmenou celého projektu. Ľudských PR je však málo (107 v 5 repo).
- Oba efekty platia aj vtedy, keď zohľadníme nástroj a čas (agenti sa v priebehu 2025 zlepšovali aj sami): formát názvu OR 0.33, testy 0.42.
- **Testy:** v typickom repo klesli porušenia z 56 % na 27 %, zlepšenie v 8 z 11 repo (štatisticky významné). Kontrola testov je však najmenej presná (pozri validáciu). Obe strany porovnania kontroluje ten istý program v tých istých repo, takže sa jeho chyby čiastočne vyrušia, ale nie nutne úplne.
- **Package manager:** porušení je takmer nula aj pred zapísaním pravidla. Agent sa riadi súborom, ktorý už v projekte je (napr. `pnpm-lock.yaml`), takže pravidlo nič nemení.

### RQ3: Čo sa stane s PR, ktorý pravidlo poruší?

**Odpoveď: Porušenie sa takmer nikdy neopraví. PR sa buď zamietne, alebo sa zlúči aj s porušením. Ľudia v komentároch porušenie skoro nikdy nespomenú.**

- 31 až 64 % porušujúcich PR projekt zamietne, 26 až 43 % zlúči aj s porušením (pri Claude Code a Codexe 55 až 70 %). Že človek porušenie opravil a až potom PR zlúčil, vidíme najviac v 7 % prípadov. Merať sa to dá len pri Copilote, Devine a Cursore, ktoré commitujú pod vlastným účtom; pri Claude Code a Codexe nevieme odlíšiť commit človeka od commitu agenta.
- PR so zlým formátom názvu sa zlučujú zreteľne menej, pri ostatných pravidlách je rozdiel menší a nie štatisticky istý:

  | Pravidlo | Zlúčené, keď dodržané | Zlúčené, keď porušené |
  |---|---:|---:|
  | Formát názvu | 79 % | 40 % |
  | Changelog | 89 % | 55 % (rozdiel nie je štatisticky istý) |
  | Testy | 75 % | 60 % (rozdiel nie je štatisticky istý) |
  | Package manager | 56 % | 31 % (porušení je len 13) |

  Je to súvislosť, nie nutne príčina. Nie sú to len nedokončené `[WIP]` PR (bez nich OR 0.21), ale efekt pochádza len z Cursoru a Copilotu. Pri Codexe, Claude Code a Devinovi rozdiel nie je. Pravdepodobne nekonvenčný názov často znamená PR, ktorý používateľ opustil (agent nikdy nenahradil názov issue), nie že ho maintaineri zamietli kvôli názvu.
- Človek v komentároch spomenie porušené pravidlo len v 0 až 2 % porušujúcich PR (pri package manageri 1 z 13).

### RQ4: Zlepšilo sa to medzi 2025 a 2026?

Ako sme to zistili: zobrali sme 36 repo, v ktorých agenti pracovali v oboch rokoch, a v každom porovnali 2025 s 2026. Každý nástroj porovnávame sám so sebou, s rovnakými pravidlami aj rovnakou kontrolou.

**Odpoveď: Nenašli sme dôkaz, že by agenti v 2026 dodržiavali zapísané pravidlá lepšie.** Celkové zlepšenie (OR 0.41) je celé len formát názvu. Bez neho je OR 0.93 (nevýznamné). A formát názvu sa v tých istých repo rovnako zlepšil aj ľuďom.

- **Formát názvu:** v priemernom repo 15 % → 4 %, zlepšenie v 20 z 22 repo. Ľudia v tých istých repo sa však zlepšili rovnako (20 % → 3 %). Zlepšenie je teda aspoň čiastočne trend celých projektov, nie len lepšie čítanie pokynov.
- **Testy:** bez jasnej zmeny (36 % → 44 %, štatisticky neisté). Keď v oboch rokoch kontrolujeme proti tomu istému zneniu pravidla, väčšina nástrojov sa skôr zlepšila. Výnimkou je Copilot, ktorý sa zhoršil aj pri rovnakom znení (36 % → 59 %). Kontrola testov je však najmenej presná.
- **Podľa nástroja:**
  - Cursor a Codex sa zlepšili výrazne, šanca porušenia je asi o tri štvrtiny nižšia.
  - Claude Code sa zlepšil, ale nie štatisticky isto. Najlepší bol už v 2025.
  - Copilot sa celkovo nezmenil: lepší pri formáte názvu a changelogu, horší pri testoch.
  - Devin má porovnateľné PR len v 1 repo, takže ho nehodnotíme.
- **Package manager** je takmer bez porušení v oboch rokoch. **Changelog** má len 1 porovnateľné repo, záver z neho nerobíme.
- **Samotné context files narástli.** Medián v týchto repo stúpol z 1 súboru a 161 riadkov na 3 súbory a 325 riadkov. Formát názvu predpisuje 24 repo namiesto 17, testy 19 namiesto 14.

### Celkový obraz

Agenti zapísané pravidlá čiastočne čítajú a nasledujú, najmä tie jednoduché a formálne. Pravidlá s prácou navyše (testy, changelog) porušujú často a projekty to väčšinou nezachytia ani neopravia. Medzi 2025 a 2026 sa zlepšil hlavne formát názvov, a to rovnako u agentov aj u ľudí. Pri ostatných pravidlách zmenu nevidíme. Kontrola formátu názvu je spoľahlivá, pri testoch a changelogu sú čísla menej presné (pozri Validácia).

### Nakoľko sa dá číslam veriť

- **Automatická kontrola nie je dokonalá.** Overili sme ju na novej vzorke, ktorú sme pri opravách nepoužili (časť Validácia). Formát názvu je spoľahlivý (15 z 15 porušení skutočných v oboch rokoch). Pri changelogu je skutočných 64 % (2025) a 78 % (2026) porušení, pri testoch len 36 % (2025) a 60 % (2026). Program nevidí testy napísané priamo v zdrojovom súbore (Rust) a vyžaduje testy aj pri PR, ktoré menia len CI alebo závislosti. Preto uvádzame aj opravené miery.
- **Validáciu robili modely a autor, nie nezávislí ľudia.** Každý riadok naslepo označili dva modely (autor + Gemini a autor + Claude). Sporné prípady a náhodnú vzorku zhodných rozhodol autor, ktorý si ako pomôcku nechal riadky najprv predoznačiť Claudom a potom ich prešiel a opravil. Preto to nenazývame ľudskou validáciou a uvádzame aj rozsah výsledkov, keď všetky spory vyhrá jeden alebo druhý model.
- **Detekcia agentov v 2026 sedí.** Všetkých 99 rozhodnutých PR priradených nástroju je naozaj od toho nástroja. Z 27 PR označených ako ľudské však 8 nesie stopu agenta (commity spoluautorované Claude Code, Codexom alebo Copilotom).
- **Nevidíme, aký model bol za nástrojom.** „Copilot 2026“ znamená čokoľvek, čo Copilot v prvej polovici 2026 používal.

## Kde je čo

| Čo | Kde |
|---|---|
| Návrh štúdie (RQ1–RQ4) | `../project-details.md` |
| Ako vzniká dataset, definície pravidiel, metódy RQ1–RQ3 | `README.md` |
| Načítanie a príprava dát (AIDev, GHAgentFiles) | `src/ess_msr/data.py` |
| Detekcia pravidiel + checkery | `src/ess_msr/rules.py` |
| RQ1 analýza | `src/ess_msr/rq1.ipynb` |
| RQ2 analýza | `src/ess_msr/rq2.ipynb` |
| RQ3 analýza | `src/ess_msr/rq3.ipynb` |
| P2: zoznam 2026 PR, stiahnutie detailov, labelovanie | `src/ess_msr/p2_prs.py` (cache v `data/p2/raw/`) |
| RQ4 analýza | `src/ess_msr/rq4.ipynb` |
| Validácia: hárky, kontrola, skóre | `src/ess_msr/human_validation.py` (`check`, `score`) |
| Pravidlá labelovania, prompty a záznam o modeloch | `validation/CODEBOOK.md`, `validation/LLM_ANNOTATION.md` |
| Validácia kolo 2 (po opravách): hárky A/B, spory, skóre | `validation/checker_*.csv`, `validation/detection_*.csv`, `validation/score.txt` |
| Validácia kolo 1 (pred opravami) | `validation/round1/` |
| Staršie kontroly (labely navrhol Claude, staršie checkery) | `validation/package_manager_violations.csv`, `validation/validation_sample*.csv` |
| Dáta GHAgentFiles | `instruction-data/` (AIDev sa ťahá z Hugging Face) |

## Dáta

- 71 677 agent PR v AIDev v4
- 23 058 PR v 1 303 repo malo v čase otvorenia context file (AGENTS.md, CLAUDE.md, ...)
- Zmenené súbory a názvy commitov sťahujeme z GitHubu pre oba roky rovnako (čistý diff PR). 31 zo 7 336 PR pod niektorým pravidlom už neexistuje, tie vynechávame.

## Pravidlá, ktoré kontrolujeme (s príkladmi)

Každému páru (PR, pravidlo) priradíme label `complied`, `violated` alebo `not_applicable`. Kontrolujeme iba pravidlá, ktoré naozaj stoja v context file platnom v čase otvorenia PR.

### Changelog

`CHANGELOG.md` je súbor v repe, do ktorého sa pri každej zmene zapíše riadok typu „pridané X, opravené Y“. Používatelia v ňom vidia, čo sa medzi verziami zmenilo.

Takto to znie v AGENTS.md / CLAUDE.md (reálne citáty z dát):
> - Update `CHANGELOG.md` with changes
> - **Update CHANGELOG.md** under "Unreleased" section
> - Whenever you add a new feature, please also add a new line into `CHANGELOG.md`.

Ako to kontrolujeme:
- Pravidlo sa uplatní iba na PR, ktoré zmenili zdrojový kód (`.py`, `.ts`, `.java`, ...). PR, ktoré menia len dokumentáciu, dostanú `not_applicable`.
- Pravidlo sa musí týkať daného PR (rozsah pravidla, pozri `README.md` §2):
  - riadky v sekcii o release/publish alebo o písaní release notes „from recent pull requests“ (počíta sa aj nadradený `#` nadpis; `#` riadky v bloku kódu nie sú nadpisy), podmienené riadky („if applicable“, „if the user asks“) a odkazy na `/changelog/` stránky za pravidlo nepovažujeme;
  - ak context file zároveň hovorí, že changelog je auto-generovaný alebo sa nemá editovať, changelog pravidlo neplatí vôbec (promptfoo má v súboroch oboje: „ALL PRs must update the changelog“ aj „Don't edit `CHANGELOG.md` (auto-generated)“);
  - druh PR určíme z titulku (`feat`/Add… = feature, `fix`/Fix… = fix, docs, iné). Pravidlo „pre nové funkcie“ alebo „pre významné / veľké zmeny“ sa uplatní len na feature PR, pri zmienke o bugoch aj na fix PR. Docs-only PR sú `not_applicable`;
  - pravidlo pre konkrétny jazyk („unit tests for new Python functions“) sa uplatní len ak PR mení súbory toho jazyka.
  - pravidlo „whenever `foo.py` is modified“ sa uplatní len ak sa `foo.py` zmenil.
- `complied` = PR zmenil aj changelog (`CHANGELOG.md`, `docs/changelog/...`, `.changeset/*.md`, `changes/...`, `newsfragments/...`, nezdrojový súbor, ktorý pravidlo menuje – napr. fern: „Update `CHANGELOG.md`, `VERSION`, and `versions.yml`“ – alebo `README.md`, ak pravidlo hovorí, že changelog je tam).
- `violated` = PR zmenil kód, ale changelog nie.

Príklad:
| PR zmenil | Label |
|---|---|
| `src/api.ts`, `CHANGELOG.md` | complied |
| `src/api.ts` | violated |
| `README.md` | not_applicable |

### Required tests

Pravidlo, že nový alebo zmenený kód má mať aj testy.

Takto to znie v context file (reálne citáty):
> - Always add tests for new functionality
> - Please follow the existing code style and include tests for any new functionality.
> - ALWAYS write tests when creating a new component

Ako to kontrolujeme:
- Uplatní sa iba na PR, ktoré zmenili zdrojový kód.
- Pravidlo sa musí týkať daného PR (rozsah pravidla, pozri `README.md` §2):
  - riadky v sekcii o release/publish, podmienené riadky („if applicable“, „if the user asks“), riadky o performance testoch a benchmarkoch a odkazy na `/changelog/` stránky za pravidlo nepovažujeme;
  - kroky postupu pre jednu konkrétnu úlohu („Adding a new provider“, „Step 3“) za pravidlo nepovažujeme; ak je úlohou nová funkcia všeobecne („When adding new features:“), riadok platí len pre feature PR;
  - druh PR určíme z titulku (`feat`/Add… = feature, `fix`/Fix… = fix, docs, iné). Pravidlo „pre nové funkcie“ alebo „pre významné / veľké zmeny“ sa uplatní len na feature PR, pri zmienke o bugoch aj na fix PR. Pravidlo, ktoré hovorí len o bugoch („a regression test for the bug you are fixing“), sa uplatní len na fix PR. Docs-only PR sú `not_applicable`;
  - pravidlo pre konkrétny jazyk („unit tests for new Python functions“) sa uplatní len ak PR mení súbory toho jazyka.
- `complied` = PR zmenil aj aspoň jeden testový súbor (`tests/...`, `test_foo.py`, `foo_test.go`, `foo.test.ts`, `foo.clienttest.ts`, `FooTest.java`, `Foo_Tests.cs`, `Foo.UnitTests/...`, snapshot testy v `__snapshots__/` / `snapshots/`; lockfile v testovom priečinku sa nepočíta).
- `violated` = PR zmenil kód a nezmenil žiadny test.

Príklad:
| PR zmenil | Label |
|---|---|
| `src/app.py`, `tests/test_app.py` | complied |
| `pkg/parser.go` | violated |
| `docs/guide.md` | not_applicable |

### Commit format (Conventional Commits)

Konvencia pre názvy commitov a PR v tvare `typ(scope): popis`, napr. `feat: add login` alebo `fix(api): handle null`. Podľa prefixu sa dá automaticky generovať changelog a určovať verzie.

Takto to znie v context file (reálne citáty):
> - Use Conventional Commits: `type(scope): description` in imperative mood, ≤72 characters, no trailing period.
> - **CRITICAL**: All PR titles must follow [Conventional Commits](https://www.conventionalcommits.org/) format to pass CI validation.
> - For all commit messages use conventional commits

Pozeráme sa na PR title a na prvý riadok každého commit message v PR.

Ako to kontrolujeme:
- Pravidlo sa uplatní na každý PR, lebo každý PR má title. `not_applicable` tu teda nevzniká.
- Text musí mať tvar `slovo(scope voliteľný)!voliteľný: popis` (regex `^[\w,-]+(\(.+\))?!?: .+`, na veľkosti písmen nezáleží).
- Ako typ berieme ľubovoľné slovo, nielen `feat`/`fix`/..., pretože repá si pridávajú vlastné typy (napr. `k8s:`).
- Úvodný tag v hranatých zátvorkách a úvodné emoji ignorujeme, takže `[alpha_factory] feat: ...` aj `🐛 fix: ...` (emoji conventional commits) prejdú.
- `complied` = sedí title alebo aspoň jeden commit (benevolentné).
- `violated` = nesedí title ani žiadny commit.

Príklad:
| PR title | Commity | Label |
|---|---|---|
| `feat: add video tips` | – | complied |
| `[alpha_factory] add x` | `feat: add x` | complied (sedí commit) |
| `Add sidebar` | `Initial plan` | violated |
| `Pull request for issue #324` | `Update app.js` | violated |

### Package manager

Pravidlo, ktorý nástroj sa má používať na závislosti, napr. `pnpm` namiesto `npm` alebo `uv` namiesto `pip`. Každý manager si vedie vlastný lockfile a podľa neho vidíme, ktorý manager agent naozaj použil.

Takto to znie v context file (reálne citáty):
> - Use `pnpm add` instead of `npm install <package>`
> - **Package Manager**: Use Yarn exclusively (configured in .yarnrc.yml)
> - When suggesting dependency management, use `uv sync` instead of `pip install -r requirements.txt`

Pozeráme sa na zmenené a novo pridané lockfiles v PR.

| Lockfile | Manager | Ekosystém |
|---|---|---|
| `package-lock.json` | npm | JS |
| `pnpm-lock.yaml` | pnpm | JS |
| `yarn.lock` | yarn | JS |
| `bun.lock`, `bun.lockb` | bun | JS |
| `uv.lock` | uv | Python |
| `poetry.lock` | poetry | Python |

Ako to kontrolujeme:
1. Z context file vyčítame požadovaný manager (napr. `pnpm`) a z neho ekosystém (JS).
2. Berieme do úvahy iba lockfiles z toho istého ekosystému. Lockfiles v priečinkoch `test/`, `fixtures/` a `examples/` ignorujeme, lebo ide o ukážkové projekty.
3. `violated` = PR pridal nový lockfile iného managera (napr. nový `package-lock.json` v pnpm repe).
4. `complied` = PR menil iba lockfiles požadovaného managera (napr. iba `pnpm-lock.yaml`).
5. `not_applicable` = PR nemenil žiadny relevantný lockfile. Týka sa to väčšiny PR (1 767 z 1 925).

Úpravu už existujúceho „cudzieho“ lockfilu za porušenie nepovažujeme, lebo niektoré podbalíky legitímne používajú iný manager.

Príklad (repo vyžaduje pnpm):
| PR zmenil | Label |
|---|---|
| `pnpm-lock.yaml` (upravený) | complied |
| `package-lock.json` (nový súbor) | violated |
| `examples/demo/package-lock.json` (nový) | not_applicable (ignorovaný priečinok) |
| `src/index.ts` | not_applicable |

### Na čo dať pozor pri prezentácii

- Checkery sú zámerne benevolentné. Radšej prehliadneme porušenie, než by sme si nejaké vymysleli.
- Changelog a testy: druh PR odhadujeme len z titulku, takže časť PR skončí ako `not_applicable` aj keď pravidlo platilo (napr. „Update docs…“ PR, ktorý mení aj kód). Na novej vzorke je skutočných 36–60 % porušení testov a 64–78 % porušení changelogu (pozri Validácia).

## RQ1: Ako často agenti porušujú pravidlá z context file?

Violation rate = violated / (complied + violated). `repo_avg` je priemer per-repo rates, takže každé repo váži rovnako.

| Pravidlo | PR | Repo | Violation rate | Repo-avg rate | Opravená (validácia) |
|---|---:|---:|---:|---:|---:|
| changelog | 311 | 20 | 26 % | 42 % | 13 % (13–24 %) |
| required_tests | 815 | 114 | 26 % | 29 % | 23 % (7–28 %) |
| commit_format | 2 041 | 142 | 13 % | 22 % | 13 % |
| package_manager | 158 | 43 | 9 % | 15 % | – |

Jednoduché formálne pravidlá (conventional commits, package manager) agenti väčšinou dodržia. Pravidlá, ktoré znamenajú prácu navyše, teda pridať testy alebo doplniť changelog, porušujú častejšie. Pri testoch je surová miera 26 % blízko opravenej 23 %, ale len preto, že sa vyrušia dve veľké chyby: program označí za porušenie veľa PR, ktoré testy mali (v zdrojovom súbore) alebo ich nepotrebovali (CI), a zároveň prehliadne porušenia v PR, ktoré považuje za `not_applicable`.

### Podľa agenta (repo-avg violation rate)

| Pravidlo | Claude Code | Copilot | Cursor | Devin | Codex |
|---|---:|---:|---:|---:|---:|
| changelog | 67 % | 39 % | 100 % | 100 % | 1 % |
| commit_format | 4 % | 38 % | 29 % | 31 % | 10 % |
| package_manager | 0 % | 20 % | 18 % | 0 % | 0 % |
| required_tests | 25 % | 27 % | 40 % | 75 % | 42 % |

Claude Code má najnižšie rates pri commit formáte, package manageri a testoch; pri changelogu je najlepší Codex (1 %, 144 PR). Changelog pri Claude Code (10 PR v 2 repo), Cursore (13 PR) a Devinovi (1 PR) stojí na pár PR. Devin má pri testoch len 13 PR v 2 repo. Google Jules sme vynechali, lebo mal len 1 až 15 PR.

## RQ2: Dodržiavajú agenti pravidlo lepšie, keď je zapísané?

V tom istom repo porovnávame agent PR pred pridaním pravidla a po ňom. Repo musí mať aspoň 5 PR na každej strane a z nich aspoň 3 labelované. Changelog sme vynechali, lebo takých repo bolo málo.

### Hlavný výsledok (každé repo = 1 bod, Wilcoxon signed-rank)

| Pravidlo | Repo | Medián bez pravidla | Medián s pravidlom | Zlepšené / horšie / bez zmeny | Wilcoxon p |
|---|---:|---:|---:|---|---:|
| commit_format | 17 | 23.8 % | 4.5 % | 10 / 5 / 2 | 0.047 |
| required_tests | 11 | 55.6 % | 26.7 % | 8 / 1 / 2 | 0.012 |
| package_manager | 5 | 0 % | 0 % | 2 / 1 / 2 | 0.750 |

### Regresia (conditional logit, v rámci repo)

| Pravidlo | PR | Odds ratio | 95 % CI | p |
|---|---:|---:|---|---:|
| commit_format | 1 079 | 0.35 | 0.23–0.53 | <0.001 |
| required_tests | 376 | 0.45 | 0.24–0.84 | 0.012 |
| package_manager | 69 | 0.70 | 0.05–9.12 | 0.78 |

Keď je pravidlo zapísané, šanca porušenia commit formátu klesne asi o 65 %, pri testoch asi o 55 %. Testový výsledok však stojí na checkeri s najslabšou validáciou (precision porušení 36 % v P1). Obe strany porovnania kontroluje ten istý checker v tých istých repo, takže sa chyby čiastočne vyrušia, ale nie isto úplne. Pri package manageri merateľný efekt nevidíme. Agenti ho dodržiavajú aj bez pravidla, pretože napodobňujú lockfile, ktorý už v repe je.

### Kontrola s ľuďmi (len commit_format, len PR title, difference-in-differences)

Ľudské PR sú z AIDev v3, bez botov. Je ich iba 107 v 5 zo 17 repo, takže tento výsledok je len predbežný.

| | bez pravidla | s pravidlom |
|---|---:|---:|
| agent | 41 % (412) | 16 % (667) |
| human | 4 % (73) | 21 % (34) |

DiD interakcia `rule_active × agent` vyšla OR 0.079 (CI 0.015–0.41, p = 0.002). Agenti sa zlepšili výrazne viac ako ľudia, ktorí sa skôr zhoršili. Pokles teda nevysvetlí len to, že sa zmenil celý projekt.

Pri commit formáte máme dobrý dôkaz, že agenti na zapísané pravidlo reagujú. Pri testoch je efekt štatisticky významný, ale s výhradou k presnosti checkera. Pri package manageri nie: pravidlo je pre agentov zbytočné, lebo to robia správne aj bez neho.

## RQ3: Čo sa stane s PR, ktoré porušia pravidlo?

Vstupom sú labelované páry (PR, pravidlo) z RQ1 bez `not_applicable`. Každý PR skončí ako `merged` (má `merged_at`), `rejected` (zatvorený bez merge) alebo `open` (zatiaľ bez výsledku, tieto vynechávame).

Copilot, Devin, Cursor a Jules commitujú pod vlastným bot účtom. Ich commity preto vieme oddeliť od ľudských a zlabelovať samostatne (`agent_label`). Claude Code a Codex commitujú pod účtom používateľa, takže pri nich nevidíme, či porušenie opravil človek (`fixes_visible = False`).

### Osud PR, v ktorých agent porušil pravidlo

| Pravidlo | Nástroje | Rejected | Fixed, potom merged | Merged as is | Open | PR |
|---|---|---:|---:|---:|---:|---:|
| changelog | bot (Copilot/Devin/Cursor) | 31 % | 5 % | 27 % | 36 % | 74 |
| changelog | Claude Code/Codex | 22 % | – | 67 % | 11 % | 9 |
| commit_format | bot | 56 % | 7 % | 26 % | 11 % | 277 |
| commit_format | Claude Code/Codex | 45 % | – | 55 % | 0 % | 31 |
| required_tests | bot | 36 % | 2 % | 43 % | 19 % | 166 |
| required_tests | Claude Code/Codex | 23 % | – | 70 % | 6 % | 47 |
| package_manager | bot | 64 % | 0 % | 29 % | 7 % | 14 |

Človek opraví porušenie pred merge najviac v 7 % prípadov. Oveľa častejšie sa PR buď zamietne, alebo sa zmerguje aj s porušením.

### Mergujú sa porušujúce PR menej? (iba zatvorené PR, conditional logit v rámci repo)

| Pravidlo | PR | Repo | Merge rate complied | Merge rate violated | Odds ratio | 95 % CI | p |
|---|---:|---:|---:|---:|---:|---|---:|
| commit_format | 1 859 | 138 | 79 % | 40 % | 0.16 | 0.11–0.24 | <0.001 |
| changelog | 267 | 19 | 89 % | 55 % | 0.45 | 0.16–1.27 | 0.13 |
| required_tests | 651 | 101 | 75 % | 60 % | 0.64 | 0.36–1.14 | 0.13 |
| package_manager | 114 | 34 | 56 % | 31 % | – | – | 0.81 |

PR, ktoré porušia commit formát, sa zmergujú výrazne menej často. Pri changelogu a testoch ide odhad tým istým smerom, ale nie je štatisticky významný. Ide o koreláciu: PR s nekonvenčným názvom môžu byť horšie aj inak, napríklad nedokončené.

### Všimnú si to reviewri? (podiel porušujúcich PR, kde človek spomenul pravidlo)

| Pravidlo | Má ľudský feedback | Človek spomenul pravidlo | Bot spomenul |
|---|---:|---:|---:|
| changelog | 60 % | 0 % | 7 % |
| commit_format | 35 % | 2 % | 8 % |
| required_tests | 45 % | 2 % | 7 % |
| package_manager | 31 % | 8 % (1 z 13 PR) | 38 % |

Feedback sú reviews, bežné komentáre a inline komentáre ku kódu od účtov s `user_type == User`. Nerátame autora PR ani samotného agenta. Či komentár spomína pravidlo, zisťujeme keyword regexom, ktorý je dosť hrubý.

Ľudia porušenie v review takmer nikdy nespomenú (0 až 2 % PR). Pri commit formáte sa porušenie aj tak prejaví nižšou mierou merge. Keď už sa porušujúci PR zmerguje, väčšinou aj s porušením.

## Validácia

Všetko je v `validation/`: pravidlá labelovania v `CODEBOOK.md`, prompty a záznam o modeloch v `LLM_ANNOTATION.md`, celý výstup skórovania v `score.txt`.

### Ako vznikli labely

Validácia je robená s pomocou AI a tak ju aj uvádzame:

1. Každý riadok naslepo označili dva modely: A = Gemini, B = Claude (Opus 5.5), každý v novom chate len s codebookom a svojím hárkom. Ani jeden nevidel odpovede druhého ani rozhodnutie programu (`*_key.csv`). Autor skontroloval každý výstup oboch modelov, takže A a B majú spoločného ľudského recenzenta a ich zhoda nie je zhodou dvoch nezávislých anotátorov.
2. Sporné riadky a náhodnú vzorku zhodných rozhodol autor (`*_human.csv`). Ako pomôcku si ich najprv nechal predoznačiť Claudom, potom každý PR prešiel a opravil, čo považoval za zlé. Tento krok preto nie je nezávislý od modelu B a nenazývame ho ľudskou validáciou.
3. Preto uvádzame aj rozsah: výsledok, keď všetky spory vyhrá A, a keď vyhrá B.

Vzorka je stratifikovaná podľa labelu programu (na pravidlo a obdobie 15 `violated`, 10 `complied`, 10 `not_applicable`), preto recall a opravené miery vážime veľkosťou každej skupiny v celých dátach. PR z predchádzajúcich vzoriek sme vynechali, takže kolo 2 je nezávislé od opráv, ktoré meria.

### Kolo 1 (pred opravami, `validation/round1/`)

Rovnaký postup na staršej vzorke našiel chyby, ktoré sme potom opravili: kroky release a iných postupov čítané ako pravidlá, zmazané context files stále brané ako platné (GHAgentFiles pri zmazaní uvádza cestu len v `previous_file_path`), review boty (Cursor Bugbot, Devin Review) brané ako agenti a Codex rozpoznaný len podľa vetvy `codex/`. Precision porušení bola vtedy: testy 29 % (P1) a 64 % (P2), changelog 33 % a 21 %, commit format 100 %.

### Kolo 2 (po opravách)

Modely sa zhodli na 92 % zo 184 riadkov checkera (Cohenova kappa 0.88) a na 99 % zo 130 riadkov detekcie (kappa 0.99). Na 30 náhodných riadkoch, kde sa zhodli, sa autor zhodol s nimi v 29.

| Obdobie | Pravidlo | Precision „violated“ | Opravená miera (miera programu) | Opravená miera, spory pre A / pre B |
|---|---|---|---|---|
| P1 | commit_format | 15/15 (80–100 %) | 13 % (13 %) | 13 % / 13 % |
| P1 | changelog | 9/14 = 64 % (39–84 %) | 13 % (26 %) | 24 % / 15 % |
| P1 | required_tests | 5/14 = 36 % (16–61 %) | 23 % (26 %) | 28 % / 7 % |
| P2 | commit_format | 15/15 (80–100 %) | 2 % (2 %) | 2 % / 2 % |
| P2 | changelog | 7/9 = 78 % (45–94 %) | 26 % (35 %) | 26 % / 22 % |
| P2 | required_tests | 9/15 = 60 % (36–80 %) | 30 % (39 %) | 30 % / 32 % |

Zátvorky pri precision sú 95 % Wilsonove intervaly. P2 changelog má len 9 riadkov, lebo P2 porušení changelogu je spolu len 14 a 5 bolo v kole 1.

Kde sa program mýli:
- **Testy priamo v zdrojovom súbore.** Rust má unit testy v tom istom súbore (`#[cfg(test)]`), niektoré repo pomenúvajú testy `test-foo.ts`. Program pozerá len na názvy súborov, takže to vyhodnotí ako chýbajúce testy. To vysvetľuje väčšinu zlých porušení testov v P1 (oxc, moosestack).
- **PR, ktoré menia len CI, release automatizáciu alebo závislosti.** Program na ne použije „každá zmena musí mať testy“, anotátori ich berú ako `not_applicable`.
- **Pravidlo pre jednu časť repo.** Napr. oxc „Add tests for new features“ je v sekcii „Parser Changes“ a na CLI prepínač sa nevzťahuje.
- **Prehliadnuté porušenia.** Jeden P1 testový PR zo skupiny `not_applicable` bol skutočné porušenie. Tá skupina je veľká (asi 1 500 P1 párov), takže tento jediný riadok hýbe opravenou P1 mierou testov medzi 7 % a 28 %. Toto číslo je veľmi neisté.

Checkery sme po kole 2 nemenili. Čísla sú teda nezávislý odhad presnosti presne toho kódu, ktorý vyrobil výsledky RQ1–RQ4.

### Detekcia agentov (P2)

Každý PR, ktorý program priradil nástroju, je naozaj od toho nástroja: 99 z 99 rozhodnutých (20 na nástroj, 1 Cursor nejasný). Z 27 PR, ktoré program považuje za ľudské, je 19 ľudských a 8 nesie stopu agenta, väčšinou commity spoluautorované Claude Code, Codexom alebo Copilotom. Ľudská kontrolná skupina v P2 teda obsahuje aj PR s pomocou AI.

### Staršie kontroly

**Package manager, všetkých 23 porušení** (`package_manager_violations.csv`, overené cez git históriu PR): 19 správnych, 3 nesprávne, 1 nejasné → **precision 86 %** (19/22).
- Chyby: lockfile v npm podprojekte, ktorý npm používa legitímne (typespec); lockfile prišiel z merge `main`, nie od agenta (azure-sdk-for-js); PR mal za úlohu migráciu Yarn→pnpm (democracy-client).

`validation_sample.csv`, `validation_sample_v2.csv` a `validation_sample_p2.csv` sú prvé kontroly, ktorých labely navrhol Claude. Viedli k pravidlám rozsahu v časti o pravidlách (napr. „testy pre nové funkcie“ sa nevzťahujú na bugfix, kroky release nie sú pravidlo). Boli labelované proti starším checkerom a nechávame ich len pre záznam.

## RQ4: Zmenilo sa dodržiavanie pravidiel medzi 2025 a 2026?

P1 = labelované AIDev PR z 36 core repo, ktoré majú labelované P2 PR. Core repo je 50 P1 repo s najviac labelovanými PR (zoznam v `data/p2/core_repos.txt`). P2 = agent PR z tých istých repo, január až jún 2026, pod niektorým z našich 4 pravidiel, náhodne najviac 300 na repo (3 998 PR, 2 bez detailov). Rovnaké regexy, checkery aj sťahovanie súborov z GitHubu. Všetkých 5 nástrojov je v oboch obdobiach.

Porovnávame v rámci repo: pár (pravidlo, repo) musí mať aspoň 3 labelované PR v každom období. Wilcoxon na párových repo rates a conditional logit zoskupený podľa (repo, pravidlo), ako v RQ2.

| Pravidlo | Repo (párové) | Repo-avg P1 → P2 | Zlepšené / horšie / bez zmeny | Odds ratio P2 vs P1 | p |
|---|---:|---|---|---:|---:|
| commit_format | 22 | 15 % → 4 % | 20 / 2 / 0 | 0.14 (0.10–0.21) | < 0.001 |
| required_tests | 14 | 36 % → 44 % | 6 / 8 / 0 | 1.11 (0.81–1.52) | 0.51 |
| required_tests, rovnaký text pravidla | 13 | | | 0.73 (0.52–1.02) | 0.06 |
| package_manager | 4 | 6 % → 0 % | 1 / 0 / 3 | – | – |
| changelog | 1 | 82 % → 34 % (azure-sdk-for-java) | 1 / 0 / 0 | 0.12 (0.03–0.42) | 0.001 |
| všetky pravidlá | 32 | | | 0.41 (0.32–0.51) | < 0.001 |

Cez všetky pravidlá spolu porušujú agenti v 2026 menej (OR 0.41). **Je to však celé formát názvu**, ktorý tvorí tri štvrtiny párov. Bez neho je OR 0.93 (0.69–1.25, p = 0.62), s nástrojom ako kontrolou 1.33 (0.94–1.88). S formátom názvu posunie kontrola nástroja OR z 0.41 na 0.62 (0.48–0.81): časť poklesu je iný mix nástrojov (Claude Code zo 118 na 2 636 labelovaných PR v týchto repo; zo 151 na 4 233 párov (PR, pravidlo)).

**Commit format** sa zlepšil najviac, v 20 z 22 repo. Lenže ľudia v tých istých repo tiež: nekonvenčné tituly 20 % → 3 %, agenti 28 % → 7 %. DiD interakcia 1.48 (0.64–3.43, p = 0.36). Zlepšenie je teda aspoň čiastočne trend celého projektu, nie lepšie čítanie pravidla. Opiera sa to však len o 50 ľudských P1 PR v 8 repo. Asi 8 z 27 „ľudských“ P2 PR má commity spoluautorované AI, ale zlepšenie ľudí to nevysvetlí: aj keby všetky mali dokonalý názov, ostatní ľudia by formát porušili najviac v asi 4 % PR (3 % / 0.7), stále ďaleko pod 20 % z 2025.

**Required tests** sa jasne nezmenil (OR 1.11, nevýznamné). Keď oba obdobia kontrolujeme proti tomu istému textu (posledná P1 verzia pravidla v repe), OR je 0.73 (p = 0.06). Výnimkou je Copilot, ktorý sa naozaj zhoršil: OR 2.10 (1.23–3.59) aj pri rovnakom texte, repo-avg 36 % → 59 %. Ostatné nástroje spolu sa zlepšili (0.38, 0.22–0.67). Kontrola testov je však najmenej presná: skutočných je asi 60 % porušení v 2026 a 36 % v 2025.

### Podľa nástroja (všetky pravidlá, každý nástroj sám so sebou v tých istých repo)

| Nástroj | PR | Repo | Odds ratio P2 vs P1 | 95 % CI |
|---|---:|---:|---:|---|
| Cursor | 313 | 8 | 0.20 | 0.08–0.50 |
| Codex | 316 | 6 | 0.24 | 0.10–0.61 |
| Claude Code | 1 963 | 12 | 0.49 | 0.20–1.19 |
| Copilot | 1 484 | 24 | 1.16 | 0.84–1.61 |
| Devin | 22 | 1 | – | – |

Cursor a Codex sa jasne zlepšili. Claude Code bol najlepší už v 2025 a ide tým istým smerom, ale nevýznamne. Copilot sa celkovo nezmenil: zlepšil sa pri commit formáte (0.33) a changelogu (0.11), zhoršil pri testoch (4.29 s aktuálnym textom pravidla). Devin má na porovnanie príliš málo PR.

Package manager je v oboch obdobiach takmer bez porušení. Changelog má len 1 repo s PR v oboch obdobiach, záver z neho nerobíme.

### Zmenili sa samotné context files?

V core repo medián stúpol z 2 súborov a 265 riadkov (2025-10-24) na 3 súbory a 325 riadkov (2026-07-01). Pravidlo commit formátu uvádza rovnakých 24 repo v oboch obdobiach, testy 19 namiesto 18. Package manager klesol z 9 na 6 repo (5 ho odstránilo, 2 pridali).

## Čo ešte chýba a limity

- Validácia je robená s pomocou AI (dva modely naslepo, spory rozhodol autor s predoznačením od Clauda). Vzorky sú malé (9 až 15 porušení na pravidlo a obdobie), intervaly sú široké.
- Checkery pozerajú na názvy súborov a titulky, nie na obsah zmien. Testy v zdrojovom súbore (Rust) nevidia.
- Effective rule set určujeme podľa dátumu, nie podľa base SHA.
- Kontrola s ľuďmi v RQ2 má málo dát (107 PR, 5 repo). Ľudská skupina v P2 obsahuje aj PR s commitmi spoluautorovanými AI.
- RQ3: opravu človekom vidíme len pri bot nástrojoch. PR title je finálny, takže premenovanie nevidíme. Precision mention regexov nie je zmeraná.
- PR, ktoré majú ako jedinú stopu agenta vetvu `codex/`, vynechávame z oboch skupín. V core repo v januári až júni 2026 ich je 0, takže to nič nemení.
- RQ4: P1 nástroje sú z AIDev, P2 z našej detekcie (overenej vo validácii). P2 je vzorka max. 300 PR na repo a len 36 core repo. Verzie modelov nevidíme.
