const fs = require('fs');
const path = require('path');
const POP = require('./population.js');
const SimDemo = require('./sim-demo.js');
const localResults = path.join(__dirname, 'results.json');
const fallbackResults = path.join(__dirname, '../../cena-informace/results.json');
const expected = JSON.parse(fs.readFileSync(fs.existsSync(localResults) ? localResults : fallbackResults, 'utf8'));

const TOL = 1e-9;
let failures = 0;

function runTest(name, build) {
  const items = [];
  build(items);
  let maxDiff = 0, ok = true;
  for (const it of items) {
    const d = Math.abs(it.got - it.exp);
    if (Number.isNaN(d)) { ok = false; maxDiff = Infinity; continue; }
    if (d > it.tol) ok = false;
    maxDiff = Math.max(maxDiff, d);
  }
  if (!ok) failures++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  max|diff| = ${maxDiff.toExponential(3)}  (${items.length} porovnání)`);
  if (!ok) {
    for (const it of items) {
      if (!(Math.abs(it.got - it.exp) <= it.tol)) console.log(`      ${it.label}: got ${it.got}, exp ${it.exp}`);
    }
  }
}

const item = (items, label, got, exp, tol = TOL) => items.push({ label, got, exp, tol });

runTest('1. default (tail=false, t=1, r=0.5, c=0.005): 4 režimy vs regimes', (items) => {
  const out = SimDemo.compute(POP, { tail: false, t: 1, r: 0.5, c: 0.005 });
  const pairs = [['veil', 'veil'], ['private', 'private'], ['disclosed', 'disclosed'], ['prevention', 'disclosed_prevention']];
  for (const [ours, theirs] of pairs) {
    const e = expected.regimes[theirs], g = out.regimes[ours];
    item(items, `${theirs} CE`, g.CE, e.CE);
    item(items, `${theirs} VOI`, g.voi, e.value_of_info_pct);
    item(items, `${theirs} insured_share`, g.insured_share, e.insured_share);
  }
  const pe = expected.regimes.disclosed_prevention;
  item(items, 'disclosed_prevention prevention_share', out.regimes.prevention.prevention_share, pe.prevention_share);
});

runTest('2. tail=true, t=1, r=0.5: regimes vs tail_scenario.regimes', (items) => {
  const out = SimDemo.compute(POP, { tail: true, t: 1, r: 0.5 });
  const tr = expected.tail_scenario.regimes;
  if (Math.abs(out.regimes.veil.CE - tr.veil.CE) > TOL) {
    console.log('DEBUG regimes:', JSON.stringify(out.regimes));
    console.log('DEBUG meta:', JSON.stringify(out.meta));
    console.log('DEBUG p_bar:', out.p_bar);
    console.log('DEBUG pop tail mean:', POP.tail.reduce((a, b) => a + b, 0) / POP.tail.length);
    console.log('DEBUG pop base mean:', POP.base.reduce((a, b) => a + b, 0) / POP.base.length);
  }
  const pairs = [['veil', 'veil'], ['private', 'private'], ['disclosed', 'disclosed'], ['prevention', 'disclosed_prevention']];
  for (const [ours, theirs] of pairs) {
    const e = tr[theirs], g = out.regimes[ours];
    item(items, `tail ${theirs} CE`, g.CE, e.CE);
    item(items, `tail ${theirs} VOI`, g.voi, e.value_of_info_pct);
    item(items, `tail ${theirs} insured_share`, g.insured_share, e.insured_share);
  }
});

runTest('3. tail=false, t=0.5 a t=0.75: private + disclosed vs uptake_sweep', (items) => {
  for (const t of [0.5, 0.75]) {
    const out = SimDemo.compute(POP, { tail: false, t, r: 0.5, c: 0.005 });
    const rp = expected.uptake_sweep.private.find((r) => Math.abs(r.t - t) < 1e-12);
    const rd = expected.uptake_sweep.disclosed_uptake.find((r) => Math.abs(r.t - t) < 1e-12);
    item(items, `t=${t} private VOI`, out.regimes.private.voi, rp.value_of_info_pct);
    item(items, `t=${t} private insured_share`, out.regimes.private.insured_share, rp.insured_share);
    item(items, `t=${t} disclosed VOI`, out.regimes.disclosed.voi, rd.value_of_info_pct);
    item(items, `t=${t} disclosed insured_share`, out.regimes.disclosed.insured_share, rd.insured_share);
  }
});

runTest('4. tail=true, t=0.5: private vs uptake_sweep_tail.rows', (items) => {
  const out = SimDemo.compute(POP, { tail: true, t: 0.5, r: 0.5, c: 0.005 });
  const row = expected.uptake_sweep_tail.rows.find((r) => Math.abs(r.t - 0.5) < 1e-12);
  item(items, 'tail t=0.5 private VOI', out.regimes.private.voi, row.VOI);
  item(items, 'tail t=0.5 private insured_share', out.regimes.private.insured_share, row.insured_share);
});

runTest('5. referendum (default t=1) vs results.referendum', (items) => {
  const out = SimDemo.compute(POP, { tail: false, t: 1, r: 0.5, c: 0.005 });
  const pairs = [['private', 'private'], ['disclosed', 'disclosed'], ['prevention', 'disclosed_prevention']];
  for (const [ours, theirs] of pairs) {
    const e = expected.referendum[theirs], g = out.referendum[ours];
    item(items, `${theirs} ex_post_share_regime`, g.ex_post_share_regime, e.ex_post_share_prefer_regime);
    item(items, `${theirs} ex_ante_prefer_veil`, g.ex_ante_prefer_veil ? 1 : 0, e.ex_ante_prefer_veil ? 1 : 0, 0);
  }
});

runTest('6. t=0: private i disclosed VOI≈0 a insured_share=1', (items) => {
  const out = SimDemo.compute(POP, { tail: false, t: 0, r: 0.5, c: 0.005 });
  item(items, 't=0 private VOI', out.regimes.private.voi, 0);
  item(items, 't=0 private insured_share', out.regimes.private.insured_share, 1);
  item(items, 't=0 disclosed VOI', out.regimes.disclosed.voi, 0);
  item(items, 't=0 disclosed insured_share', out.regimes.disclosed.insured_share, 1);
});

console.log(failures === 0 ? '\nVŠECHNY TESTY PROŠLY' : `\nSELHALO testů: ${failures}`);
process.exitCode = failures === 0 ? 0 : 1;
