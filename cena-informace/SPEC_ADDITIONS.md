# Dodatek k SPEC — druhé kolo (implementovat až po dokončení základu)

## A. Analytický benchmark (validace)

Pro režim `disclosed` při plném pojištění a malých rizicích platí přibližně
(odvození: ex ante EU = E[u(W-(1+load)pL)], Taylorův rozvoj kolem p̄):

    value_of_info_pct ≈ -100 * (g/2) * (1+load)^2 * L^2 * Var(p) / W

Spočítej tuto aproximaci pro default parametry a pro každý bod heatmapy 04 a
vytiskni poměr simulace/aproximace. Pro malá rizika a g<=2 by měl být řádově 1
(0.5–2.0). U velkých rizik/g se odchylka očekává. Ulož do results.json jako
`analytic_benchmark`: {approximation_pct, simulated_pct, ratio}.

## B. Kvalita testu (režim `disclosed_noisy`)

Test vysvětlí jen část rizika. Posteriorní (a pojišťovnou použité) riziko:

    p_hat = p_bar * (1 + rho*(p/p_bar - 1))

rho=0 → všichni mají p_bar (žádná informace), rho=1 → dokonalý test (= disclosed).
Premium = (1+load)*p_hat*L. Rozhodnutí o koupi i prevence podle p_hat (jedinec zná
jen svůj posterior). Realizovaný blahobyt se počítá podle skutečného p.
Pro rho=0 musí být value_of_info ≈ 0 (sanity check).

Sweep rho in [0, 0.25, 0.5, 0.75, 1.0] → results.json `test_quality` a graf
`06_kvalita_testu.png`: value_of_info_pct vs rho (ainsured share druhá osa, pokud
se mění).

## C. Referendum (politická ekonomie)

Pro režimy private, disclosed, disclosed_prevention spočítej:
- `ex_ante_prefer_veil`: True, pokud CE_veil > CE_regime (ex ante jsou všichni
  identičtí, takže jde o jednomyslnou volbu; True/False).
- `ex_post_share_prefer_regime`: podíl typů, pro které je jejich ex post užitek
  v režimu vyšší než v režimu veil. U private použij rovnovážné premium a jejich
  rozhodnutí; u disclosed individuální premium; u prevention výsledek po volbě
  prevence. Při rovnosti počítej 0.5.
- `ex_post_share_prefer_veil` = 1 - výše.

Ulož do results.json `referendum`. Graf `07_referendum.png`: sloupcový graf podílu
hlasů pro režim vs veil ex post, vodorovná čára 50 %, v titulku uveď ex ante volbu.

## D. Vysoce penetrantní ocas (realističtější genetika)

Parametry `tail_q=0.01`, `tail_p=0.9`. S pravděpodobností tail_q má jedinec
p=tail_p, jinak gamma s průměrem (p_bar - tail_q*tail_p)/(1-tail_q), aby celkový
průměr zůstal p_bar. (Pokud by výraz byl <=0, scénář přeskoč s varováním.)

Spusť všechny režimy + referendum pro tento scénář. Ulož do results.json jako
`tail_scenario` (stejná struktura jako hlavní výsledky). Graf `08_tail.png`:
value_of_info pro režimy v tail scénáři + podíl pojištěných. Zvlášť vypiš, kolik
procent lidí s p=tail_p zůstane v režimu disclosed nepojištěných a jaké je jejich
průměrné premium (pokud kupují).

## E. Drobnosti

- Comunitní premium počítej z efektivního průměru p po oříznutí/clipu, ne z
  nominálního p_bar (kvůli konzistenci u velkého CV).
- results.json musí být JSON serializovatelný (numpy typy převeď na float/int/list).
- README.md doplň o nové výstupy a o větu, že model je stilizovaný a nepredikuje
  skutečný trh.

## F. Závislost na cestě v režimu private

Spusť iteraci režimu private ze tří startovních cen: 0.5×, 1× a 3× comunitní
premium. Ulož koncové výsledky (premium, podíl pojištěných, CE, value_of_info)
do results.json `private_path_dependence`. Pokud se koncové stavy liší,
existuje více rovnováh a historie rozhoduje — to je samo o sobě výsledek.
Graf není nutný, stačí čísla a jedna věta v README.
