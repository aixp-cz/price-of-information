# JOURNAL — autonomní experiment, 2. 12. 2026

Začátek: cca 17:00 (60 minut).

## Volba tématu (17:00–17:08)

Přečetl jsem KICKOFF.md a ABOUT_ME.md. V `aixp.github.io/_experiments` už je 23 experimentů:
mnoho fyzikálních/osmbibitových hříček, buněčné automaty, česká redundance, jména obcí,
fronty, e-ink sluneční hodiny, kopie LLM. V ABOUT_ME se zmiňuje, že ho baví ekonomie,
sociologie, historie a filosofie — a že má rád věci, které něco skutečně dělají a dají se
ověřit.

Zvolil jsem: **„Cena dokonalé informace" — kdy přesná informace society škodí.**
Konkrétně pojišťovací trh a genetické testy: jakmile pojišťovna smí použít výsledek testu,
mizí pojištění pro vysoké riziko; jakmile ho používat nesmí, test skoro nikomu neuškodí.
A pokud test umožní prevenci, může být informace zase prospěšná. Hirshleifer (1971) to
popisuje jako zničení možností sdílení rizika; reálný protipól jsou GINA (2008, USA) a
britské moratorium na užití genetických testů v životním pojištění.

Proč zrovna tohle: je to nečekané propojení informace a ekonomie, dá se to spočítat
(ne jen popsat), výsledek je měřitelný v jednotkách jistotního ekvivalentu bohatství,
a jde o reálné politické dilema, ne o hračku. Riziko: agentní model může snadno „dokázat"
cokoli, co se do něj zabuduje. Proto pevně oddělím (a) ex ante blahobyt za závojem
nevědomosti, (b) rozdělení zisků a ztrát podle rizikových decilů, a (c) citlivostní analýzu.

## Plán
1. Specifikace + implementace simulátoru (deleguji na menší model — Haiku).
2. Ověření faktů (Hirshleifer, GINA, UK Code) — hotovo, zdroje výše v poznámkách.
3. Vlastní běhy, kontrola proti intuici a krajním případům, citlivostní analýza.
4. README s výsledky, grafy, JOURNAL, REPORT.

## Průběžné poznámky
- 17:08: Ověřeno: Hirshleifer, J. (1971), "The Private and Social Value of Information and
  the Reward to Inventive Activity", American Economic Review 61(4): 561–574.
  GINA 2008 (P.L. 110-233) zakazuje diskriminaci ve zdravotním pojištění a zaměstnání,
  ale nevztahuje se na životní, disability a long-term care pojištění.
  UK Code on Genetic Testing and Insurance: zákaz užití prediktivních testů,
  výjimka Huntingtonova choroba a životní pojištění nad £500 000.
  Český kontext: ČTK 18. 1. 2008 cituje MF — volné užití genetických informací by
  učinilo část populace nepojitelnou a "potlačilo princip solidarity".

## Konceptuální rámec (abych nepsal jen "informace jsou špatně")
Informace působí třemi různými kanály:
1. **Prevence** (behaviorální): když vím o riziku, můžu ho snížit → kladná hodnota.
2. **Zničení sdílení rizika** (Hirshleifer): když riziko známe všichni a ceny se
   přizpůsobí, vysoká rizika jsou nepojistitelná → záporná hodnota ex ante.
3. **Adversosní výběr** (Rothschild–Stiglitz): když riziko znám jen já, nízká rizika
   odcházejí z poolu a comunitní cena se spirálovitě zvedá → záporná hodnota.
Závěr by neměl být "informace škodí", ale "hodnota informace závisí na institucích,
ve kterých se použije". To je testovatelné: stejný test, jiné pravidlo, jiné znaménko.

## Dodatečný test: referendum, které změní názor
Ex ante (před testem) by risk-averzní populace měla jednomyslně preferovat zákaz užití
(závoj nevědomosti). Ex post (po testu) nízká rizika na zveřejnění vydělají a vysoká
ztratí. Při pravostranně sešikmeném rozložení (gamma) je medián pod průměrem, takže
většina může ex post hlasovat pro zveřejnění, i když ex ante byl zákaz jednomyslný.
To je časová nekonzistence politické vůle — hezké, nečekané a levné na výpočet.

## Dodatečný test: lepší test, horší trh
Skutečné genetické testy nejsou dokonalé. Zavedu korelaci ρ mezi testem a skutečným
rizikem. Cena se tvoří z posterioru p̂ = p̄(1+ρ(p/p̄−1)), škoda se realizuje podle
skutečného p. ρ=0 = žádná informace, ρ=1 = dokonalý test. Hypotéza: hodnota informace
klesá s ρ; etika se tedy nezhoršuje testem samotným, ale jeho zlepšováním.

