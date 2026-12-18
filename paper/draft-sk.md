# Pracovný návrh článku (SK) – podklad na vlastné prepísanie do angličtiny

Poradie zodpovedá súborom v `sections/`. Tabuľky už sú v `.tex` súboroch, tu je len text okolo nich.
Čísla sú z `README.md`, `RESULTS.md` a `validation/score.txt`; pred odovzdaním ich over voči notebookom.
Hranaté zátvorky `[...]` = niečo doplniť alebo overiť.

---

## Abstrakt

AI agenti na programovanie dnes otvárajú pull requesty (PR) vo veľkom: v septembri 2026 začínalo podľa GitHubu viac ako 40 % PR na GitHube návrhom od agenta, v marci to bolo 17 %.
Maintaineri agentov riadia cez context files, napríklad AGENTS.md alebo CLAUDE.md, v ktorých stoja pravidlá ako „používaj Conventional Commits“ alebo „ku každej novej funkcii pridaj testy“.
Či agenti tieto zapísané pravidlá v skutočných PR dodržiavajú, nevieme. Samotná miera dodržania navyše nerozlíši, či agent pravidlo poslúchol, alebo len napodobnil to, čo v repe už vidí.
Skúmame štyri automaticky overiteľné typy pravidiel: formát názvu (commit format), povinné testy, záznam v changelogu a package manager.
Pre 23 058 agent PR z AIDev (2025) a 3 998 agent PR, ktoré sme sami stiahli z 36 repozitárov (január až jún 2026), zrekonštruujeme z GHAgentFiles context files v podobe, akú mali v deň otvorenia PR, a každý PR skontrolujeme voči pravidlám, ktoré v nich stoja.
V rámci každého repa porovnávame PR pred a po pridaní pravidla a ako kontrolnú skupinu používame PR od ľudí.
Agenti väčšinou dodržia formálne pravidlá (13 % PR porušuje formát názvu), ale pravidlá, ktoré znamenajú prácu navyše, porušujú často: testy a changelog chýbajú zhruba v štvrtine PR, ktorých sa pravidlo týka.
Zapísanie pravidla znižuje šancu porušenia pri formáte názvu (odds ratio 0,35) a pravdepodobne pri testoch (0,45), pri package manageri nie.
Porušenia sa zriedka zachytia: človek ich pred merge opraví najviac v 7 % prípadov a v komentároch ich spomenie len v 0–2 %.
Medzi 2025 a 2026 nevidíme dôkaz, že by agenti pravidlá dodržiavali lepšie: jediné jasné zlepšenie, formát názvu, nastalo rovnako aj pri PR od ľudí.
Kto potrebuje testy alebo changelog, mal by ich vynútiť v CI, nie spoliehať sa na to, že agent pravidlo prečíta.

---

## 1 Úvod

**Kontext.** AI agenti ako GitHub Copilot, OpenAI Codex, Claude Code, Cursor a Devin už nie sú len doplňovanie kódu v editore. Samostatne dostanú úlohu, upravia repozitár a otvoria pull request. Dataset AIDev zachytáva vyše 932 tisíc takých PR v 116 tisíc repozitároch do augusta 2025 [cite AIDev] a podľa GitHubu v septembri 2026 začínalo agentom viac ako 40 % všetkých PR [cite Octoverse].

Projekty na to reagujú tak, že agentom píšu pokyny. Do repozitára pridajú context file, napríklad `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md` alebo `.cursorrules`, a do neho pravidlá projektu. Takých súborov rýchlo pribúda: GHAgentFiles eviduje históriu vyše 142 tisíc takých súborov z viac ako 27 tisíc repozitárov [cite]. Typické pravidlo znie napríklad „Use Conventional Commits for PR titles“ alebo „Always add tests for new functionality“.

**Medzera.** O týchto súboroch už vieme, čo v nich stojí [Agent READMEs] a či pomáhajú agentom na benchmarkoch [Gloaguen] alebo ich zrýchľujú [Lulla]. Nevieme však, či agenti pravidlá z týchto súborov v skutočných PR dodržiavajú. A samotné percento dodržania na to nestačí. Ak 90 % agent PR v projekte používa pnpm, nemusí to byť preto, že to stojí v AGENTS.md. Agent mohol jednoducho vidieť `pnpm-lock.yaml` a napodobniť ho. Treba teda oddeliť poslušnosť (správanie, ktoré spôsobilo pravidlo) od náhody (správanie, ktoré by agent mal aj bez neho). Agenti sa navyše menia z mesiaca na mesiac, takže odpoveď platná pre 2025 nemusí platiť v 2026.

