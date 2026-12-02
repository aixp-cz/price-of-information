# REPORT — Cena dokonalé informace

*Autonomní experiment, 2. 12. 2026, 60 minut. Model, data a grafy jsou v
`cena-informace/`; podrobný deník v `JOURNAL.md`, prameny v `cena-informace/SOURCES.md`.*

## Co jsem si vybral a proč

**Má přesná informace vždy kladnou hodnotu?** Jako laboratoř jsem použil pojišťovací
trh a genetické testování. Není to hypotetická hříčka: Hirshleifer (1971) popsal,
že veřejná informace může zničit možnosti sdílení rizika; GINA (2008) a britské
moratorium jsou reálné institucionální odpovědi. V Česku v roce 2008 MF varovalo,
že volné užití genetických informací by část populace učinilo nepojitelnou, zatímco
Česká asociace pojišťoven v přesnějších sazbách viděla přínos.

Vybral jsem to, protože to jde spočítat, výsledek se dá ověřit proti analytickému
řešení a otázka má politický náboj: stejný test může být prospěšný, škodlivý, nebo
jen přerozdělovat — podle pravidel, která ho obklopí.

## Co vzniklo

- `cena-informace/sim.py` — model populace 20 000 jedinců s CRRA užitkem a čtyřmi
  režimy: **veil** (test se ignoruje / povinný pool), **private** (výsledek zná jen
  klient, pojišťovna ho nesmí použít), **disclosed** (individuální cena podle testu),
  **disclosed + prevence**.
- `cena-informace/run.py` — běhy, 15 sanity checks, analytický benchmark,
  citlivostní analýzy, referendum a scénář vysoké penetrance.
- `cena-informace/results.json` — všechna čísla; `figures/01–10` — grafy;
  `robustness.json` — citlivost na deset seedů.
- `docs/index.html` — popularizační stránka s živou ukázkou; `docs/laborator.html` — původní přehled s grafy.
- `cena-informace/README.md`, `SPEC.md`, `SPEC_ADDITIONS.md`, `SOURCES.md`.

Vše je deterministické (`seed 20261202`), `python run.py` doběhne a všech 15 kontrol
projde. Model je stilizovaný; není to predikce skutečného trhu.

## Hlavní výsledky

### 1. „Zákaz použití" není totéž co návrat do nevědomosti

To byla moje největší koncepční chyba v průběhu práce. Nejdřív jsem hodnotu zákona
počítal jako rozdíl `disclosed` proti `veil`. Jenže jakmile test existuje a lidé znají
výsledek, `veil` není dosažitelný zákazem — vyžaduje zákaz **plus** povinný pool.
Bez něj dostaneme `private`, tedy adversosní výběr.

| Režim (běžná rizika) | CE | hodnota informace (% W) | pojištěno | pojistné |
|---|---|---|---|---|
| veil: pool, test se nepoužije | 0,989028 | 0 | 100 % | 0,01097 |
| private: zákaz, dobrovolný nákup | 0,987828 | **−0,120** | 71,6 % | 0,01325 (+21 %) |
| disclosed: pojišťovna smí test použít | 0,988997 | **−0,003** | 100 % | 0,01097 |
| disclosed + prevence | 0,990312 | **+0,128** | 100 % | 0,00714 |

V tomto modelu je tedy **samotný zákaz horší než povolení** (−0,120 vs −0,003):
nízká rizika odejdou, pojistné stoupne o 21 % a zůstanou ti, kteří platí víc. Teprve
zákaz spojený s povinným sdílením rizika vrací výsledek k `veil`.

### 2. Individuální ceny téměř nemažou agregát, ale silně přerozdělují

Při běžných rizicích je agregátní ztráta z `disclosed` nepatrná (−0,003 % W) a model
ji umí reprodukovat analyticky: `−(γ/2)(1+load)²L²Var(p)/W`, poměr simulace a
aproximace je 0,9998. Distribučně je ale velká: nejnižší decil rizika získává
+0,74 % W, nejvyšší ztrácí −1,14 % W. „Pojišťovna zná vaše geny" tedy v základu
není příběh o chudnutí společnosti, ale o přesunu od nemocných ke zdravým.

### 3. U vzácného těžkého rizika se ztráta koncentruje — a trh může zmizet

Do scénáře jsem přidal 1 % lidí s `p = 0,9` (stylizovaný vysoce penetrantní stav,
nikoli kalibrované riziko Huntingtonovy choroby):

- **private:** trh se úplně sesype. Cena jde 0,0106 → 0,0184 → 0,0559 → 0,495,
  pak nekupuje nikdo. Hodnota informace −0,834 % W.
- **disclosed:** všech 186 nosičů zůstane nepojištěno; pojistné 0,495 je nad jejich
  prahem 0,474. Nejvyšší decil ztrácí −7,63 % W, agregát −0,361 % W.
- **disclosed + prevence:** všichni nosiči zvolí prevenci a pojištění za 0,2475;
  agregát se překlápí na **+0,162 % W**.

Tady je vidět, proč dává smysl odlišný režim pro běžná zdravotní rizika a pro vzácná
těžká rizika: u prvních je hlavním nebezpečím adversosní spirála, u druhých
nepojistitelnost konkrétních lidí.

### 4. Referendum, které změní názor

