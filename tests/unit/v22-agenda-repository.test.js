const test=require('node:test');
const assert=require('node:assert/strict');
const {createAgendaRepository,AgendaRepositoryError}=require('../../src/data/agenda-repository.js');
const {KINDS}=require('../../src/data/read-errors.js');
const {readAgendaWithCompatibility}=require('../../src/data/agenda-read-policy.js');
const A1='10000000-0000-4000-8000-000000000001',A2='10000000-0000-4000-8000-000000000002',S1='50000000-0000-4000-8000-000000000001',R1='51000000-0000-4000-8000-000000000001';
function fakeSupabase(seed,{throwNetwork=false,errorByTable={},delay=null}={}){
  let calls=0,session={user:{id:'user-a'},access_token:'token-a'},listeners=[];
  const auth={async getSession(){return {data:{session},error:null}},onAuthStateChange(fn){listeners.push(fn);return {data:{subscription:{unsubscribe(){listeners=listeners.filter(x=>x!==fn)}}}}}};
  function setSession(next){session=next;for(const fn of listeners)fn(next?'SIGNED_IN':'SIGNED_OUT',next)}
  function from(table){calls++;const filters=[];const b={select(){return b},eq(k,v){filters.push([k,v]);return b},order(){return b},maybeSingle(){return exec(true)},then(resolve,reject){return exec(false).then(resolve,reject)}};async function exec(single){if(delay)await delay();if(throwNetwork)throw new TypeError('Failed to fetch');const error=errorByTable[table]||null;if(error)return {data:null,error};const rows=(seed[table]||[]).filter(row=>filters.every(([k,v])=>row[k]===v));return {data:single?(rows[0]||null):rows,error:null}}return b}
  return {client:{from,auth},calls:()=>calls,setSession};
}
function seed(){return {athlete_schedule:[{id:S1,athlete_id:A1,coach_id:'coach',weekday:1,workout_day_name:'Día QA A',start_time:'09:00:00',active:true},{id:'50000000-0000-4000-8000-000000000002',athlete_id:A2,coach_id:'coach',weekday:3,workout_day_name:'Día QA B',start_time:'18:00:00',active:true}],athlete_reminders:[{id:R1,athlete_id:A1,coach_id:'coach',title:'QA weekly',schedule_type:'weekly',reminder_date:null,weekday:1,remind_time:'08:00:00',active:true}]}}
test('cache belongs to authenticated identity and preserves historical values',async()=>{const f=fakeSupabase(seed()),repo=createAgendaRepository({supabase:f.client,clock:()=>1000});const a=await repo.listForAthlete(A1);assert.equal(a.ownerUserId,'user-a');assert.equal(a.schedule[0].start_time,'09:00:00');const before=f.calls();await repo.listForAthlete(A1);assert.equal(f.calls(),before);f.setSession({user:{id:'user-b'},access_token:'token-b'});const b=await repo.listForAthlete(A1);assert.equal(b.ownerUserId,'user-b');assert.ok(f.calls()>before)});
test('same-owner inflight reads are coalesced',async()=>{const f=fakeSupabase(seed()),repo=createAgendaRepository({supabase:f.client,clock:()=>1000});const [a,b]=await Promise.all([repo.listForAthlete(A1),repo.listForAthlete(A1)]);assert.equal(a,b);assert.equal(f.calls(),2)});
test('old-session pending result cannot repopulate cache',async()=>{let release,blocked=true;const gate=new Promise(r=>release=r);const f=fakeSupabase(seed(),{delay:async()=>{if(blocked){blocked=false;await gate}}}),repo=createAgendaRepository({supabase:f.client,clock:()=>1000});const old=repo.listForAthlete(A1);await new Promise(r=>setImmediate(r));f.setSession({user:{id:'user-b'},access_token:'token-b'});release();await assert.rejects(old,e=>e instanceof AgendaRepositoryError&&e.kind===KINDS.SESSION_CANCELLED);const fresh=await repo.listForAthlete(A1);assert.equal(fresh.ownerUserId,'user-b')});
test('getById never reuses another identity cache',async()=>{const f=fakeSupabase(seed()),repo=createAgendaRepository({supabase:f.client,clock:()=>1000});await repo.listForAthlete(A1);const before=f.calls();assert.equal((await repo.getById(S1)).ownerUserId,'user-a');assert.equal(f.calls(),before);f.setSession({user:{id:'user-b'},access_token:'token-b'});assert.equal((await repo.getById(S1)).ownerUserId,'user-b');assert.ok(f.calls()>before)});
test('explicit clear invalidates modified athlete cache',async()=>{const f=fakeSupabase(seed()),repo=createAgendaRepository({supabase:f.client,clock:()=>1000});await repo.listForAthlete(A1);const before=f.calls();repo.clear(A1);await repo.listForAthlete(A1);assert.ok(f.calls()>before)});
test('network/permission errors never become empty data',async()=>{const n=fakeSupabase(seed(),{throwNetwork:true});await assert.rejects(()=>createAgendaRepository({supabase:n.client}).listForAthlete(A1),e=>e.kind===KINDS.NETWORK);const d=fakeSupabase(seed(),{errorByTable:{athlete_schedule:{code:'42501',message:'permission denied'}}});await assert.rejects(()=>createAgendaRepository({supabase:d.client}).listForAthlete(A1),e=>e.kind===KINDS.AUTHORIZATION)});
test('canonical empty/denied never falls back to legacy',async()=>{let legacy=0;const r=await readAgendaWithCompatibility({enabled:true,canonicalRead:async()=>({source:'agenda-repository-v22',schedule:[],reminders:[]}),legacyRead:async()=>{legacy++;return {source:'legacy'}}});assert.equal(r.source,'agenda-repository-v22');await assert.rejects(()=>readAgendaWithCompatibility({enabled:true,canonicalRead:async()=>{throw new AgendaRepositoryError(KINDS.AUTHORIZATION,'listForAthlete',{message:'denied'})},legacyRead:async()=>{legacy++;return {source:'legacy'}}}),e=>e.kind===KINDS.AUTHORIZATION);assert.equal(legacy,0)});
test('legacy path only when flag disabled',async()=>{let canonical=0;const r=await readAgendaWithCompatibility({enabled:false,canonicalRead:async()=>{canonical++;return {}},legacyRead:async()=>({source:'legacy-v312'})});assert.equal(r.source,'legacy-v312');assert.equal(canonical,0)});

test('Supabase errors without HTTP status retain their cause', async () => {
  for (const [error, kind] of [
    [{code:'42703', message:'column does not exist'}, KINDS.QUERY],
    [{code:'23505', message:'duplicate key'}, KINDS.INTEGRITY],
    [{status:0, message:'request interrupted'}, KINDS.NETWORK],
  ]) {
    const {client} = fakeSupabase(seed(), {errorByTable:{athlete_schedule:error}});
    await assert.rejects(createAgendaRepository({supabase:client}).listForAthlete(A1),
      reason => reason.kind === kind);
  }
});
