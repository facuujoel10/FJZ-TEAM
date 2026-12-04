(function(root,factory){
  const api=factory();
  if(typeof module==='object'&&module.exports)module.exports=api;
  if(root)root.TeamFJZIntelligentTraining=api;
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  const VERSION='22.2C';
  const REST_KEY='team_fjz_v22_rest_timer:';
  const confirmedIds=new Set();
  let timer=null;
  let audio;
  function soundEnabled(){try{return storage()?.getItem('fjz-rest-sound')==='on'}catch{return false}}
  function unlockAudio(){
    try{
      const Context=globalThis.AudioContext||globalThis.webkitAudioContext;
      if(!Context)return Promise.resolve(false);
      audio ||= new Context();
      if(audio.state==='running')return Promise.resolve(true);
      return Promise.resolve(audio.resume()).then(()=>audio.state==='running').catch(()=>false);
    }catch{return Promise.resolve(false)}
  }
  function playBell(){
    if(!soundEnabled())return false;
    const play=()=>{
      if(!soundEnabled()||audio?.state!=='running')return false;
      const notes=[{hz:880,at:0,duration:.18},{hz:1174.66,at:.16,duration:.28}];
      for(const note of notes){
        const tone=audio.createOscillator(),gain=audio.createGain(),start=audio.currentTime+note.at,end=start+note.duration;
        tone.type='sine';tone.frequency.setValueAtTime(note.hz,start);
        gain.gain.setValueAtTime(.0001,start);gain.gain.exponentialRampToValueAtTime(.12,start+.018);gain.gain.exponentialRampToValueAtTime(.0001,end);
        tone.connect(gain);gain.connect(audio.destination);tone.start(start);tone.stop(end+.01);
      }
      try{globalThis.navigator?.vibrate?.(80)}catch(_e){}
      return true;
    };
    if(audio?.state==='running')return play();
    unlockAudio().then(play);
    return true;
  }
  let tickHandle=null;

  function text(v){return String(v??'').trim()}
  function num(v){const raw=text(v).replace(',','.');if(!raw)return null;const n=Number(raw);return Number.isFinite(n)?n:null}
  function clone(v){try{return JSON.parse(JSON.stringify(v))}catch(_e){return v}}
  function hasDOM(){return typeof document!=='undefined'&&!!document.querySelector}
  function now(){return Date.now()}
  function sessionKey(sessionId){return REST_KEY+text(sessionId)}
  function storage(){
    try{return typeof localStorage!=='undefined'?localStorage:null}catch(_e){return null}
  }
  function saveTimer(){
    const s=storage(); if(!s||!timer?.sessionId)return;
    try{s.setItem(sessionKey(timer.sessionId),JSON.stringify(timer))}catch(_e){}
  }
  function clearStored(sessionId){
    const s=storage(); if(!s)return;
    try{s.removeItem(sessionKey(sessionId))}catch(_e){}
  }
  function normalizeTimer(raw){
    if(!raw||!text(raw.sessionId)||!Number.isFinite(Number(raw.durationMs)))return null;
    const out={
      sessionId:text(raw.sessionId),exerciseUid:text(raw.exerciseUid),
      durationMs:Math.max(1000,Number(raw.durationMs)),
      state:['running','paused','finished'].includes(raw.state)?raw.state:'paused',
      targetAt:Number(raw.targetAt)||null,
      remainingMs:Math.max(0,Number(raw.remainingMs)||0),
      source:raw.source==='coach'?'coach':'personal',
      startedAt:Number(raw.startedAt)||null
    };
    if(out.state==='running'&&out.targetAt){
      out.remainingMs=Math.max(0,out.targetAt-now());
      if(out.remainingMs===0)out.state='finished';
    }
    return out;
  }
  function timerSnapshot(at=now()){
    if(!timer)return null;
    const out={...timer};
    if(out.state==='running'&&out.targetAt){
      out.remainingMs=Math.max(0,out.targetAt-at);
      if(out.remainingMs===0)out.state='finished';
    }
    return Object.freeze(out);
  }
  function restoreTimer(sessionId){
    const sid=text(sessionId);
    if(timer?.sessionId===sid)return timerSnapshot();
    if(timer&&timer.sessionId!==sid){timer=null;syncTicker()}
    const s=storage(); if(!s||!sid)return null;
    try{
      const raw=JSON.parse(s.getItem(sessionKey(sid))||'null');
      timer=normalizeTimer(raw);
      if(timer?.state==='finished')saveTimer();
      syncTicker();
      return timerSnapshot();
    }catch(_e){timer=null;syncTicker();return null}
  }
  function startRest({sessionId,exerciseUid,durationSeconds,source='personal'}={}){
    const sid=text(sessionId),uid=text(exerciseUid),seconds=Math.round(Number(durationSeconds));
    if(!sid||!uid||!Number.isFinite(seconds)||seconds<1)return null;
    if(soundEnabled())unlockAudio();
    timer={sessionId:sid,exerciseUid:uid,durationMs:seconds*1000,state:'running',targetAt:now()+seconds*1000,remainingMs:seconds*1000,source:source==='coach'?'coach':'personal',startedAt:now()};
    saveTimer();
    try{globalThis.__fjzPersistWorkoutDraftV145?.()}catch(_e){}
    if(typeof queueMicrotask==='function')queueMicrotask(()=>{try{globalThis.TeamFJZVisualRedesign?.hideWorkoutGlobalNav?.(document.getElementById('view'))}catch(_e){};renderTimer()});
    syncTicker();renderTimer();
    return timerSnapshot();
  }
  function pauseRest(){
    if(!timer||timer.state!=='running')return timerSnapshot();
    timer.remainingMs=Math.max(0,(timer.targetAt||now())-now());
    timer.targetAt=null;timer.state=timer.remainingMs?'paused':'finished';
    saveTimer();syncTicker();renderTimer();return timerSnapshot();
  }
  function resumeRest(){
    if(!timer||timer.state!=='paused'||timer.remainingMs<=0)return timerSnapshot();
    timer.state='running';timer.targetAt=now()+timer.remainingMs;
    saveTimer();syncTicker();renderTimer();return timerSnapshot();
  }
  function resetRest(){
    if(!timer)return null;
    timer.state='paused';timer.targetAt=null;timer.remainingMs=timer.durationMs;
    saveTimer();syncTicker();renderTimer();return timerSnapshot();
  }
  function skipRest(){
    if(!timer)return null;
    const sid=timer.sessionId;timer=null;clearStored(sid);syncTicker();renderTimer();return null;
  }
  function advance(at=now()){
    if(!timer||timer.state!=='running')return timerSnapshot(at);
    timer.remainingMs=Math.max(0,(timer.targetAt||at)-at);
    if(timer.remainingMs<=0){timer.remainingMs=0;timer.state='finished';timer.targetAt=null;saveTimer();syncTicker();playBell()}
    return timerSnapshot(at);
  }
  function scheduleTick(){
    if(typeof setTimeout!=='function'||timer?.state!=='running')return;
    tickHandle=setTimeout(()=>{
      tickHandle=null;
      renderTimer(true);
      if(timer?.state==='running')scheduleTick();
    },1000);
  }
  function syncTicker(){
    if(tickHandle){clearTimeout(tickHandle);tickHandle=null}
    if(timer?.state==='running')scheduleTick();
  }
  function timerCount(){return tickHandle?1:0}

  function modeOf(result){
    const raw=text(result?.loadMode||result?.weightMode||result?.mode||result?.resistanceMode||result?.exerciseMode).toLowerCase();
    if(/assist/.test(raw)||result?.assisted===true||result?.isAssisted===true)return 'assisted';
    const added=/lastre|weighted|bodyweight[-_ ]?added|added[-_ ]?bodyweight|weighted[-_ ]?body/.test(raw)||result?.weightedBodyweight===true;
    if(/body|corporal/.test(raw)||result?.bodyweight===true||result?.isBodyweight===true)return added?'bodyweight-added':'bodyweight';
    if(added)return 'bodyweight-added';
    return 'external';
  }
  function comparableMode(a,b){return modeOf(a)===modeOf(b)}
  function validSet(set,index,result){
    if(!Array.isArray(set))return null;
    const mode=modeOf(result),rawLoad=text(set[0]);
    const load=mode==='bodyweight'&&!rawLoad?0:num(set[0]),reps=num(set[1]),rir=num(set[2]);
    if(load===null||reps===null||reps<=0||load<0)return null;
    if(mode==='bodyweight-added'&&load<=0)return null;
    const kinds=result?.setKinds||result?.setTypes||[];
    const kind=text(kinds[index]||'work').toLowerCase();
    if(/warm|calent/.test(kind))return null;
    if(/drop|rest.?pause|intens/.test(kind))return null;
    if(set?.completed===false||set?.isComplete===false)return null;
    return {load,reps,rir:rir===null?null:rir,index,kind};
  }
  function workSets(result){
    return (Array.isArray(result?.sets)?result.sets:[]).map((s,i)=>validSet(s,i,result)).filter(Boolean);
  }
  function bestLoad(result){
    const sets=workSets(result),mode=modeOf(result);
    if(mode==='assisted')return sets.sort((a,b)=>a.load-b.load||b.reps-a.reps)[0]||null;
    if(mode==='bodyweight')return sets.sort((a,b)=>b.reps-a.reps||a.rir-b.rir)[0]||null;
    return sets.sort((a,b)=>b.load-a.load||b.reps-a.reps)[0]||null;
  }
  function bestRepsAtLoad(result,load){
    return workSets(result).filter(x=>x.load===load).sort((a,b)=>b.reps-a.reps)[0]||null;
  }
  function sessionConfirmed(session,confirmedSessionId=null){
    const id=text(session?.id);
    if(!id)return false;
    if(id===text(confirmedSessionId)||confirmedIds.has(id))return true;
    if(session?.cloudConfirmed===true)return true;
    if(text(session?.source_session_id)||text(session?.sourceSessionId))return true;
    return false;
  }
  function markSessionConfirmed(sessionId){if(text(sessionId))confirmedIds.add(text(sessionId));return text(sessionId)||null}
  function exerciseIdentity(name){
    return text(name).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('es-AR').replace(/[^a-z0-9]+/g,' ').trim();
  }
  function resultName(result){return text(result?.exerciseName||result?.name||result?.exerciseUid)}
  function sessionResult(session,exerciseUid,exerciseName=''){
    const rows=Array.isArray(session?.exerciseResults)?session.exerciseResults:[];
    const uid=text(exerciseUid);
    const byId=uid?rows.find(r=>text(r?.exerciseUid||r?.uid)===uid):null;
    if(byId)return byId;
    // Routine edits can regenerate UIDs. The athlete profile groups confirmed PRs
    // by normalized exercise name, so use the same stable identity as a fallback.
    const key=exerciseIdentity(exerciseName);if(!key)return null;
    const matches=rows.filter(r=>exerciseIdentity(resultName(r))===key);
    return matches.length===1?matches[0]:null;
  }
  function previousComparable(sessions,currentSession,exerciseUid){
    const rows=(Array.isArray(sessions)?sessions:[]).filter(Boolean).slice().sort((a,b)=>(Date.parse(a?.date||0)||0)-(Date.parse(b?.date||0)||0));
    const currentTime=Date.parse(currentSession?.date||0)||Infinity;
    const current=sessionResult(currentSession,exerciseUid);
    if(!current)return null;
    for(let i=rows.length-1;i>=0;i--){
      const s=rows[i];if(text(s?.id)===text(currentSession?.id))continue;
      if(!sessionConfirmed(s))continue;
      if((Date.parse(s?.date||0)||0)>currentTime)continue;
      const r=sessionResult(s,exerciseUid,resultName(current));if(!r||!comparableMode(current,r))continue;
      if(workSets(r).length)return {session:s,result:r};
    }
    return null;
  }
  function comparisonMessage(mode,p,c){
    if(mode==='assisted')return `${p.load} kg asistencia × ${p.reps}${p.rir===null?'':' · RIR '+p.rir} → ${c.load} kg asistencia × ${c.reps}${c.rir===null?'':' · RIR '+c.rir}`;
    if(mode==='bodyweight')return `${p.reps} reps${p.rir===null?'':' · RIR '+p.rir} → ${c.reps} reps${c.rir===null?'':' · RIR '+c.rir}`;
    return `${p.load} kg × ${p.reps}${p.rir===null?'':' · RIR '+p.rir} → ${c.load} kg × ${c.reps}${c.rir===null?'':' · RIR '+c.rir}`;
  }
  function comparisonTrend(mode,p,c){
    if(!p||!c)return 'unknown';
    if(mode==='assisted'){
      if(c.load<p.load&&c.reps>=p.reps)return 'improved';
      if(c.load===p.load&&c.reps>p.reps)return 'improved';
      if(c.load>p.load&&c.reps<=p.reps)return 'lower';
    }else if(mode==='bodyweight'){
      if(c.reps>p.reps)return 'improved';
      if(c.reps<p.reps)return 'lower';
    }else{
      if(c.load>p.load&&c.reps>=p.reps)return 'improved';
      if(c.load===p.load&&c.reps>p.reps)return 'improved';
      if(c.load<p.load&&c.reps<=p.reps)return 'lower';
      if(c.load===p.load&&c.reps< p.reps)return 'lower';
    }
    if(c.load===p.load&&c.reps===p.reps&&c.rir!==null&&p.rir!==null){
      if(c.rir>p.rir)return 'improved';
      if(c.rir<p.rir)return 'higher-effort';
      return 'stable';
    }
    return 'mixed';
  }
  function analyzeExercise({sessions,currentSession,exerciseUid,confirmedSessionId}={}){
    if(!currentSession||!sessionConfirmed(currentSession,confirmedSessionId))return {comparable:false,reason:'La sesión actual todavía no está confirmada.',records:[],improvements:[],trend:'unconfirmed'};
    const current=sessionResult(currentSession,exerciseUid);
    if(!current||!workSets(current).length)return {comparable:false,reason:'No hay series de trabajo válidas para comparar.',records:[],improvements:[],trend:'invalid'};
    const previous=previousComparable(sessions,currentSession,exerciseUid);
    if(!previous)return {comparable:false,reason:'No existe una referencia comparable confirmada.',records:[],improvements:[],trend:'no-reference'};
    const cb=bestLoad(current),pb=bestLoad(previous.result),records=[],improvements=[],mode=modeOf(current);
    if(cb&&pb&&mode==='assisted'&&cb.load<pb.load&&cb.reps>=pb.reps){
      records.push({type:'less_assistance',label:'Menor asistencia',from:pb,to:cb,message:`${pb.load} kg asistencia × ${pb.reps} → ${cb.load} kg asistencia × ${cb.reps}`});
    }else if(cb&&pb&&mode==='bodyweight'&&cb.reps>pb.reps){
      records.push({type:'bodyweight_reps',label:'Más repeticiones con peso corporal',from:pb,to:cb,message:`${pb.reps} reps → ${cb.reps} reps`});
    }else if(cb&&pb&&mode!=='assisted'&&mode!=='bodyweight'&&cb.load>pb.load){
      records.push({type:'load',label:'Mayor carga',from:pb,to:cb,message:`${pb.load} kg × ${pb.reps} → ${cb.load} kg × ${cb.reps}`});
    }else if(cb&&pb&&cb.load===pb.load&&cb.reps>pb.reps){
      records.push({type:'reps_same_load',label:'Más repeticiones con la misma carga',from:pb,to:cb,message:`${pb.load} kg × ${pb.reps} → ${cb.load} kg × ${cb.reps}`});
    }
    const trend=comparisonTrend(mode,pb,cb),comparison=cb&&pb?comparisonMessage(mode,pb,cb):'';
    if(trend==='improved')improvements.push({type:'previous_comparison',from:pb,to:cb,message:comparison});
    return {comparable:true,mode,previousSessionId:previous.session.id,current:cb,previous:pb,records,improvements,trend,comparison};
  }
  function allPriorResults(sessions,currentSession,exerciseUid,currentResult){
    const t=Date.parse(currentSession?.date||0)||Infinity;
    return (Array.isArray(sessions)?sessions:[]).filter(s=>text(s?.id)!==text(currentSession?.id)&&sessionConfirmed(s)&&(Date.parse(s?.date||0)||0)<=t)
      .map(s=>({session:s,result:sessionResult(s,exerciseUid,resultName(currentResult))})).filter(x=>x.result&&comparableMode(currentResult,x.result)&&workSets(x.result).length);
  }
  // Keep the save receipt consistent with the athlete profile, which also
  // includes older sessions that were saved before cloud-confirmation metadata.
  // This fallback is receipt-only; analytics and progression still require
  // server-confirmed historical sessions.
  function profileStatsReceipt(result){
    const raw=Array.isArray(result?.sets)?result.sets:[];
    const sets=raw.map(set=>{
      if(Array.isArray(set))return {load:num(set[0]),reps:num(set[1])};
      if(set&&typeof set==='object')return {load:num(set.kg??set.weight??set.load??set.peso??set.value),reps:num(set.reps??set.rep??set.repetitions??set.repeticiones)};
      return null;
    }).filter(set=>set&&set.reps!==null&&set.reps>0);
    if(!sets.length)return null;
    const weighted=sets.filter(set=>set.load!==null&&set.load>0);
    return {bestLoad:weighted.length?Math.max(...weighted.map(set=>set.load)):null,volume:weighted.reduce((sum,set)=>sum+set.load*set.reps,0)};
  }
  function profileHistoryRecordsReceipt(sessions,currentSession,currentResult){
    const key=exerciseIdentity(resultName(currentResult));
    const current=profileStatsReceipt(currentResult);
    if(!key||!current)return [];
    const currentId=text(currentSession?.id),currentTime=Date.parse(currentSession?.date||0)||Infinity;
    const prior=[];
    (Array.isArray(sessions)?sessions:[]).forEach(session=>{
      if(!session||text(session.id)===currentId||(Date.parse(session.date||0)||0)>currentTime)return;
      let bestLoad=null,volume=0,found=false;
      (Array.isArray(session.exerciseResults)?session.exerciseResults:[]).forEach(result=>{
        if(exerciseIdentity(resultName(result))!==key)return;
        const stats=profileStatsReceipt(result);if(!stats)return;
        found=true;
        if(stats.bestLoad!==null)bestLoad=Math.max(bestLoad??0,stats.bestLoad);
        volume+=stats.volume;
      });
      if(found)prior.push({bestLoad,volume});
    });
    if(!prior.length)return [];
    const records=[];
    if(current.bestLoad!==null&&prior.some(row=>row.bestLoad!==null)&&current.bestLoad>Math.max(...prior.map(row=>row.bestLoad??0))){
      const set=bestLoad(currentResult);
      if(set)records.push({type:'all_time_load',label:'Récord de carga',set});
    }
    if(current.volume>Math.max(...prior.map(row=>row.volume))){
      records.push({type:'all_time_volume',label:'Récord de volumen',value:current.volume,set:bestLoad(currentResult)});
    }
    return records;
  }
  function exceedsPriorLoad(set,priorSets){
    return !!set&&priorSets.length>0&&priorSets.every(previous=>set.load>previous.load);
  }
  function liveLoadRecord({sessions,history,exerciseUid,loadMode,values,activeSessionId}={}){
    if(!exerciseUid||!['external','bodyweight-added'].includes(modeOf({loadMode})))return null;
    const result={loadMode};
    const candidate=validSet(values,0,result);
    if(!candidate||candidate.rir===null||candidate.rir<0)return null;
    const prior=allPriorResults(sessions,{id:activeSessionId,date:new Date().toISOString()},exerciseUid,result);
    const savedSets=prior.flatMap(row=>workSets(row.result));
    // Legacy routines can carry saved history before sessions have cloud metadata.
    const loggedSets=(Array.isArray(history)?history:[])
      .filter(entry=>!activeSessionId||[entry?.id,entry?.sessionId,entry?.source_session_id].every(id=>id!==activeSessionId))
      .filter(entry=>!entry?.loadMode||comparableMode(result,entry))
      .flatMap(entry=>workSets({...result,sets:entry?.sets}));
    return exceedsPriorLoad(candidate,[...savedSets,...loggedSets])?candidate:null;
  }
  function personalRecords({sessions,currentSession,exerciseUid,confirmedSessionId}={}){
    if(!sessionConfirmed(currentSession,confirmedSessionId))return [];
    const current=sessionResult(currentSession,exerciseUid);if(!current)return[];
    const prior=allPriorResults(sessions,currentSession,exerciseUid,current);
    const sets=workSets(current),out=[];
    if(!sets.length||!prior.length)return out;
    const priorSets=prior.flatMap(x=>workSets(x.result)),mode=modeOf(current);
    const cMax=bestLoad(current);
    if(mode==='assisted'){
      const priorMin=Math.min(...priorSets.map(x=>x.load));
      if(cMax&&cMax.load<priorMin)out.push({type:'all_time_less_assistance',label:'Récord de menor asistencia',set:cMax});
    }else if(mode==='bodyweight'){
      const priorMaxReps=Math.max(...priorSets.map(x=>x.reps));
      if(cMax&&cMax.reps>priorMaxReps)out.push({type:'all_time_bodyweight_reps',label:'Récord de repeticiones',set:cMax});
    }else{
      if(exceedsPriorLoad(cMax,priorSets))out.push({type:'all_time_load',label:'Récord de carga',set:cMax});
    }
    if(mode==='external'||mode==='bodyweight-added'){
      const currentVolume=sets.reduce((sum,set)=>sum+set.load*set.reps,0);
      const previousVolume=Math.max(0,...prior.map(x=>workSets(x.result).reduce((sum,set)=>sum+set.load*set.reps,0)));
      if(currentVolume>previousVolume)out.push({type:'all_time_volume',label:'Récord de volumen',value:currentVolume,set:cMax});
    }
    for(const set of sets){
      const previousAtLoad=priorSets.filter(x=>x.load===set.load).sort((a,b)=>b.reps-a.reps)[0];
      if(previousAtLoad&&set.reps>previousAtLoad.reps){
        out.push({type:'all_time_reps_same_load',label:'Récord de repeticiones',set,previous:previousAtLoad});break;
      }
    }
    return out;
  }
  function progressionSuggestion(analysis){
    if(!analysis?.comparable||!analysis.current||!analysis.previous)return null;
    const c=analysis.current,p=analysis.previous,mode=analysis.mode||'external';
    if(c.rir===null)return {kind:'hold',label:'Sugerencia calculada',message:'Falta RIR para justificar un cambio de dificultad. Se mantiene la prescripción del Coach.'};
    if(c.rir<1)return {kind:'hold',label:'Sugerencia calculada',message:'El esfuerzo fue muy alto. No se sugiere aumentar la dificultad automáticamente.'};
    if(mode==='bodyweight'){
      if(c.reps>p.reps&&c.rir>=2)return {kind:'consider',label:'Sugerencia calculada',message:'Más repeticiones con peso corporal y RIR ≥ 2. El Coach puede valorar una progresión, sin asumir automáticamente que deba añadir lastre.'};
      return {kind:'maintain',label:'Sugerencia calculada',message:'Mantener la prescripción de peso corporal y observar otra sesión comparable.'};
    }
    if(mode==='assisted'){
      if(c.load<p.load&&c.reps>=p.reps&&c.rir>=1)return {kind:'maintain',label:'Sugerencia calculada',message:'Ya hubo progreso con menor asistencia. Conviene confirmar esta tendencia antes de reducirla otra vez.'};
      if(c.load===p.load&&c.reps>p.reps&&c.rir>=2)return {kind:'consider',label:'Sugerencia calculada',message:'Más repeticiones con la misma asistencia y RIR ≥ 2. El Coach puede considerar reducir la asistencia.'};
      return {kind:'maintain',label:'Sugerencia calculada',message:'Mantener la asistencia indicada y observar otra sesión comparable.'};
    }
    if(c.load>p.load&&c.reps>=p.reps&&c.rir>=1)return {kind:'maintain',label:'Sugerencia calculada',message:'La carga ya progresó con margen registrado. Conviene confirmar esta tendencia antes de otra subida.'};
    if(c.load===p.load&&c.reps>p.reps&&c.rir>=2)return {kind:'consider',label:'Sugerencia calculada',message:'Más repeticiones con la misma carga y RIR ≥ 2. El Coach puede considerar progresar la carga.'};
    return {kind:'maintain',label:'Sugerencia calculada',message:'Mantener la prescripción y observar otra sesión comparable.'};
  }
  function workoutSummary({sessions,currentSession,confirmedSessionId,feedbackRows}={}){
    if(!currentSession||!sessionConfirmed(currentSession,confirmedSessionId))return null;
    const results=(currentSession.exerciseResults||[]).filter(r=>workSets(r).length);
    const exercises=results.map(r=>{
      const analysis=analyzeExercise({sessions,currentSession,exerciseUid:r.exerciseUid,confirmedSessionId});
      const prs=personalRecords({sessions,currentSession,exerciseUid:r.exerciseUid,confirmedSessionId});
      profileHistoryRecordsReceipt(sessions,currentSession,r).forEach(record=>{
        if(!prs.some(existing=>existing.type===record.type))prs.push(record);
      });
      const exact=(feedbackRows||[]).filter(x=>text(x?.session_id)===text(currentSession.id)&&text(x?.exercise_uid)===text(r.exerciseUid));
      const snapshot=(Array.isArray(r?.exerciseFeedback)?r.exerciseFeedback:[]).filter(x=>text(x?.message));
      const comments=exact.length?exact:snapshot;
      return {exerciseUid:r.exerciseUid,name:r.exerciseName||r.name||r.exerciseUid,sets:workSets(r).length,analysis,prs,comments};
    });
    return {
      sessionId:currentSession.id,date:currentSession.date||null,dayName:currentSession.dayName||currentSession.workoutDayName||'Entrenamiento',
      exercises,totalSets:exercises.reduce((a,x)=>a+x.sets,0),
      // The summary counts exercises with a PR, not multiple PR metrics from
      // the same exercise. This matches the athlete profile's achievement cards.
      recordCount:exercises.filter(x=>x.prs.length>0).length,
      improvementCount:exercises.reduce((a,x)=>a+(x.analysis?.improvements?.length||0),0),
      commentCount:exercises.reduce((a,x)=>a+x.comments.length,0)
    };
  }
  function prescribedRestSeconds(card){
    const raw=[card?.querySelector('.v22v2-prescription')?.textContent,card?.querySelector('.day-head')?.textContent].map(text).join(' ');
    let m=raw.match(/descanso\s*[:·-]?\s*(\d{1,3})\s*(?:s|seg|segundos?)\b/i);
    if(m)return {seconds:Number(m[1]),source:'coach'};
    m=raw.match(/descanso\s*[:·-]?\s*(\d+(?:[.,]\d+)?)\s*(?:min|minutos?)\b/i);
    if(m)return {seconds:Math.round(Number(m[1].replace(',','.'))*60),source:'coach'};
    return null;
  }
  function fmt(ms){const sec=Math.ceil(Math.max(0,ms)/1000),m=Math.floor(sec/60),s=sec%60;return m+':'+String(s).padStart(2,'0')}
  function sessionId(){try{return globalThis.TeamFJZSessionHistory?.activeSessionId?.()||globalThis.__fjzWorkoutSessionIdV2B?.()||''}catch(_e){return''}}
  function exerciseUid(card){return text(card?.querySelector('[data-exercise-uid]')?.dataset.exerciseUid||card?.dataset.exerciseUid||card?.querySelector('.v22-comment-action')?.getAttribute('onclick')?.match(/['"]([^'"]+)['"]/)?.[1]||card?.querySelector('.v22v2-exercise-name')?.textContent)}
  function renderTimer(activeOnly=false){
    if(!hasDOM())return;
    if(!activeOnly){
      try{globalThis.TeamFJZVisualRedesign?.hideWorkoutGlobalNav?.(document.getElementById('view'))}catch(_e){}
    }
    const snap=advance();
    const selector=activeOnly?'.v22c-rest-control[data-active="true"]':'.v22c-rest-control';
    document.querySelectorAll(selector).forEach(node=>{
      const uid=node.dataset.exerciseUid;
      const active=!!(snap&&uid===snap.exerciseUid);
      const timerState=active?snap.state:'inactive';
      node.style.setProperty('--rest-progress',active?(100*snap.remainingMs/snap.durationMs)+'%':'100%');
      if(activeOnly&&node.dataset.timerState===timerState){
        const time=node.querySelector('.v22c-rest-time');
        const label=fmt(snap.remainingMs);
        if(time&&time.textContent!==label)time.textContent=label;
        return;
      }
      const allowed={
        inactive:new Set(['start']),
        running:new Set(['pause','reset','skip']),
        paused:new Set(['resume','reset','skip']),
        finished:new Set(['start','reset','skip'])
      }[timerState]||new Set(['start']);
      node.dataset.active=active?'true':'false';
      node.dataset.timerState=timerState;
      const sound=node.querySelector('[data-rest-sound]');
      if(sound){
        const enabled=soundEnabled(),label=enabled?'Desactivar sonido':'Activar sonido';
        sound.setAttribute('aria-pressed',String(enabled));
        sound.setAttribute('aria-label','Sonido del descanso');
        sound.title=label;
      }
      const time=node.querySelector('.v22c-rest-time');
      const state=node.querySelector('.v22c-rest-state');
      if(time)time.textContent=active?fmt(snap.remainingMs):fmt(Number(node.querySelector('input')?.value||node.dataset.seconds)*1000);
      if(state)state.textContent=active?(snap.state==='running'?'En curso':snap.state==='paused'?'Pausado':'Finalizado'):(node.dataset.source==='coach'?'Indicado por el Coach':'Duración personal');
      node.querySelectorAll('[data-rest-action]').forEach(b=>{
        const show=allowed.has(b.dataset.restAction);
        b.hidden=!show;
        if(show){b.removeAttribute('aria-hidden');b.removeAttribute('tabindex')}
        else{b.setAttribute('aria-hidden','true');b.tabIndex=-1}
      });
    });
  }
  function enhanceWorkout(view){
    if(!hasDOM())return false;view=view||document.getElementById('view');
    if(!view?.classList.contains('v22v2-workout-active'))return false;
    const sid=sessionId();if(sid)restoreTimer(sid);
    [...view.querySelectorAll('.v22v2-exercise')].forEach(card=>{
      if(card.querySelector('.v22c-rest-control'))return;
      const prescribed=prescribedRestSeconds(card);
      const uid=exerciseUid(card)||('exercise-'+(card.dataset.exerciseIndex||'0'));
      const seconds=prescribed?.seconds||90;
      const wrap=document.createElement('div');wrap.className='v22c-rest-control';wrap.dataset.exerciseUid=uid;wrap.dataset.source=prescribed?'coach':'personal';wrap.dataset.seconds=String(seconds);wrap.dataset.defaultLabel=prescribed?fmt(seconds*1000):'Descanso';
      wrap.innerHTML='<div class="v22c-rest-copy"><span class="fjz-rest-title">Descanso</span><strong class="v22c-rest-time">'+fmt(seconds*1000)+'</strong><small class="v22c-rest-state">'+(prescribed?'Indicado por el Coach':'Duración personal')+'</small></div>'+
        (!prescribed?'<label class="v22c-rest-custom"><span>Duración (s)</span><input type="number" inputmode="numeric" min="15" max="600" step="15" value="90" aria-label="Duración personal del descanso en segundos"></label>':'')+
        '<div class="fjz-rest-meter" aria-hidden="true"></div><button type="button" class="btn small" data-rest-sound><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H3v6h3l5 4z"/><path class="fjz-sound-on" d="M15 9a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12"/><path class="fjz-sound-off" d="m3 3 18 18"/></svg></button><div class="v22c-rest-actions"><button class="btn small" data-rest-action="start">Iniciar</button><button class="btn small" data-rest-action="pause" hidden>Pausar</button><button class="btn small" data-rest-action="resume" hidden>Reanudar</button><button class="btn small" data-rest-action="reset" hidden>Reiniciar</button><button class="btn small" data-rest-action="skip" hidden>Omitir</button></div>';
      const target=card.querySelector('.v22v2-last-session,.v22v2-series-block')||card.firstElementChild; target?.before(wrap);
      wrap.oninput=()=>renderTimer();
      wrap.onclick=function(e){
        if(e.target.closest('[data-rest-sound]')){try{storage()?.setItem('fjz-rest-sound',soundEnabled()?'off':'on')}catch{}if(soundEnabled())unlockAudio();renderTimer();return}
        if(soundEnabled())unlockAudio();const b=e.target.closest('[data-rest-action]');if(!b)return;
        const action=b.dataset.restAction;
        const personal=num(wrap.querySelector('input')?.value);
        if(action==='start')startRest({sessionId:sid||sessionId(),exerciseUid:uid,durationSeconds:prescribed?.seconds||personal||90,source:prescribed?'coach':'personal'});
        if(action==='pause')pauseRest();if(action==='resume')resumeRest();if(action==='reset')resetRest();if(action==='skip')skipRest();
        renderTimer();
      };
    });
    renderTimer();return true;
  }
  function escapeHtml(v){return text(v).replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))}
  function renderSummaryModal(summary){
    if(!hasDOM()||!summary)return false;
    const modal=document.getElementById('modal');if(!modal)return false;
    const content=modal.querySelector('.modal-content')||modal;
    const recordRank={all_time_load:0,all_time_less_assistance:1,all_time_bodyweight_reps:2,all_time_volume:3,all_time_reps_same_load:4};
    const primaryRecord=prs=>prs.slice().sort((a,b)=>(recordRank[a.type]??99)-(recordRank[b.type]??99))[0]||null;
    const recordRows=summary.exercises.map(exercise=>({name:exercise.name,record:primaryRecord(exercise.prs)})).filter(x=>x.record);
    const recordValue=record=>{
      if(record.type==='all_time_volume')return new Intl.NumberFormat('es-AR',{maximumFractionDigits:0}).format(record.value)+' kg·rep';
      if(record.type==='all_time_bodyweight_reps')return String(record.set?.reps??'')+' reps';
      if(record.type==='all_time_less_assistance')return String(record.set?.load??'')+' kg asistencia × '+String(record.set?.reps??'');
      return String(record.set?.load??'').replace('.',',')+' kg × '+String(record.set?.reps??'')+' reps';
    };
    const recordsBanner=recordRows.length?'<section class="fjz-new-record" role="status"><div class="fjz-new-record-icon" aria-hidden="true">★</div><div><strong>'+
      (recordRows.length===1?'¡Nuevo récord!':'¡Nuevos récords!')+'</strong>'+recordRows.map(({name,record})=>
        '<p>'+escapeHtml(name)+' · '+escapeHtml(record.label)+' <b>'+escapeHtml(recordValue(record))+'</b></p>'
      ).join('')+'</div></section>':'';
    const rows=summary.exercises.map(x=>{
      const pr=primaryRecord(x.prs),imp=x.analysis?.improvements?.[0];
      return '<div class="v22c-summary-exercise"><div><strong>'+escapeHtml(x.name)+'</strong><small>'+x.sets+' series registradas'+(x.comments?.length?' · '+x.comments.length+' comentario'+(x.comments.length===1?'':'s'):'')+'</small></div>'+
        (pr?'<span class="v22c-pr">'+escapeHtml(pr.label)+'</span>':imp?'<span class="v22c-improvement">'+escapeHtml(imp.message)+'</span>':'')+'</div>';
    }).join('');
    content.innerHTML='<div class="v22c-summary"><div class="modal-head v22c-summary-head"><div class="v22c-summary-heading"><div class="v22c-summary-status"><span class="v22c-kicker">SESIÓN CONFIRMADA</span><span class="v22c-confirmed-label">Sesión guardada con éxito</span></div><h3 class="v22c-summary-title">'+escapeHtml(summary.dayName)+'</h3><time class="v22c-summary-date" datetime="'+escapeHtml(summary.date||'')+'">'+escapeHtml(summary.date?new Date(summary.date).toLocaleString('es-AR'):'')+'</time></div><button class="btn small" aria-label="Cerrar resumen" onclick="closeModal()">✕</button></div>'+
      recordsBanner+'<div class="v22c-summary-stats"><div><strong>'+summary.totalSets+'</strong><span>series</span></div><div><strong>'+summary.exercises.length+'</strong><span>ejercicios</span></div><div><strong>'+summary.recordCount+'</strong><span>récords</span></div></div>'+
      '<div class="v22c-summary-list">'+rows+'</div>'+
      '<div class="v22c-summary-actions"><button class="btn" onclick="closeModal();studentTab=\'home\';currentDay=-1;render()">Volver al inicio</button><button class="btn primary v22-history-after-save" onclick="closeModal();studentTab=\'history\';currentDay=-1;render()">Ver historial</button></div></div>';
    return true;
  }
  function buildConfirmedSummary(session,feedbackRows){
    const sessions=globalThis.student?.()?.sessions||[];
    if(!session)return null;markSessionConfirmed(session.id);
    return workoutSummary({sessions,currentSession:session,confirmedSessionId:session.id,feedbackRows:feedbackRows||[]});
  }

  return Object.freeze({
    VERSION,startRest,pauseRest,resumeRest,resetRest,skipRest,advance,restoreTimer,timerSnapshot,timerCount,
    modeOf,comparableMode,workSets,bestLoad,bestRepsAtLoad,sessionConfirmed,markSessionConfirmed,
    analyzeExercise,personalRecords,liveLoadRecord,progressionSuggestion,workoutSummary,prescribedRestSeconds,
    enhanceWorkout,renderTimer,renderSummaryModal,buildConfirmedSummary
  });
});
