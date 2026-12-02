# SPEC — simulátor „Cena dokonalé informace"

Jazyk: Python 3, numpy + matplotlib. Žádné další závislosti. Vše v tomto adresáři.
Deterministické (numpy.random.default_rng(seed)), seed default 20261202.

## Model

Populace N=20000 jedinců. Bohatství W=1.0. Ztráta L=0.5 (50 % bohatství).
Riziko p_i ~ Gamma(shape=k, scale=p_bar/k), tj. střední hodnota p_bar=0.02,
variační koeficient CV=1/sqrt(k). Default k=4 (CV=0.5). Oříznout p_i na max 0.5.
CRRA užitek u(c) = c^(1-g)/(1-g), g=2 default. g=1 → log.

Jistotní ekvivalent CE = u^{-1}(EU). Pro CRRA: CE = ((1-g)*EU)^(1/(1-g)).
Pro g=1: CE = exp(EU). Všechny „hodnoty informace" reportovat jako
(CE_rezim - CE_závoj) / W * 100, v procentních bodech bohatství.

Loading: premium = (1+load) * očekávaná ztráta pojištěného poolu, load=0.1 default.

EU bez pojištění pro typ p: (1-p)*u(W) + p*u(W-L).
EU s plným pojištěním za premium P: u(W-P).
Typ si koupí pojištění, právě když u(W-P) >= EU_bez(p). (Při rovnosti kupuje.)

## Režimy

1. `veil` — nikdo nezná své p, pojišťovna také ne. Jedna comunitní cena.
   Premium = (1+load)*p_bar*L. Všichni kupují (ověřit podmínkou výše; pokud by
   p_bar*L loading byl tak vysoký, že by průměrný typ nekoupil, pool se sesype —
   to je OK, reportovat). Welfare = průměr u(W-P) přes všechny.

2. `private` — každý zná své p, pojišťovna ne. Jedna comunitní cena.
   Iterace: začni P=(1+load)*p_bar*L. V každém kroku spočti, kdo kupuje při P,
   spočti mean p kupujících, nové P=(1+load)*mean_p*L. Ulož celou trajektorii
   (P, podíl pojištěných, mean p) do results. Iteruj max 200 kroků nebo do
   konvergence |P_new-P|<1e-12. Pokud kupující nikdo nezbude, pool = 0, premium = NaN.
   Pozor na oscilace: reportuj konvergenci i případný cyklus (detekuj posledních 20
   kroků). Pro welfare použij poslední (konvergovanou) cenu.

3. `disclosed` — pojišťovna zná p_i, cena je individuální:
   P_i = (1+load)*p_i*L. Každý typ se rozhodne podle podmínky výše.
   Welfare = průměr [u(W-P_i) pokud kupuje, jinak EU_bez(p_i)].

4. `disclosed_prevention` — jako 3, ale testovaný může zaplatit cost c=0.005
   a snížit své riziko na p_i*(1-r), r=0.5 default. Pojišťovna vidí výsledné riziko
   (a cenu podle něj). Jedinec zvolí prevenci, pokud mu zvýší užitek:
   max( u(W-c-P(p*(1-r))), EU_bez_prevence_s_pojištěním(p) ), kde druhá možnost je
   outcome z režimu 3 pro daný typ. Pokud prevence + pojištění < W. Pokud by
   c+P > W, prevenci nevolit.
   Welfare = průměr maxima. Reportovat podíl těch, kdo zvolí prevenci.

## Výstupy

`results.json`:
- parametry běhu
- pro každý režim: CE, podíl pojištěných, průměrné premium (z těch, kdo kupují),
  průměrné p pojištěných, value_of_info_pct = (CE - CE_veil)/W*100
- `private_trajectory`: seznam [P, insured_share, mean_p] po krocích
- `by_decile`: pro režimy private/disclosed/disclosed_prevention změna CE
  oproti veil v % W, podle decilů p (10 čísel)
- `value_of_law_pct`: CE_veil - CE_disclosed v % W
- `sweeps`: viz níže

`run.py` udělá:
- default běh + results.json
- grafy do `figures/`:
  1. `01_spirala.png` — private trajektorie: premium a podíl pojištěných vs iterace
     (dva panely). Ukazuje adversosní selekci.
  2. `02_hodnota_informace.png` — sloupcový graf value_of_info_pct pro
     private, disclosed, disclosed_prevention.
  3. `03_decily.png` — změna CE podle decilu rizika pro disclosed vs private.
     Ukáže, kdo získává a kdo ztrácí.
  4. `04_heatmapa.png` — value_of_info_pct pro disclosed jako funkce
     g in [0.5,1,2,3,5] a CV in [0.25,0.5,0.75,1.0,1.5] (heatmap, číslo v buňce).
  5. `05_prevence.png` — value_of_info_pct v režimu disclosed_prevention jako
     funkce účinnosti prevence r in [0,0.25,0.5,0.75,1.0] a ceny c in
     [0,0.0025,0.005,0.01,0.02]. Najít práh, kdy informace začne být prospěšná.
- `sweep` hodnoty také do results.json (matice + osy).

Grafy: české titulky bez diakritiky? Raději anglicky (matplotlib fonty a čeština
někdy zlobí) — popisky anglicky, README vysvětlí česky. Uložit PNG 150 dpi,
rozumná velikost, tight_layout.

## Kontrola správnosti (sanity checks, vytisknout na stdout)

- CE_veil <= W a > W - L.
- V režimu disclosed: průměrné premium >= průměrné p*L (loading kladný).
- Když CV → 0 (k=1e6), value_of_info disclosed ≈ 0 (všichni stejní, není co prozradit).
- Když load=0 a g→0 (neutrální k riziku), value of info → 0.
- Monotónnost: v disclosed vyšší p platí vyšší premium.

## README.md

Napiš README.md: co model je, jak spustit (`python run.py`), co který režim znamená,
odkaz na results.json a figures. Stručně, technicky. Výsledky a interpretaci doplním já.