**Prístup.** Pre každý agent PR zrekonštruujeme context files v podobe, akú mali v deň otvorenia PR, a nájdeme v nich štyri typy pravidiel, ktoré sa dajú overiť zo zmenených súborov a názvov. Každý (PR, pravidlo) pár označí checker ako dodržané, porušené alebo netýka sa. Rovnaký postup použijeme na dve obdobia: P1 = 2025 (AIDev) a P2 = 2026 (vlastné dáta z GitHubu). Kauzálnu otázku riešime porovnaním v rámci repa pred a po pridaní pravidla a kontrolou s PR od ľudí.

**Výskumné otázky.** (už sú v `.tex`)

**Hlavné zistenia.**
- RQ1: Formálne pravidlá agenti väčšinou dodržia (formát názvu porušuje 13 % PR), pravidlá s prácou navyše porušujú častejšie (testy aj changelog 26 %, po oprave o chyby checkera 13–24 %).
- RQ2: Zapísanie pravidla pomáha pri formáte názvu (OR 0,35, podporené kontrolou s ľuďmi) a pravdepodobne pri testoch (OR 0,45); pri package manageri nie, lebo agenti ho dodržia aj bez pravidla.
- RQ3: Porušenia sa takmer neopravujú (najviac 7 %) a reviewri ich takmer nespomínajú (0–2 %); PR sa buď zamietne, alebo zlúči aj s porušením.
- RQ4: Nevidíme dôkaz, že by agenti v 2026 dodržiavali pravidlá lepšie: celkový pokles (OR 0,41) je celý formát názvu a ten sa rovnako zlepšil aj ľuďom.

**Prínosy.**
- metóda, ako kontrolovať zapísané pravidlá voči skutočným PR podľa stavu context files v čase PR;
- prvé porovnanie v rámci repa, či agenti dodržiavajú pravidlo preto, že je zapísané;
- porovnanie 2025 a 2026 v tých istých repo, podľa nástroja a s kontrolou s ľuďmi;
- replikačný balík: kód, labelované páry pre obe obdobia, validačné hárky.

---

## 2 Súvisiace práce

**2.1 Context files.** Context file je obyčajný textový (Markdown) súbor v repe, ktorý agent načíta na začiatku práce. Každý nástroj má svoj: Claude Code číta `CLAUDE.md`, Codex `AGENTS.md`, Copilot `.github/copilot-instructions.md` [a podľa dokumentácie aj `AGENTS.md` – overiť od kedy], Cursor `.cursorrules` alebo `.cursor/rules`. Dôsledok pre nás: pravidlo môže stáť v súbore, ktorý daný nástroj nečíta (pozri ohrozenia validity). [citovať dokumentáciu nástrojov ako @misc s URL a dátumom]

**2.2 AI agenti v praxi.** Li et al. zaviedli pojem SE 3.0 a dataset AIDev [cite oba]. Zistili, že agent PR sa prijímajú menej často ako ľudské a sú štrukturálne jednoduchšie. AIDev použila aj MSR 2026 Mining Challenge [doplniť 2–3 blízke challenge články]. Staršia línia výskumu sa venuje botom v open source [Wessel 2018]. Na rozdiel od týchto prác sa nepýtame, či sa agent PR zlúči, ale či dodrží pravidlá, ktoré si projekt napísal.

