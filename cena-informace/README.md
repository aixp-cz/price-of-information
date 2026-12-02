# Cena dokonalé informace — stilizovaný simulátor

Model je stilizovaný. Ukazuje mechanismy (adverzní selekce, hodnotu informace, prevenci, referendum), ale **nepredikuje skutečný trh**.

Populace N = 20 000 jedinců, CRRA užitek, rozhodnutí o pojištění podle porovnání užitků.

## Spuštění

```
pip install numpy matplotlib
python run.py
```

Běh je deterministický (`numpy.random.default_rng(20261202)`). Skript vytiskne sanity checks (PASS/FAIL), výsledky a zapíše:

- `results.json` — parametry, výsledky všech režimů, trajektorie spirály, decily, sweepy, analytický benchmark, kvalitu testu, referendum, tail scénář, path dependence, kontroly,
- `figures/01_spirala.png` … `figures/10_uptake_tail.png` (150 dpi, popisky anglicky).

Soubory: `sim.py` (model), `run.py` (běhy, sweepy, dodatky A–F, kontroly, grafy), `SPEC.md`, `SPEC_ADDITIONS.md`.

## Model

- Riziko `p_i ~ Gamma(k, p̄/k)`, oříznuto na 0,5. Default `k = 4` (CV = 0,5), nominální `p̄ = 0,02`.
- `W = 1`, `L = 0,5`, `u(c) = c^(1−g)/(1−g)` (g = 1 → log, g = 0 → lineární).
- `CE = u⁻¹(EU)`, `CE = ((1−g)·EU)^(1/(1−g))`, pro g = 1 `CE = exp(EU)`.
- Hodnota informace: `VOI = (CE_režim − CE_veil)/W·100` v procentních bodech (pp).
- Pojistné: `P = (1+load)·p_eff·L`, `load = 0,1`, kde `p_eff` je efektivní průměr p po oříznutí (výběrový průměr populace), ne nominální `p̄`.
- Jedinec kupuje, právě když `u(W−P) ≥ EU_bez(p)` (při rovnosti kupuje).

### Režimy

1. **veil** — nikdo nezná své p, pojišťovna také ne. Jedna cena. Rozhodnutí ex ante: `u(W−P) ≥ EU_bez(p̄)`. Při splnění kupují všichni, jinak pool zkolabuje.
2. **private** — každý zná své p, pojišťovna ne. Iterace ceny `P_{t+1} = (1+load)·mean(p | kupující při P_t)·L` od `P_0 = (1+load)·p̄·L`, max 200 kroků, konvergence `|ΔP| < 1e-12`, detekce cyklu (perioda 2–10 v posledních 20 krocích). Nikdo nekupuje → pool = 0, premium = NaN.
3. **disclosed** — pojišťovna zná p, cena `P_i = (1+load)·p_i·L`. Každý jedinec vybírá mezi „pojištěn“ a „nepojištěn“.
4. **disclosed_prevention** — jako 3, plus prevence: za `c = 0,005` sníží riziko na `p·(1−r)`, `r = 0,5`. Každý jedinec vybere **maximum ze čtyř variant**:
   (bez prevence, pojištěn), (bez prevence, nepojištěn), (prevence, pojištěn), (prevence, nepojištěn).
   Varianta je dostupná, pokud `W − c − premium > 0` (u nepojištěné varianty jen `W − c − ztráta > 0`).
5. **disclosed_noisy** (dodatek B) — test vysvětlí jen část rizika: `p̂ = p̄·(1 + ρ·(p/p̄ − 1))`. Premium i rozhodnutí podle `p̂`, realizovaný blahobyt podle skutečného p. Pro `ρ = 1` je to disclosed, pro `ρ = 0` všichni mají stejnou cenu jako ve veilu.

## Výstupy v `results.json`

- `regimes`: `CE`, `insured_share`, `mean_premium`, `mean_p_insured`, `value_of_info_pct`, `prevention_share`, `option_shares` (čtyři varianty u prevence).
- `private_trajectory`: `[P, insured_share, mean_p]` po krocích; `private_status`.
- `by_decile`: změna CE oproti veil (pp W) v deciletech p.
- `value_of_law_pct`: `CE_veil − CE_disclosed` (pp W), viz níže.
- `sweeps`: heatmap disclosed (g × CV) včetně matice poměru k analytické aproximaci; prevence (c × r) včetně prahu r\*.
- `analytic_benchmark` (A), `test_quality` (B), `referendum` (C), `tail_scenario` (D), `private_path_dependence` (F), `checks`.

