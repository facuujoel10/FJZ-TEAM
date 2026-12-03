const test=require('node:test');const assert=require('node:assert/strict');const mod=require('../../src/modules/tracking/progress-checkins-premium.js');
test('V22 4B neutral progress and missing values',()=>{assert.equal(mod.VERSION,'22.4B');assert.equal(mod.neutralDelta(70,72,'kg'),'+2.0 kg');assert.equal(mod.neutralDelta(72,70,'kg'),'-2.0 kg');assert.equal(mod.measurementValue({weight_kg:null},'weight_kg'),null);assert.equal(mod.measurementValue({weight_kg:0},'weight_kg'),0)});
test('Check-in weight accepts comma and dot decimals without rounding',()=>{assert.equal(mod.decimalEntryValue('79,700'),79.7);assert.equal(mod.decimalEntryValue('79.700'),79.7);assert.equal(mod.decimalEntryValue('80,25'),80.25);assert.equal(mod.decimalEntryValue(''),null);assert.equal(mod.normalizeDecimalEntry('79,700'),'79.700');assert.equal(mod.normalizeDecimalEntry('79.7.00'),'79.700')});
test('V22 4B review state uses persisted timestamps',()=>{assert.equal(mod.reviewState(null),'none');assert.equal(mod.reviewState({submitted_at:'2026-11-15T10:00:00Z',reviewed_at:null}),'pending');assert.equal(mod.reviewState({submitted_at:'2026-11-15T10:00:00Z',reviewed_at:'2026-11-15T09:00:00Z'}),'pending');assert.equal(mod.reviewState({submitted_at:'2026-11-15T10:00:00Z',reviewed_at:'2026-11-15T11:00:00Z'}),'reviewed')});
test('V22 4B preserves existing independent check-in scales',()=>{const keys=mod.CHECKS.map(x=>x[1]);assert.deepEqual(keys,['sleep_quality','recovery_level','hunger_level','stress_level','energy_level','mood_level','motivation_level','adherence_level']);assert.equal(keys.includes('score'),false);assert.equal(keys.includes('difficulty'),false)});
test('V22 4B markup is structurally new and accepts decimal check-in weights',()=>{const p=mod.progressView(false),c=mod.checkinsView(false);assert.match(p,/PROGRESO FÍSICO/);assert.match(p,/Tu evolución, sin ruido/);assert.match(p,/FOTOGRAFÍAS/);assert.match(c,/Estado físico/);assert.match(c,/Sensaciones/);assert.match(c,/Adherencia y evolución/);assert.match(c,/Comentarios/);assert.match(c,/id="ciWeight"[^>]*inputmode="decimal" type="text"/);assert.doesNotMatch(c,/readiness|score global|promedio general/i)});
test('Last weight and variation skip later measurements without weight',t=>{
  const original=globalThis.__fjzProgressCheckinsContextV22; t.after(()=>{if(original)globalThis.__fjzProgressCheckinsContextV22=original;else delete globalThis.__fjzProgressCheckinsContextV22});
  globalThis.__fjzProgressCheckinsContextV22=()=>({tracking:{measurements:[
    {measured_on:'2026-11-23',weight_kg:70},
    {measured_on:'2026-11-24',weight_kg:71},
    {measured_on:'2026-11-25',waist_cm:80}
  ]}});
  const html=mod.progressView(false);
  assert.match(html,/Último peso<\/small><strong>71 <i>kg/);
  assert.match(html,/\+1\.0 kg/);
});

test('Extra progress photos remain visible and expired links are renewed',async t=>{
  const host={innerHTML:'',querySelector:()=>null,querySelectorAll:()=>[]};
  const grid={...host};
  const photo={pose:'other',id:'test-other',storage_path:'test/other.png',taken_on:'2026-11-29'};
  let requests=0,now=1000;
  t.mock.method(Date,'now',()=>now);
  for(const [name,value] of Object.entries({
    document:{getElementById:id=>id==='studentSubBody'?host:grid},
    __fjzProgressCheckinsContextV22:()=>({userId:'test-gallery',tracking:{photos:[photo]}}),
    __fjzProgressCheckinsActionsV22:{signedPhoto:async()=>'/signed/'+(++requests)}
  })){
    const previous=Object.getOwnPropertyDescriptor(globalThis,name);
    Object.defineProperty(globalThis,name,{value,configurable:true});
    t.after(()=>previous?Object.defineProperty(globalThis,name,previous):delete globalThis[name]);
  }
  async function render(){
    await mod.renderStudent();
    await new Promise(resolve=>setImmediate(resolve));
  }
  await render();
  assert.match(grid.innerHTML,/alt="Otra"/);
  assert.match(grid.innerHTML,/1 foto</);
  assert.match(grid.innerHTML,/src="\/signed\/1"/);
  await render();
  assert.equal(requests,1);
  now+=60*60*1000;
  await render();
  assert.match(grid.innerHTML,/src="\/signed\/2"/);
});