**2.3 Štúdie context files.** Chatlatanagulchai et al. analyzovali 2 303 context files z 1 925 repozitárov: čo v nich stojí (najmä build a run pokyny, prehľad systému) a ako sa vyvíjajú (rastú po malých prírastkoch). GHAgentFiles [Cardoen, Mens, Decan] je dataset s celou históriou týchto súborov, na ktorom stavia naša rekonštrukcia pravidiel. Gloaguen et al. na benchmarku zistili, že context files nezvyšujú úspešnosť úloh a zvyšujú náklady o viac ako 20 %, hoci agenti pokyny väčšinou rešpektujú. Lulla et al. na 10 repozitároch a 124 PR ukázali, že s AGENTS.md agent beží kratšie (medián o 28,6 %) a spotrebuje menej výstupných tokenov (o 16,6 %). Arabat a Sayagh (MSR '26) na 48 944 agent PR z 2 449 projektov skúmali, či súvisí pridanie inštrukčného súboru s vyššou mierou merge. Žiadna z týchto prác nemeria dodržanie jednotlivých pravidiel v skutočných PR a ani to, či dodržanie spôsobilo samotné pravidlo.

**2.4 Plnenie inštrukcií pri LLM.** Benchmarky ako IFEval merajú, či model dodrží overiteľné inštrukcie („odpoveď nad 300 slov“, „bez čiarok“). Naše typy pravidiel sú ich obdoba na úrovni repozitára. Rozdiel je, že ide o skutočné úlohy, dlhý kontext a pravidlá, ktoré súperia s tým, čo agent v repe vidí.

---

## 3 Návrh štúdie

**Úvod sekcie.** Obrázok 1 ukazuje celý postup. Agent PR z dvoch období prejdú rovnakou detekciou agenta, ku každému zrekonštruujeme context files platné v deň otvorenia, nájdeme v nich pravidlá, stiahneme zmenené súbory a commity PR a checker každý (PR, pravidlo) pár označí. Na týchto labeloch stoja RQ1–RQ4.

**Jednotka analýzy.** Jednotkou je agent PR. Pozeráme jeho názov, správy jeho commitov a jeho čistý diff (všetky commity spolu). Prácu agenta, ktorá sa commitne mimo PR, neskúmame.

**3.1 Dáta a obdobia.** P1 tvorí AIDev v4 [cite], verejný dataset agent PR do 1. 8. 2025, v ktorom je pri každom PR uvedený nástroj. Z 71 677 agent PR malo v čase otvorenia context file 23 058 PR v 1 303 repozitároch. P2 sme stiahli sami cez GitHub GraphQL API: všetky PR z 50 „core“ repozitárov (50 repo s najviac labelovanými P1 PR) od januára do júna 2026. Horná hranica je daná tým, že GHAgentFiles končí 1. 7. 2026 (pri niektorých repo skôr) a pre neskoršie PR nevieme, čo v context file stálo. V tomto okne je 5 698 agent PR; z tých, ktoré sú pod niektorým z našich pravidiel, sme náhodne vybrali najviac 300 na repo, aby pár veľkých repo neprevážilo ostatné. Výsledok je 3 998 PR v 36 repozitároch. PR od ľudí (AIDev v3 pre P1, vlastný zoznam pre P2) používame len ako kontrolnú skupinu.

**3.2 Detekcia agentov.** Na P2 používame jednu spoločnú detekciu, ktorá kopíruje signály AIDev, aby boli obdobia porovnateľné. Používame len stopy pôvodu, nie klasifikátory AI-textu: účet, ktorý PR otvoril (Copilot, Devin, Jules), pätičku alebo odkaz v popise PR (Claude Code, Codex, Cursor) a prefix vetvy (`copilot/`, `cursor/`, `claude/`, `devin/`). Review boty (Cursor Bugbot, Devin Review) za agentov nepovažujeme. PR, ktorého jedinou stopou je vetva `codex/`, je nejednoznačný a vynechávame ho. Na AIDev detekcia nájde 100 % PR od Copilota, Devina a Julesa, 91 % od Claude Code, 84 % od Codexu a 57 % od Cursoru (AIDev nemá názvy vetiev).

**3.3 Platné pravidlá v čase PR.** Pre každý PR zoberieme z GHAgentFiles všetky zmeny context files v danom repe pred dátumom otvorenia PR a pre každú cestu necháme poslednú verziu. Zmazané súbory, staré cesty premenovaných súborov a symlinky vynecháme. Ide o aproximáciu podľa dátumu, nie podľa base commitu PR [dôvod: GHAgentFiles … – doplniť], čo rozoberáme v ohrozeniach validity.

**3.4 Typy pravidiel a ich detekcia.** Vybrali sme pravidlá, o ktorých sa dá rozhodnúť len zo zmenených súborov a názvov, a ktoré sú v context files časté (Tabuľka `tab:rules`). Pravidlá hľadáme regexom kľúčových slov, riadok po riadku a v každom súbore zvlášť. Pri testoch a changelogu vynechávame riadky, ktoré nie sú pravidlom pre každý PR: riadky v sekcii o release a publikovaní, podmienené riadky („if applicable“, „if the user asks“), kroky postupu pre jednu konkrétnu úlohu („Adding a new provider“) a changelog pravidlá v repe, kde context file zároveň hovorí, že changelog je generovaný automaticky. Ak nadpis hovorí o nových funkciách, pravidlo platí len pre feature PR. Ďalšie kandidátske typy z návrhu štúdie (zakázané cesty, zakázané závislosti, lint) sme vynechali [dôvod: málo PR, na ktoré sa vzťahujú / bez spustenia nástrojov sa nedajú rozhodnúť – overiť].

**3.5 Checkery.** Každý (PR, pravidlo) pár dostane label `complied`, `violated` alebo `not_applicable` (PR pravidlo porušiť nemohol, napr. PR mení len dokumentáciu a pravidlo hovorí o testoch). Zmenené súbory a správy commitov sťahujeme pre obe obdobia rovnako, z čistého diffu PR. Checkery sú zámerne zhovievavé: keď si nie sú isté, rozhodnú `not_applicable` alebo `complied`. Prehliadnuté porušenie považujeme za menšiu chybu ako vymyslené. Druh PR (feature, fix, docs, iné) odhadujeme z názvu, aby sa napríklad pravidlo „testy pre nové funkcie“ neuplatnilo na opravu chyby.

Príklad: AGENTS.md hovorí „Use Conventional Commits for PR titles“ a „Always add tests for new features“. Copilot otvorí PR „Add CSV export“ s commitmi „Initial plan“ a „Add export“, ktorý mení len `src/export.py`. Formát názvu je porušený (ani názov, ani commit nemá tvar `typ: popis`) a testy tiež (názov začína „Add“, takže ide o feature PR, zmenil sa zdrojový súbor, ale žiadny test). Keby sa PR volal „Fix crash in export“, pravidlo o testoch by sa naň nevzťahovalo.

**3.6 Validácia.** Detekciu aj checkery sme overili na vzorke, ktorá je stratifikovaná podľa labelu programu (na pravidlo a obdobie 15 porušených, 10 dodržaných, 10 netýka sa). Každý riadok naslepo označili dva jazykové modely (Gemini a Claude), každý len s codebookom a svojím hárkom. Sporné riadky a náhodnú vzorku zhodných rozhodol autor; ako pomôcku mal predoznačenie od Clauda. Validácia je teda robená s pomocou AI, nie nezávislými ľuďmi, a preto uvádzame aj výsledky pre prípad, že všetky spory vyhrá jeden alebo druhý model. Prvé kolo našlo chyby (napr. kroky release čítané ako pravidlá, zmazané context files brané ako platné, review boty brané ako agenti), ktoré sme opravili. Druhé kolo bolo na nových riadkoch a checkery sme potom už nemenili. Modely sa zhodli na 92 % zo 184 riadkov checkera (Cohenova kappa 0,88) a na 99 % zo 130 riadkov detekcie (kappa 0,99). Detekcia: všetkých 99 rozhodnutých PR priradených nástroju je naozaj od toho nástroja; z 27 PR označených ako ľudské však 8 nesie stopu agenta. Presnosť checkerov a opravené miery sú v Tabuľke `tab:validation`: formát názvu je presný (15 z 15 v oboch obdobiach), testy najmenej (36 % v P1, 60 % v P2), hlavne preto, že program nevidí testy písané priamo v zdrojovom súbore (Rust) a vyžaduje testy aj pri PR, ktoré menia len CI. Package manager: všetkých 23 porušení sme skontrolovali voči histórii PR v staršej kontrole, kde labely navrhol Claude (nie nezávislý človek), presnosť 86 %.

**3.7 Štatistika.** Mieru porušenia počítame ako porušené / (dodržané + porušené), raz cez všetky PR spolu a raz ako priemer mier jednotlivých repo, aby jedno repo s tisíckami PR neprevážilo ostatné. Zmeny v rámci repa testujeme Wilcoxonovým testom na párových mierach repo a podmienenou logistickou regresiou zoskupenou podľa repa, ktorá porovnáva len PR z toho istého repa. Výsledok uvádzame ako odds ratio s 95 % intervalom spoľahlivosti; OR menšie ako 1 znamená nižšiu šancu porušenia. Či sa nezmenil celý projekt, overujeme rozdielom rozdielov (difference-in-differences) s PR od ľudí. Pri presnosti uvádzame Wilsonove intervaly, pri zhode anotátorov Cohenovu kappu.

---

## 4 Výsledky

### RQ1 – Ako často agenti porušujú pravidlá?

**Motivácia.** Skôr než sa pýtame prečo, potrebujeme vedieť, ako často.

**Postup.** Len P1, bez párov `not_applicable`. Mieru uvádzame cez všetky PR aj ako priemer cez repo. Príklad, prečo oboje: repo A má 100 PR a 10 porušení, repo B 4 PR a 2 porušenia. Cez všetky PR je to 11,5 %, priemer repo 30 %. Prvé číslo opisuje hlavne repo A. Pridávame aj mieru opravenú o chyby checkera z validácie.

**Výsledky.** Formálne pravidlá agenti väčšinou dodržia: formát názvu porušuje 13 % PR, package manager 9 %. Pravidlá, ktoré znamenajú prácu navyše, porušujú častejšie: testy aj changelog chýbajú v 26 % PR, ktorých sa pravidlo týka. Po oprave o chyby checkera je to 23 % pri testoch a 13 % pri changelogu, no rozsah je široký (testy 7–28 %), takže pravidlá vieme zoradiť len hrubo. Pri testoch je surové číslo blízko opravenému len preto, že sa vyrušia dve chyby: checker označí za porušenie aj PR, ktoré testy mali v zdrojovom súbore alebo ich nepotrebovali, a zároveň prehliadne porušenia v PR, ktoré považuje za `not_applicable`.

Medzi nástrojmi sú rozdiely (priemer repo): Claude Code má najnižšie miery pri formáte názvu (4 %) a testoch (25 %), Codex takmer nikdy nevynechá changelog (1 %), Cursor (40 %) a Devin (75 %) najčastejšie vynechajú testy. Niektoré z týchto čísel stoja na malom počte PR (Devin pri testoch 13 PR v 2 repo).

**Odpoveď na RQ1.** Agenti väčšinou dodržia jednoduché formálne pravidlá, ale pravidlá, ktoré znamenajú prácu navyše (testy, changelog), porušujú zhruba v každom štvrtom PR, ktorého sa týkajú.

### RQ2 – Dodržiavajú agenti pravidlo preto, že je zapísané?

**Motivácia.** Vysoké dodržanie samo nedokazuje, že pravidlo malo účinok. Agent mohol napodobniť repo.

**Postup.** V tom istom repe porovnávame agent PR otvorené pred pridaním pravidla a po ňom. Repo musí mať aspoň 5 PR na každej strane a z nich aspoň 3 labelované. PR spred pravidla kontrolujeme voči prvej verzii pravidla v danom repe, aby obe strany mali rovnaké meradlo. Zmenu testujeme Wilcoxonom a podmienenou logistickou regresiou, aj s nástrojom a kalendárnym časom ako kontrolou. Pri formáte názvu porovnávame aj s PR od ľudí (AIDev v3 má pri ľudských PR len názvy, preto len tu). Changelog sme vynechali, lebo repo s dostatkom PR na oboch stranách bolo málo. Príklad: v `rnwood/smtp4dev` malo pred zapísaním pravidla nekonvenčný názov 44 % agent PR, po ňom 9 %.

**Výsledky.** Pri formáte názvu klesol medián miery porušenia z 24 % na 5 % a šanca porušenia v rámci repa klesla asi o dve tretiny (OR 0,35). Pri testoch medián klesol z 56 % na 27 % (OR 0,45), zlepšenie v 8 z 11 repo. Oba efekty platia aj s kontrolou nástroja a času (0,33 a 0,42), čo je dôležité, lebo agenti sa počas 2025 zlepšovali aj sami. Pri formáte názvu podporuje efekt aj kontrola s ľuďmi: agenti sa zlepšili zo 41 % na 16 %, ľudia nie (4 % pred, 21 % po), interakcia OR 0,079. Stojí to však len na 107 ľudských PR v 5 repo, takže to berieme ako predbežné. Efekt pri testoch stojí na najmenej presnom checkeri; obe strany porovnania kontroluje ten istý checker v tých istých repo, takže sa jeho chyby čiastočne vyrušia, ale nie nutne úplne. Pri package manageri efekt nevidíme: porušení je takmer nula aj bez pravidla, lebo agent sa riadi lockfilom, ktorý v repe už je.

**Odpoveď na RQ2.** Pri formáte názvu áno: po zapísaní pravidla agenti porušujú formát výrazne menej, a ľudia v tých istých repo nie. Pri testoch pravdepodobne áno, s výhradou k presnosti checkera. Pri package manageri pravidlo nič nemení, agenti ho dodržia aj bez neho.

### RQ3 – Čo sa stane s PR, ktoré pravidlo porušia?

**Motivácia.** Ak sa porušenia zachytia v review, sú lacné. Ak sa zlúčia, hromadia sa v kóde projektu.

**Postup.** Výsledok PR je zlúčený, zamietnutý (zatvorený bez merge) alebo otvorený (vynechávame). Copilot, Devin, Cursor a Jules commitujú pod vlastným účtom, takže ich commity vieme oddeliť od ľudských a skontrolovať samostatne. Tak zistíme, či porušenie opravil človek. Pri Claude Code a Codexe to nejde, lebo commitujú pod účtom používateľa. Či sa porušujúce PR zlučujú menej, testujeme podmienenou logistickou regresiou v rámci repa, len na zatvorených PR. Či si porušenie všimli reviewri, hľadáme regexom v komentároch ľudí (nie autora PR, nie botov).

**Výsledky.** Človek opraví porušenie pred merge najviac v 7 % prípadov. Oveľa častejšie sa PR zamietne (31–64 %) alebo zlúči aj s porušením (26–43 %; pri Claude Code a Codexe 55–70 %, kde opravy nevidíme). PR, ktoré porušia formát názvu, sa zlučujú výrazne menej (79 % vs. 40 %, OR 0,16). Nie sú to len nedokončené `[WIP]` PR (bez nich OR 0,21), ale efekt pochádza len z Cursoru a Copilotu. Pravdepodobné vysvetlenie je, že nekonvenčný názov často znamená PR, ktorý používateľ opustil (agent nikdy nenahradil názov issue), nie že ho maintaineri zamietli kvôli názvu. Pri changelogu (OR 0,45) a testoch (0,64) ide odhad tým istým smerom, ale nie je štatisticky významný. Ide o súvislosť, nie príčinu. Reviewri porušenie takmer nikdy nespomenú: 0–2 % porušujúcich PR (package manager 1 z 13).

**Odpoveď na RQ3.** Porušenia sa takmer nikdy neopravia ani nespomenú v review. Porušujúci PR sa buď zamietne, alebo sa zlúči aj s porušením.

### RQ4 – Zmenilo sa dodržiavanie medzi 2025 a 2026?

**Motivácia.** Agenti sa menia každý mesiac. Platí obraz z RQ1–RQ3 ešte v 2026?

**Postup.** 36 core repo s labelovanými PR v oboch obdobiach, rovnaké regexy, checkery aj sťahovanie. Pár (repo, pravidlo) používame, ak má aspoň 3 labelované PR v každom období. Podmienená logistická regresia zoskupená podľa (repo, pravidlo), každý nástroj porovnávame sám so sebou. Kontrolujeme zmenu mixu nástrojov, testy kontrolujeme aj voči rovnakému textu pravidla v oboch obdobiach (posledná P1 verzia), pri formáte názvu porovnávame s ľuďmi a porovnávame aj samotné context files na konci P1 a P2. Príklad: v `bootstrap-vue-next` porušilo formát názvu 50 % agent PR v 2025 a 10 % v 2026.

**Výsledky.** Cez všetky pravidlá porušujú agenti v 2026 menej (OR 0,41). To je však celé formát názvu, ktorý tvorí tri štvrtiny párov. Bez neho je OR 0,93 (nevýznamné) a s kontrolou nástroja 1,33. Časť poklesu je aj iný mix nástrojov: Claude Code mal v týchto repo 151 labelovaných PR v 2025 a 4 233 v 2026; s kontrolou nástroja sa OR posunie z 0,41 na 0,62.

Formát názvu sa zlepšil v 20 z 22 repo (priemer repo 15 % → 4 %). Lenže ľudia v tých istých repo sa zlepšili tiež: nekonvenčné názvy 20 % → 3 %, pri agentoch 28 % → 7 %. Interakcia v rozdiele rozdielov je 1,48 (nevýznamná). Zlepšenie je teda aspoň čiastočne trend celého projektu. Opiera sa to len o 50 ľudských P1 PR v 8 repo. Asi tretina „ľudských“ P2 PR vo validácii mala commity spoluautorované AI, ale to zlepšenie ľudí nevysvetlí: aj keby všetky mali dokonalý názov, ostatní ľudia by formát porušili najviac v asi 4 % PR, stále ďaleko pod 20 % z 2025.

Testy sa jasne nezmenili (36 % → 44 %, OR 1,11, nevýznamné); pri rovnakom texte pravidla OR 0,73 (p = 0,06). Výnimkou je Copilot, ktorý sa zhoršil aj pri rovnakom texte (OR 2,10, 36 % → 59 %), ostatné nástroje spolu sa zlepšili (0,38). Podľa nástroja sa jasne zlepšili Cursor (0,20) a Codex (0,24), Claude Code ide rovnakým smerom nevýznamne (0,49) a Copilot sa celkovo nezmenil (1,16). Devin má porovnateľné PR len v 1 repo. Package manager je v oboch obdobiach takmer bez porušení a changelog má len 1 porovnateľné repo.

Samotné context files narástli: medián v core repo stúpol z 1 súboru a 161 riadkov (august 2025) na 3 súbory a 325 riadkov (júl 2026). Formát názvu predpisuje 24 repo namiesto 17, testy 19 namiesto 14.

**Odpoveď na RQ4.** Nenašli sme dôkaz, že by agenti v 2026 dodržiavali zapísané pravidlá lepšie. Jediné jasné zlepšenie, formát názvu, nastalo rovnako aj pri ľuďoch. Pri testoch zmenu nevidíme, Copilot sa dokonca zhoršil.

---

## 5 Diskusia

**Pre maintainerov.** Zapísať pravidlo do context file má zmysel: pri jednoduchých formálnych pravidlách, ako je formát názvu, agenti po zapísaní naozaj menia správanie (RQ2). Pravidlá, ktoré znamenajú prácu navyše, ako testy a changelog, však agenti často vynechajú a reviewri si to väčšinou nevšimnú (RQ1, RQ3). Ak na nich projektu záleží, treba ich vynútiť v CI, napríklad commitlintom, kontrolou changesetu alebo požiadavkou na testy, a nespoliehať sa na to, že agent pravidlo prečíta. Pravidlá, ktoré len opakujú to, čo repo už ukazuje (package manager), pridajú málo.

**Pre tvorcov nástrojov.** Agenti vynechávajú práve pravidlá, ktoré stoja prácu. Jednoduchá kontrola pred otvorením PR (prejsť context file a overiť diff voči nemu) by bola lacná. Zhoršenie Copilota pri testoch v 2026 (RQ4) stojí za preskúmanie. Context files sa za rok zhruba zdvojnásobili; dlhšie súbory môžu jednotlivé pravidlá zriediť, čo súvisí so zisteniami Gloaguen et al.

**Pre výskumníkov.** Samotná miera dodržania nadhodnocuje poslušnosť. Treba porovnávať v rámci repa a mať kontrolnú skupinu: rovnaké zlepšenie formátu názvu by bez porovnania s ľuďmi vyzeralo ako lepšie čítanie pravidiel (RQ4). Checkery založené na názvoch súborov treba validovať pre každé pravidlo zvlášť a uvádzať opravené miery. Trendy v projektoch (napr. aj ľudia prechádzajú na Conventional Commits) môžu skresliť porovnania pred a po.

---

## 6 Ohrozenia validity

**Úvodná veta.** Nie všetky výsledky sú rovnako silné. Tabuľka `tab:evidence` zhŕňa, ktoré považujeme za overené a ktoré za prieskumné, a prečo.

**Validita konštruktu.** Pravidlá hľadáme regexom kľúčových slov, takže niektoré môžeme prehliadnuť alebo zle prečítať. Checkery pozerajú len na názvy súborov a titulky, nie na obsah zmien, preto nevidia testy písané priamo v zdrojovom súbore (Rust). Druh PR odhadujeme z názvu. Platné pravidlá určujeme podľa dátumu otvorenia PR, nie podľa base commitu. Nevytvorili sme ani zoznam pravidiel, ktoré daný nástroj naozaj vidí: ak Codex nečíta `CLAUDE.md`, „porušenie“ môže byť pravidlo, ktoré agent nikdy nevidel. To zvyšuje miery porušenia, kým zhovievavé checkery ich znižujú. Zmiernenie: opravy po prvom kole validácie, druhé kolo na nových dátach a opravené miery.

**Interná validita.** Porovnania pred a po (RQ2, RQ4) môže skresliť trend celého projektu. Kontrolu s ľuďmi máme len pre formát názvu a je malá (107 a 50 ľudských PR). Mix nástrojov sa medzi obdobiami zmenil, čo kontrolujeme v modeli. Ľudská skupina v P2 obsahuje aj PR s pomocou AI (8 z 27), ale odhad ukazuje, že to trend nevysvetlí. Nástroje v P1 sú z AIDev, v P2 z našej detekcie. RQ2 používa ľudské PR z AIDev v3, inak používame v4. V RQ3 vidíme opravy človekom len pri nástrojoch s vlastným účtom a vplyv na merge je len súvislosť.

**Externá validita.** Skúmame len štyri mechanicky overiteľné typy pravidiel; pravidlá o štýle či architektúre nepokrývame. Len GitHub, verejné repo a výber AIDev (repo s viac ako 100 hviezdičkami). P2 je 36 core repo, najviac 300 PR na repo, január až jún 2026. Detegujeme len prácu agentov, ktorá po sebe nechá stopu, a len prácu cez PR. Verziu modelu nevidíme: „Copilot 2026“ znamená čokoľvek, čo Copilot vtedy používal. P2 končí v júni 2026, teda pol roka pred napísaním článku.

**Validita záverov.** Validačné vzorky sú malé (9–15 porušení na pravidlo a obdobie), takže intervaly presnosti sú široké a opravená miera testov sa hýbe medzi 7 a 28 %. Robíme veľa testov naprieč pravidlami a nástrojmi bez korekcie na viacnásobné porovnávanie [uviesť alebo použiť Holmovu korekciu]. Pri package manageri a changelogu je v RQ2 a RQ4 málo repo, preto z nich závery nerobíme.

**Spoľahlivosť validácie.** Labely vznikli s pomocou AI: dva modely naslepo, spory rozhodol autor s predoznačením od Clauda. Tento krok preto nie je nezávislý od jedného z modelov a nenazývame ho ľudskou validáciou. Ako zmiernenie uvádzame výsledky aj pre prípad, keď všetky spory vyhrá jeden alebo druhý model.

---

## 7 Záver

Skúmali sme, či AI agenti v skutočných pull requestoch dodržiavajú pravidlá zapísané v context files ako AGENTS.md. Jednoduché formálne pravidlá agenti väčšinou dodržia a pri formáte názvu vidíme, že ich k tomu vedie práve zapísané pravidlo. Pravidlá, ktoré znamenajú prácu navyše, porušujú často, a projekty to takmer nezachytia: porušujúce PR sa zamietnu alebo zlúčia bez opravy. Medzi 2025 a 2026 sme nenašli dôkaz, že by sa agenti v dodržiavaní pravidiel zlepšili; jediné jasné zlepšenie nastalo aj u ľudí.

Ďalšia práca: pravidlá o štýle a dizajne s overeným LLM hodnotiteľom, pravidlá podľa base commitu namiesto dátumu, zohľadnenie toho, ktoré súbory daný nástroj číta, a dáta z druhej polovice 2026.

**Dostupnosť dát.** Replikačný balík [URL, tag `paper-v1`] obsahuje kód celého postupu (`src/ess_msr/`), notebooky rq1–rq4, labelované páry (PR, pravidlo) pre obe obdobia a validačný codebook, prompty a hárky (`validation/`). Vstupné dáta: AIDev z Hugging Face a GHAgentFiles; ich obsah ďalej nešírime. Presné príkazy sú v README balíka.

**Poďakovanie / použitie AI.** Pri anotácii validačnej vzorky sme použili jazykové modely (Claude, Gemini), ako opisuje sekcia 3.6, a pri písaní článku AI na spätnú väzbu k návrhom. Analýzy, rozhodnutia a finálny text sú autorove.