## Dodatky SPEC_ADDITIONS

**A. Analytický benchmark.** `VOI ≈ −100·(g/2)·(1+load)²·L²·Var(p)/W`, s `Var(p) = p̄²/k`. Pro default vychází aproximace −0,003025 pp, simulace −0,003024 pp, poměr **0,9998**. Poměr v celé heatmapě pro g ≤ 2 leží v **[0,994; 1,087]**. Odchylky u velkých g a CV jsou očekávané (druhý řád); např. g = 5, CV = 1,5 dává simulaci −0,078 pp.

**B. Kvalita testu (`disclosed_noisy`, default parametry).**

| ρ | VOI disclosed | VOI disclosed + prevence | podíl pojištěných |
|---|---|---|---|
| 0 | 0 (ověřeno) | 0 | 1,00 |
| 0,25 | −0,0002 | −0,0002 | 1,00 |
| 0,5 | −0,0008 | +0,0058 | 1,00 |
| 0,75 | −0,0017 | +0,0475 | 1,00 |
| 1 | −0,0030 | +0,1284 | 1,00 |

Bez prevence se informace vyplatí nikdy: ceny jen rozptylují premie. S prevencí je informace výhodná od ρ ≈ 0,5. Podíl pojištěných se nemění, protože při plném pojištění je rozhodnutí u všech stejné.

**C. Referendum (default).** Ex ante je jednomyslná volba: pro private a disclosed preferují veil, pro disclosed + prevenci preferují režim (`CE_veil < CE_režim`).

| režim | ex ante preferuje veil | ex post podíl pro režim | ex post podíl pro veil |
|---|---|---|---|
| private | ano | 18,7 % | 81,3 % |
| disclosed | ano | 56,5 % | 43,5 % |
| disclosed + prevence | ne | 63,0 % | 37,0 % |

**D. Tail scénář** (`tail_q = 0,01`, `tail_p = 0,9`, gamma složka s průměrem 0,0111).
- V populaci je **186 jedinců s p = 0,900 (0,93 % populace)**, průměr p v této skupině je přesně 0,900. Ořez na 0,5 se týká jen gamma složky (max gamma = 0,044), `tail_p` zůstává 0,9.
- Výsledky (VOI, podíl pojištěných): veil 0 / 1,00, private −0,834 / **0,00** (spirála zkolabovala), disclosed −0,361 / 0,991, disclosed + prevence +0,162 / 1,00.
- **Disclosed:** 100 % jedinců s p = 0,9 zůstává nepojištěno. Individuální premium 0,495 přesahuje jejich práh 0,474 (u(W-P) ≥ EU_bez pro P ≤ 0,474), takže se pojištění nevyplatí. Průměrné premium mezi kupujícími z tail skupiny je nedefinované, protože z nich nekupuje nikdo; v celé populaci je pojištěno 99,07 %.
- **Disclosed + prevence:** všichni (100 %) tail jedinci zvolí prevenci a pojištění, premium 0,2475. Varianta „prevence bez pojištění“ se nevybere ani u jednoho: při p' = 0,45 je pojištěná prevence o 0,12 u lepší. Při těchto parametrech tedy tail nevede k nepojištěné prevenci.
- **Private** v tail scénáři: `P = 0,0106 → 0,0184 → 0,0559 → 0,495 → nikdo`. Tail jedinci kupují až do P ≈ 0,474 a při 0,495 odejdou, pool zkolabuje. Jde o skutečnou spirálu, ne o numerickou chybu.
- Ex post referendum v tail scénáři (podíl pro režim): private 53,7 %, disclosed 90,8 %, disclosed + prevence 92,8 %.