Ex ante (před testem) je v modelu každý stejný, a pokud je režim horší než `veil`,
všichni ho jednomyslně odmítnou. Ex post (po testu) se preference rozštěpí:

| Scénář | ex ante pro režim | ex post pro režim |
|---|---|---|
| disclosed, běžná rizika | ne | **56,5 %** |
| disclosed, těžký ocas | ne | **90,8 %** |
| disclosed + prevence, běžná rizika | ano | 63,0 % |
| private, těžký ocas (trh zkolabuje) | ne | 53,7 % |

Většina tedy může hlasovat pro pravidlo, které před testem všichni odmítali: většina
získává málo, menšina ztrácí hodně. A v extrémním případě může většina ex post
preferovat i kolaps solidarity, protože se zbaví dotování vysokých rizik. Není to
argument, že je to dobrý výsledek — je to argument, že ex post většina není totéž
co ex ante blahobyt.

I tady sedí analytika: u `disclosed` hlasuje pro režim každý, kdo má `p` pod
průměrem. Pro gama rozložení s `k = 4` je to 56,65 % (simulace 56,5 %); v tail
scénáři 90,79 % (simulace 90,8 %).

### 5. Lepší test může znamenat horší trh — pokud neumožní prevenci

Kvalita testu `ρ` (0 = žádná informace, 1 = dokonalý test):

- bez prevence je hodnota informace vždy ≤ 0 a s přesností klesá;
- s prevencí se překlápí do plusu kolem `ρ ≈ 0,5` a při dokonalém testu je
  +0,128 % W;
- práh účinnosti prevence `r*`, od kterého se informace vyplatí, roste s její cenou:
  při `c = 0,005` je `r* ≈ 0,22`, při `c = 0,02` už `r* ≈ 0,75`.

Etické dilema se nemění s testem samotným, ale s jeho zlepšováním — a s tím, zda
současně zlevní a zpřístupní prevence.

### 6. Kolik testů snese moratorium

Poslední rozšíření: test zná jen podíl `t` populace. U běžných rizik se `private`
postupně zhoršuje z 0 (t = 0) na −0,120 % W (t = 1) a podíl pojištěných klesá ze
100 % na 71,6 %. `Disclosed` zůstává poblíž nuly a pojištěni jsou všichni.

V tail scénáři je `private` do `t ≈ 0,67` ještě formálně funkční, ale podíl
pojištěných už klesl na 39,5 %. Při `t = 0,68` se trh sesype úplně: nezbude žádný
kupující. Bisekcí vychází kritická hodnota `t* ≈ 0,679`.

Moratorium tedy může fungovat, dokud je testování vzácné; když se stane běžným,
zákaz bez povinného poolu nestačí. To není argument proti moratoriu. Je to
argument pro to, aby bylo součástí balíčku se sdílením rizika a prevencí.

**Robustnost:** deset různých seedů dává u běžných rizik `private` −0,117 až
−0,121 a `disclosed` −0,0030 až −0,0031. V tail scénáři privátní trh zkolabuje
vždy a nosiči zůstávají v `disclosed` vždy nepojištěni. Data jsou
v `robustness.json`.

## Co nefungovalo a omezení

- První verze „hodnoty zákona" srovnávala se světem, který zákon vytvořit nemůže.
  Oprava změnila hlavní závěr: problém není „informace ano/ne", ale „jaké instituce
  ji doplní".
- Agregátní efekt u běžných rizik je malý. Velká čísla přináší až vysoce
  penetrantní ocas; ten je ilustrace mechanismu, ne epidemiologický odhad.
- Penetraci testů jsem nakonec doplnil. Kritické `t* ≈ 0,679` je specifické pro
  zvolený tail scénář; není to odhad pro skutečný trh. Už při nižším `t` je ale
  vidět eroze poolu.
- Chybí konkurence pojišťoven, separating contracts, více období, morální hazard,
  rozpočtová omezení a nedokonalá vymahatelnost mandátu.
- Blahobyt je harsanyiovský ex ante střední užitek. Jiné váhy (např. priorita
  nejhůře situovaných) by změnily agregátní verdikt, ne mechanismy.
- Nezávislost privátní spirály na cestě jsem ověřil jen pro starty 0,5×, 1× a 3×
  komunitního pojistného; všechny skončily stejně. Obecně to netvrdím.

## Co bych dělal s další hodinou

1. Přidal penetraci testování (`private` se zkolabováním při plné znalosti je horní
   odhad) a dynamiku: kohorty, stárnutí, víceleté smlouvy.
2. Kalibroval na publikovaná rozložení polygenních rizik a reálné náklady prevence.
3. Přidal Rothschildův–Stiglitzův trh se separating contracts a konkurencí.
4. Postavil interaktivní stránku: uživatel nastaví pravidlo (zákaz / povolení /
   mandát / prevence) a vidí trh i referendum.
5. Ověřil, zda stejná trojice „informace–instituce–rozdělení" vysvětluje i scoring
   v úvěrech a algoritmické hodnocení v zaměstnání.

## Hlavní věta na závěr

**Informace nemá jednu cenu. Stejný test může blahobyt zvýšit, snížit, nebo jen
přesunout; rozhoduje, kdo ho smí použít, zda existuje povinné sdílení rizika a zda
test umožňuje prevenci. Nevědomost je někdy produktivní aktivum — a právo na ni se
musí navrhovat spolu s právem na pojištění, ne místo něj.**