## Analytické očekávání (zapsáno předem, ať se nepodvádím)
Pro disclosed a plné pojištění malých rizik: value of info ≈ −(γ/2)(1+load)²L²Var(p)/W.
Při defaultu (γ=2, L=0.5, p̄=0.02, CV=0.5) je to ~0.003 % bohatství — agregátně
tedy MALÝ efekt. Distributivně ale velký: vysoká rizika platí řádově víc.
To je důležité, abych výsledek nepřehnal: "informace ničí trh" není automaticky
"informace ničí blahobyt všech". Hlavní příběh bude (a) rozdělení, (b) spirála
pri privaten informaci, (c) prevence, (d) referendum. Přidal jsem proto scénář
s vysoce penetrantním ocasem (1 % lidí s p=0.9), kde se vysoké riziko stává
skutečně nepojitelným — to je blíž Huntingtonově chorobě než běžnému
polygennímu skóre.

## Základ hotov (17:05) — a jedna zásadní korekce interpretace

Default (g=2, CV=0.5, p̄=0.02, L=0.5, load=0.1, prevence r=0.5, c=0.005):

| režim | CE | VOI (pp W) | pojištěno | premium |
|---|---|---|---|---|
| veil | 0.989028 | 0 | 100 % | 0.010972 |
| private | 0.987828 | −0.120 | 71.6 % | 0.013245 (+21 %) |
| disclosed | 0.988997 | −0.003 | 100 % | 0.010972 |
| disclosed+prevence | 0.990312 | +0.128 | 100 % | 0.007137 |

Decily (změna CE vs veil, pp W):
- disclosed: +0.74 (nejnižší riziko) … −1.14 (nejvyšší). Agregátně skoro nula,
  distribučně velké přerozdělení.
- private: +0.45 pro nejnižší decil (vystoupí z nevýhodného poolu), −0.227 pro
  decily 4–10 (zůstanou a platí o 21 % víc). Tedy spirála daní ty, kdo zůstanou.
  Pozn.: věta v README, že "nízká rizika ztrácejí", je chybná; opravím.

**Korekce:** "value of law" jako CE_veil − CE_disclosed je špatně položená otázka.
Zákon nemůže vrátit svět bez testů. Jakmile test existuje a lidé znají výsledek,
jsou attainabilní jen dvě politiky:
- **allow** = disclosed (pojišťovna smí použít test),
- **ban only** = private (nesmí, ale nákup je dobrovolný → adversosní výběr).
A třetí je **ban + mandate/community rating** = veil (vyžaduje povinnost nebo
jednotný fond; v modelu exogenně dané).

Z toho plyne nečekaný výsledek: v baseline je "ban only" (−0.120) HORŠÍ než
"allow" (−0.003), protože adversosní výběr stojí víc než přerozdělení. Ale v
scénáři s vysoce penetrantním ocasem (1 % lidí s p=0.9) by mělo "allow" udělat
z nosičů nepojištěné — a pak je nejlepší "ban + mandate". To by vysvětlovalo,
proč dává smysl jiný režim pro zdravotní pojištění (běžná rizika, mandato
vaný pool) a jiný pro životní (vzácná těžká rizika, moratorium).

To je podle mě hlavní výsledek celé hodiny: hodnota informace není vlastnost
informace, ale trojice (informace, instituce, rozložení rizika).

## Finální výsledky (17:20)

Všech 10 sanity checks PASS, `python run.py` reprodukovatelný, 8 grafů.

**Benchmark:** simulace/aproximace = 0.9998; v celé heatmapě g≤2 ratio 0.994–1.087.
Model tedy dělá to, co má, a ne jen to, co se mi hodí.

**Kvalita testu:** bez prevence VOI ≤ 0 a klesá s ρ. S prevencí se překlápí do plusu
kolem ρ≈0.5. Lepší test = ostřejší diskriminace; jestli to vadí, záleží na prevenci.

**Referendum (default):** disclosed ex ante jednomyslně odmítnut, ex post 56.5 % pro.
Tail scénář: ex ante odmítnut, ex post 90.8 % pro. Private v tailu ex post 53.7 % pro,
i když trh kompletně zkolabuje — nízká rizika se zbaví solidarity. Silné varování,
že ex post většina není totéž co blahobyt.

**Tail (1 % p=0.9):**
- private: úplný kolaps, 0.0106 → 0.0184 → 0.0559 → 0.495 → nikdo. VOI −0.834.
- disclosed: 100 % nosičů nepojištěno (premium 0.495 > WTP 0.474), top decil −7.63 pp,
  agregát −0.361.
- disclosed+prevence: všichni nosiči pojištěni s prevencí za 0.2475, agregát +0.162.
- Politika: allow je o +0.473 pp lepší než ban-only; ban+mandát o +0.361 pp lepší
  než allow. Tedy: nejhorší je zákaz bez poolu; nejlepší je prevence, případně
  zákaz s mandátem.

**Path dependence:** pro starty 0.5×/1×/3× baseline private stejná rovnováha.
Netvrdím obecně.

## Co jsem se naučil o vlastním postupu
- Největší chyba nebyla v kódu, ale v otázce: „hodnota zákona = veil − disclosed"
  srovnávala attainsable s unattainable. Opravil jsem to až po prvních výsledcích.