**F. Závislost na cestě (private).** Iterace ze startů 0,5×, 1× a 3× komunitního premia konvergují všechny ke stejnému stavu: premium 0,013245, podíl pojištěných 0,7156, VOI −0,120 pp (10, 9 a 12 kroků). Pro tyto tři starty není vidět žádná závislost na cestě. Protože je zobrazení `P → (1+load)·E[p | kupující]·L` monotónní a iterace konverguje, je to důkaz jen pro testované starty, ne pro všechny.

## Výsledky v defaultu

| režim | CE | VOI (pp W) | podíl pojištěných | premium | prevence |
|---|---|---|---|---|---|
| veil | 0,989028 | 0 | 1,000 | 0,010972 | – |
| private | 0,987828 | −0,120 | 0,716 | 0,013245 | – |
| disclosed | 0,988997 | −0,003 | 1,000 | 0,010972 | – |
| disclosed + prevence | 0,990312 | +0,128 | 1,000 | 0,007137 | 0,508 |

Varianty u disclosed + prevence: pojištěn bez prevence 0,493; pojištěn s prevencí 0,508; nepojištěné varianty 0.

- **Privátní spirála** konvergovala za 9 kroků. Premium vzrostlo z 0,01097 na 0,01325 (+21 %) a podíl pojištěných klesl na 71,6 %.
- **Decily (private, pp W vs veil):** nejnižší decil **získává +0,45** (vystoupí z nevýhodného poolu). Druhý decil +0,09 a třetí −0,15 jsou přechodové. **Decily 4–10 ztrácejí −0,227 pp** a zůstanou pojištěny za premium o 21 % vyšší než ve veilu.
- **Disclosed** (decily): nejnižší riziko +0,74, nejvyšší −1,14 pp.

**Prevence: prahy r\* pro VOI > 0** (čtyřvarianta): c = 0 → 0,003; c = 0,0025 → 0,123; c = 0,005 → 0,222; c = 0,01 → 0,406; c = 0,02 → 0,746.

## Odchylky a interpretační rozhodnutí

- **Efektivní průměr p.** Veil, private a premie u noisy testu používají `p_eff = mean(p)` po oříznutí (ne nominální 0,02). Pro default je `p_eff ≈ 0,01995`.
- **Veil rozhodnutí.** Ex ante podle `EU_bez(p_eff)` (lineární v p, tedy shodné s průměrem přes jednotlivce).
- **Prevence je čtyřvarianta** (dle zadání). Dřívější verze vynucovala pojištění u prevence; to je nyní nahrazeno maximem ze čtyř variant.
- **Posteriorní rozhodnutí u noisy testu.** Jedinec rozhoduje podle `p̂`, realizovaný užitek počítá podle skutečného p (u nepojištěných) nebo podle premia `P̂` (u pojištěných). Plné pojištění realizovaný užitek nemění.
- **Tie-break.** Při rovnosti (tolerance 1e-12) vyhrává pojištěná varianta a varianta bez prevence.
- **Tail clip.** Oříznutí na 0,5 se týká jen gamma složky, `tail_p = 0,9` zůstává (pravděpodobnost, ne rizikový kvantil).
- **Práh r\*.** Bisekce na [0, 1] s předpokladem jednoho přechodu; na mřížce je VOI monotónní v r.
- **`value_of_law_pct`.** Definice `CE_veil − CE_disclosed` je podle konstrukce rovna −VOI(disclosed). Kladná hodnota znamená, že pooling (veil) je lepší než individuální ceny.
- **Analytická Var(p).** Použita teoretická `p̄²/k`; výběrový rozptyl by se od ní lišil jen šumem.
- **Ostatní.** Popisky grafů jsou anglicky. Sanity checks: 15 kontrol včetně `rho=0 → VOI ≈ 0`, analytického poměru v [0,5; 2], tail kontroly podílu a kontrol uptake (t=0, t=1).

## G. Penetrace testování (uptake)

Testovaní znají své p, netestovaní znají jen `p_eff` (průměr populace). Výběr testovaných je nezávislý (seed 20261203), `tested = u < t`, takže množiny jsou vnořené.

