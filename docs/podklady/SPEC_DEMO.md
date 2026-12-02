# SPEC_DEMO — prohlížečová kopie modelu pro docs/index.html

Cíl: vytvořit `population.js`, `sim-demo.js` a `test-demo.js` v `docs/podklady/`.
Vše musí fungovat v prohlížeči z `file://` i v Node 24. Žádné externí knihovny.

## population.js

Vygeneruj Pythonem z `cena-informace/sim.py` (neměň ho):

```python
import json, sim
p_base = sim.sample_risks(k=4.0, seed=sim.SEED)
p_tail, mask = sim.sample_tail(k=4.0, seed=sim.SEED)
u = sim.uptake_draws()
```

Zapiš do `docs/podklady/population.js`:

```js
var POP = {"base": [...], "tail": [...], "u": [...]};
if (typeof module !== "undefined") module.exports = POP;
```

Plné float hodnoty (json.dumps default). Velikost nevadí.

## sim-demo.js

UMD: `var SimDemo = (function(){ ... return {compute}; })(); if (typeof module !== "undefined") module.exports = SimDemo;`

Konstanty: W=1, L=0.5, g=2, load=0.1, TOL=1e-12, MAX_STEPS=200.

`compute(pop, opts)` kde opts = {tail: bool, t: number 0..1, r: number 0..1, c: number}.
Default c=0.005. p = tail ? pop.tail : pop.base. tested = pop.u < t.

Vrať:

```js
{
  p_bar,
  regimes: {
    veil: {CE, voi, insured_share, premium},
    private: {CE, voi, insured_share, premium, status},
    disclosed: {CE, voi, insured_share, premium},
    prevention: {CE, voi, insured_share, premium, prevention_share}
  },
  referendum: {
    private: {ex_ante_prefer_veil, ex_post_share_regime},
    disclosed: {...},
    prevention: {...}
  }
}
```

`voi` = (CE - CE_veil) * 100 (W=1), tedy procentní body bohatství.

### Společné funkce

u(x) = x^(1-g)/(1-g) (g=2). eu_uninsured(p) = (1-p)u(W) + p u(W-L).
buys(P, p) = u(W-P) >= eu_uninsured(p) - TOL.
CE z průměrného u: ((1-g)*mean_u)^(1/(1-g)).

### veil

p_eff = mean(p); P = (1+load)*p_eff*L. Pokud buys(P, p_eff), všichni pojištěni
(u = u(W-P)), jinak nikdo (u = eu_uninsured(p)). Premium průměr přes pojištěné.

### private (odpovídá run_private_uptake)

info_i = tested_i ? p_i : p_eff. Iterace od P=(1+load)*p_eff*L:
mask_i = buys(P, info_i); mean_p = mean(p[mask]); P_new=(1+load)*mean_p*L.
Stop |P_new-P|<TOL, max 200. Když mask prázdná: status no_buyers, premium NaN,
insured_share 0, u = eu_uninsured(p). Jinak na konci insured = buys(P, info),
u = insured ? u(W-P) : eu_uninsured(p).

### disclosed (odpovídá run_disclosed_uptake)

P_i = (1+load)*p_i*L pro testované; P_u = (1+load)*mean(p[untested])*L pro
netestované (když untested prázdné, P_u = 0). Testovaní kupují podle buys(P_i,p_i).
Netestovaní kupují, pokud u(W-P_u) >= eu_uninsured(p_eff)-TOL.
Realizované u: pojištěný u(W-premium), nepojištěný eu_uninsured(p_i) (skutečné p).

### prevention

Testovaní vybírají maximum ze 4 variant (rozhodnutí podle p_i):
0: pojištěn bez prevence, P0=(1+load)p_i L, u=u(W-P0)
1: nepojištěn bez prevence, u=eu_uninsured(p_i)
2: pojištěn s prevencí, P1=(1+load)p_i(1-r)L, u=u(W-c-P1) (jen pokud W-c-P1>0)
3: nepojištěn s prevencí, u=(1-p_i(1-r))u(W-c)+p_i(1-r)u(W-c-L) (jen pokud W-c-L>0)
Realizované u = rozhodovací u (testovaný zná p). U varianty 2 premium=P1,
prevence=true; u varianty 3 prevence=true.

Netestovaní: 2 varianty podle p_eff, cena P_u jako v disclosed, prevence se
jim nenabízí. Realizované u: pojištěný u(W-P_u), nepojištěný eu_uninsured(p_i).

`prevention_share` = podíl s prevencí.

### referendum

Pro private/disclosed/prevention porovnej realized u_i s veil u_i:
score = 1 pokud diff > TOL, 0 pokud diff < -TOL, jinak 0.5. Podíl = mean(score).
ex_ante_prefer_veil = CE_veil > CE_regime.

## test-demo.js

Node skript:

```js
const POP = require('./population.js');
const SimDemo = require('./sim-demo.js');
const expected = require('../results.json'); // z docs/podklady do cena-informace? NE
```

Pozor na cesty: test běží v `docs/podklady`, ale `results.json` je v
`cena-informace/results.json`. Použij `path.join(__dirname, '../../cena-informace/results.json')`.

Testy (tolerance 1e-9 na VOI a insured_share, 1e-9 na CE):
1. default tail=false, t=1, r=0.5, c=0.005: porovnej všechny 4 režimy
   s results.json `regimes` (veil, private, disclosed, disclosed_prevention).
   Pozor: v results.json je `disclosed_prevention` náš `prevention`.
2. tail=true, t=1, r=0.5: porovnej s results.json `tail_scenario.regimes`.
3. tail=false, t=0.5 a t=0.75: private a disclosed porovnej s
   results.json `uptake_sweep.private` a `uptake_sweep.disclosed_uptake`
   (najdi řádek s t). Porovnej VOI a insured_share.
4. tail=true, t=0.5: private porovnej s `uptake_sweep_tail.rows` (t=0.5).
5. Referendum default t=1: porovnej s results.json `referendum`.
6. t=0: private i disclosed musí mít VOI≈0 a insured_share=1 (tolerance 1e-9).

Vypiš každý test PASS/FAIL s maximální odchylkou. Exit code 1 při selhání.

Spusť `node test-demo.js`. Oprav sim-demo.js, dokud vše neprojde.
Ve finální zprávě uveď výsledky testů a velikost population.js.
