# Dodatek G — penetrace testování (podíl tested = t)

Cíl: ukázat, že adversosní výběr i dopad disclosure závisí na tom, kolik lidí test
skutečně zná. Reálná moratoria mohou fungovat právě proto, že testovaných je málo.

## Model

Náhodný podíl `t` populace je testován (rng s jiným seedem než pro p, aby se
nepletl výběr; např. seed+1). Testovaní znají své p. Netestovaní znají jen
populační průměr p_eff (a pojišťovna o nich ví jen to, že jsou netestovaní).

### private_uptake(t)
- Testovaní se rozhodují podle p_i, netestovaní podle p_eff.
- Pojišťovna nerozlišuje, jedna comunitní cena pro všechny.
- Iterace jako private: P_{t+1} = (1+load) * mean(p skutečné | kupující) * L.
  Pozor: mean p kupujících se počítá ze SKUTEČNých p, protože pojišťovna nese
  skutečné škody. Kupující maska se určí z rozhodnutí podle dostupné informace.
- Pro t=0 musí výsledek být veil (VOI≈0, všichni kupují). Pro t=1 musí být
  shodný s private (VOI, insured share, premium).
- Výstup: CE, VOI, insured_share (celkem i zvlášť tested/untested), premium,
  status, počet iterací.

### disclosed_uptake(t)
- Testovaní: premium P_i = (1+load)*p_i*L, rozhodnutí podle p_i.
- Netestovaní: premium P_u = (1+load)*p_eff*L (případně průměr p netestovaných,
  pokud se liší; použij jejich skutečný průměr pro férovost), rozhodnutí podle
  p_eff (jejich nejlepší odhad). Pojišťovna ví, kdo je testovaný.
- Realizovaný užitek: pojištěný u(W-P), nepojištěný EU_bez(skutečné p).
- Pro t=0 = veil, pro t=1 = disclosed.

## Sweep a výstupy

t in [0, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0].
Do results.json `uptake_sweep`: pro každé t a oba režimy CE, VOI, insured_share,
insured_share_tested, insured_share_untested, premium, status.
Graf `09_uptake.png`: dva panely — VOI vs t (private, disclosed) a insured share
vs t (private; disclosed jen pokud se mění). Svislá čára u t=0.05/0.1, pokud
existuje práh kolapsu private.

Sanity checks: t=0 private VOI≈0 a insured=1; t=1 private VOI a insured_share
shodné s baseline private (tolerance 1e-9); t=1 disclosed VOI shodné s baseline
disclosed (tolerance 1e-9); t=0 disclosed = veil.

README doplň krátkou sekcí. Nic neměň na stávajících výsledcích a režimech.