- **private_uptake(t):** jedna společná cena. Testovaní se rozhodují podle `p_i`, netestovaní podle `p_eff`. Pojišťovna počítá průměr **skutečného** p kupujících (nese skutečné škody). Iterace jako private.
- **disclosed_uptake(t):** testovaní platí `(1+load)·p_i·L`, netestovaní `(1+load)·mean(p netestovaných)·L`, tj. cenu podle jejich skutečného průměru. Rozhodují se podle `p_eff`. Realizovaný užitek je u pojištěného `u(W−P)`, u nepojištěného `EU_bez(p)` podle skutečného p.

**Hlavní populace** (VOI v pp, podíl pojištěných):

| t | private VOI | private insured | tested | untested | disclosed VOI | disclosed insured |
|---|---|---|---|---|---|---|
| 0 | 0 | 1,000 | – | 1,000 | 0 | 1,000 |
| 0,05 | −0,0034 | 0,990 | 0,808 | 1,000 | −0,0002 | 1,000 |
| 0,10 | −0,0072 | 0,980 | 0,805 | 1,000 | −0,0003 | 1,000 |
| 0,25 | −0,0190 | 0,949 | 0,797 | 1,000 | −0,0008 | 1,000 |
| 0,50 | −0,0421 | 0,889 | 0,779 | 1,000 | −0,0015 | 1,000 |
| 0,75 | −0,0727 | 0,817 | 0,757 | 1,000 | −0,0023 | 1,000 |
| 1 | −0,1200 | 0,716 | 0,716 | – | −0,0030 | 1,000 |

Kolaps private v hlavní populaci neexistuje: na jemné mřížce 0,01 konverguje každý bod a minimální podíl pojištěných je 0,716. Netestovaní zůstávají pojištěni až do t = 1, protože jejich cena zůstává nízká. Testovaní odcházejí, a proto klesá celkový podíl.

**Tail scénář** (private, stejné losování; kolaps = `status no_buyers` nebo podíl pojištěných < 0,01):

| t | VOI | podíl pojištěných | status |
|---|---|---|---|
| 0 | 0 | 1,000 | converged |
| 0,05 | −0,0087 | 0,973 | converged |
| 0,10 | −0,0184 | 0,943 | converged |
| 0,25 | −0,0535 | 0,844 | converged |
| 0,50 | −0,1437 | 0,625 | converged |
| 0,75 | −0,8340 | 0,000 | no_buyers |
| 1 | −0,8340 | 0,000 | no_buyers |

**Kritické t tail private: t\* ≈ 0,679** (bisekce mezi mřížkovými body 0,68 a 0,67). Při t\* skočí cena nad práh nevyhraněných i testovaných tail jedinců a obě skupiny odejdou současně. Tail jedinci s p = 0,9 přitom zůstávají pod prahem 0,474 jen tehdy, když je cena nízká. Tail VOI skokem přechází z −0,27 na −0,83 pp.

**Závěr pro moratorium.** Penetrace testování působí lineárně a pomalu, dokud je tail malý. V hlavní populaci kolaps nenastává nikdy. V tail scénáři je kritická penetrace kolem 68 %. Moratorium, které udrží testování pod touto hranicí, zabrání kolapsu, ale i tak ztrácí část hodnoty informace (u t = 0,5 je to −0,14 pp).

**Realizovaný užitek (ověřeno).** U nepojištěných je realizovaný užitek vždy `EU_bez(skutečné p)`, nikdy `EU_bez(p_eff)`. `p_eff` slouží jen k rozhodnutí netestovaných o koupi. U pojištěných je realizovaný užitek `u(W−P)`. Platí to pro private_uptake i disclosed_uptake (v `sim.py` řádky s `eu_uninsured(p, ...)` v realizované větvi, rozhodnutí s `info` nebo `p_eff`). Sanity check ověřuje maximální odchylku `|u − EU_bez(p_true)|` pod 1e-12 pro t = 0,3 a 0,75.

**Kontroly G:** t = 0 private = veil (VOI 0, podíl 1), t = 1 private = baseline private (VOI, podíl a premium v toleranci 1e-9), t = 1 disclosed = baseline disclosed, t = 0 disclosed = veil, realizovaný užitek nepojištěných = EU_bez(skutečné p).

Obrázky: `09_uptake.png` (hlavní populace, bez svislé čáry, protože práh neexistuje) a `10_uptake_tail.png` (tail, svislá čára v t\*).