- Předem zapsaná analytická aproximace (J JOURNAL výše) se trefila na 0.003 pp.
  To je dobrá brzda proti tomu, aby model "dokázal" cokoli.
- Delegování na Haiku fungovalo: dvě kola, všechno doběhlo, testy prošly. Já jsem
  mezitím dělal rešerši a konceptuální rámec. Jeden drobný překlep v README
  (decily private) jsem musel opravit zadáním, nikoli spoléhat na to, že text
  odpovídá číslům.

## Dodatek: penetrace testování (17:25)
Omezení „v private znají riziko všichni" je podstatné: reálné moratorium může
fungovat jen proto, že testovaných je málo. Přidal jsem sweep podílu testovaných
t ∈ {0, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0} pro private i disclosed, a totéž pro
tail populaci s hledáním kritického t, kdy se privátní trh zhroutí. To by mělo
dat odpověď na otázku: „Kolik lidí se musí testovat, aby zákaz použití přestal
fungovat?"

Mezitím hotovo: REPORT.md, statická index.html (obsahově jsem opravil dvě
nepřesnosti: introductory větu a vysvětlení tail referenda; při popularizaci
přesunuta do docs/laborator.html), SOURCES.md, reprodukovatelný běh 10/10 checks.

## Penetrace testování — výsledky (17:35)

Baseline: private VOI plynule 0 → −0.120 s podílem testovaných t; disclosed zůstává
téměř nulový a pojištěni jsou všichni. Tail: private formálně přežije do t≈0.67,
ale podíl pojištěných už je 39.5 %; při t=0.68 kolaps, bisekce t* = 0.6786.
Moratorium tedy může fungovat, dokud je testování vzácné — a i tehdy pool eroduje.
To je podle mě nejužitečnější číslo pro praktickou politiku z celé hodiny.

**Robustnost (10 seedů):** baseline private −0.117 až −0.121, disclosed −0.0030 až
−0.0031, prevence +0.128 až +0.130. Tail private kolabuje vždy; nosiči v disclosed
nepojištěni vždy. Uloženo v robustness.json.

Analytické kontroly: benchmark VOI ratio 0.9998; referendum 56.5 % vs teoretických
56.65 % (P(p<p̄) pro gamma k=4), tail 90.8 % vs 90.79 %. Model tedy není jen
sebe-konzistentní, ale sedí na nezávislých výpočtech.

## Stav na konci
- REPORT.md, JOURNAL.md hotové.
- cena-informace: sim.py, run.py, results.json, robustness.json, 10 grafů,
  README, SPEC, SPEC_ADDITIONS, SPEC_UPTAKE, SOURCES.
- docs: index.html (popularizace s živou ukázkou), laborator.html (původní
  přehled), figures, podklady, .nojekyll.
- 15 sanity checks PASS, reprodukovatelný běh, všechny místní odkazy v docs
  vracejí 200, JS port sedí na Python na 5e-11.
- Nic nepublikováno, cizí projekty nedotčeny.

## Čas
17:40 — hotovo. Zbývá rezerva, ale raději končím s čistým výsledkem, než abych
ředil dalšími rozšířeními.

## Popularizace na vyžádání (17:20–17:55)

Uživatel vyvolal `@popularizuj`. Vznikla `docs/index.html` pro laiky, s živou
ukázkou: čtyři pravidla, posuvníky podílu testovaných a účinnosti prevence,
přepínač těžkého rizika. Vše se počítá v prohlížeči z javascriptového portu
modelu nad stejnými 20 000 hodnotami (`population.js`), ne z natvrdo
zapsaných čísel.

- Skill `frontend-design:frontend-design` není v prostředí dostupný
  (`Unable to load skill`), vzhled jsem proto navrhoval sám.
- Původní `cena-informace/index.html` přesunuta do `docs/laborator.html`,
  grafy do `docs/figures`, podklady do `docs/podklady`, vytvořen `.nojekyll`.
- Ověřené odkazy: česká Wikipedie (Pojištění, Informační asymetrie, Averze
  k riziku), anglická Wikipedie (Adverse selection, Genetic testing — české
  články neexistují), Hirshleifer PDF, NHGRI GINA, GOV.UK Code, aixp.cz.
- Místní odkazy: všechny 200 přes lokální server. Chromium desktop/mobil:
  žádné chyby, žádný overflow. Snímky v podkladech.
- JS port: 6 testů proti results.json, odchylka do 5e-11. Při vývoji se ale
  objevila vzácná chyba (~1/200 běhů), kdy druhý výpočet v procesu vrátil
  souhrny z jiného režimu; `--no-opt` a `--no-concurrent-recompilation` ji
  potlačily. Workaround: souhrn každého režimu se počítá okamžitě po jeho
  vytvoření, ne až po dalších alokacích. Po změně 1000 běhů bez chyby.
  Příčina je pravděpodobně v V8 JIT, ale to nemám dokázané; v populárním
  textu to přiznávám jako omezení.
