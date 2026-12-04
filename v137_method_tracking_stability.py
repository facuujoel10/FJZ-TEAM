import pathlib,re
p=pathlib.Path("public/index.html")
html=p.read_text(encoding="utf-8")

css=r"""
<style id="v137MethodAndDesktopStabilityStyles">
html{scrollbar-gutter:stable}
@media(min-width:900px){html{overflow-y:scroll}}
#view,#coachStudentBody,#studentSubBody{min-width:0}
@media(min-width:900px){
  #coachStudentBody,#studentSubBody{min-height:640px}
}
.session-card,.exercise-row,.day-card,.card,.modal-card{box-sizing:border-box;min-width:0}
.session-card,.exercise-row,.day-card{transition:none!important;transform:none!important}
.v137-method-panel{margin:-8px 0 14px;padding:12px;border:1px solid rgba(255,55,70,.22);border-top:0;border-radius:0 0 14px 14px;background:linear-gradient(180deg,rgba(255,255,255,.018),rgba(255,45,58,.035))}
.v137-method-head{display:flex;justify-content:space-between;gap:10px;align-items:flex-start;margin-bottom:10px}
.v137-method-head strong{font-size:12px}
.v137-method-exercise-name{display:block;margin-top:3px;color:#f6f7fb;font-size:10px;font-weight:750;line-height:1.35;overflow-wrap:anywhere}
.v137-method-head .muted{margin-top:3px;line-height:1.4}
.v137-method-badge{display:inline-flex;flex:0 0 auto;padding:4px 7px;border-radius:999px;border:1px solid rgba(255,45,58,.28);background:rgba(255,45,58,.07);font-size:9px;font-weight:850}
.v137-method-set{border:1px solid var(--border);border-radius:12px;padding:10px;margin-top:8px;background:rgba(255,255,255,.018)}
.v137-method-set-title{font-size:10px;font-weight:850;margin-bottom:8px}
.v137-method-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.v137-method-step{display:grid;grid-template-columns:repeat(3,minmax(0,1fr)) 42px;gap:7px;align-items:end;padding:8px;border:1px solid var(--border);border-radius:10px}
.v137-method-step-title{grid-column:1/-1;font-size:9px;font-weight:800;color:var(--muted)}
.v137-method-step label{min-width:0}
.v137-method-step .input{width:100%;min-width:0;box-sizing:border-box}
.v137-method-confirm{width:42px;height:40px;border:1px solid #555b66;border-radius:10px;background:#181b21;color:#fff;font-size:18px;font-weight:900;cursor:pointer}
.v137-method-confirm:disabled{opacity:.42;cursor:default}
.v137-method-confirm[aria-pressed=true]{background:#51d895;color:#10261b;border-color:#7be9b2}
.v137-method-step[data-confirmed=true]{border-color:rgba(81,216,149,.55);background:rgba(81,216,149,.045)}
.v137-method-prev{margin-top:10px;padding-top:9px;border-top:1px dashed var(--border);font-size:9px;line-height:1.5;color:var(--muted)}
.v137-method-coach{grid-column:1/-1;border:1px solid rgba(255,45,58,.18);border-radius:12px;padding:11px;background:rgba(255,45,58,.025)}
.v137-method-coach-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:8px}
.v137-method-note{margin-top:8px}
.v137-method-note select{display:block;width:100%;margin-top:5px}
.v137-method-note small{display:block;margin-top:5px;line-height:1.4;color:var(--muted)}
.v137-method-exercise-preview,.v137-method-companion{min-width:0;margin-top:10px;padding:10px;border:1px solid var(--border);border-radius:12px;background:rgba(255,255,255,.025)}
.v137-method-exercise-preview:empty{display:none}
.v137-method-companion>strong{display:block;margin:0 0 8px;font-size:12px}
.v137-method-companion .fjz-tech-guide,.v137-method-exercise-preview .fjz-tech-guide{margin:0}
.v137-method-chip{display:inline-flex;margin-top:5px;padding:3px 7px;border-radius:999px;border:1px solid rgba(255,45,58,.25);font-size:8px;color:var(--muted)}
body.v137-interacting #view{overflow-anchor:none}
@media(max-width:760px){
  .v137-method-grid,.v137-method-coach-grid{grid-template-columns:1fr}
}
@media(max-width:520px){
  .v137-method-step{grid-template-columns:repeat(3,minmax(0,1fr)) 38px;gap:5px;padding:7px}
  .v137-method-confirm{width:38px;height:40px}
}
</style>
"""

# Disable the old V11 method block. V13.7 renders the complete weight+reps editor.
html,n_old=re.subn(
    r"function methodBlockV110\(e\)\{.*?\n  \}\n\n  const baseWorkoutV110",
    "function methodBlockV110(e){return '';}\n\n  const baseWorkoutV110",
    html,count=1,flags=re.S
)
if n_old!=1:
    raise RuntimeError(f"V13.7 could not disable old method block: {n_old}")

# Improve historical text for the new numeric keys.
new_log=r"""function methodLogTextV110(log){
    if(!log)return '';
    const labels={
      d1kg:'Descenso 1',d2kg:'Descenso 2',d3kg:'Descenso 3',
      rp1kg:'RP 1',rp2kg:'RP 2',
      bkg:'Ejercicio B',
      myo1kg:'Miniset 1',myo2kg:'Miniset 2',myo3kg:'Miniset 3',
      cl1kg:'Bloque 1',cl2kg:'Bloque 2',cl3kg:'Bloque 3'
    };
    const rows=Object.entries(log.sets||{}).map(([si,vals])=>{
      const parts=[];
      Object.entries(labels).forEach(([kgKey,label])=>{
        const repKey=kgKey.replace('kg','reps');
        const kg=vals?.[kgKey],reps=vals?.[repKey];
        if(kg!==undefined||reps!==undefined){
          parts.push(label+': '+(kg!==undefined?kg+' kg':'—')+' × '+(reps!==undefined?reps+' reps':'—'));
        }
      });
      return parts.length?'S'+(Number(si)+1)+' · '+parts.join(' · '):'';
    }).filter(Boolean);
    if(log.note)rows.push('Nota: '+log.note);
    return rows.join(' | ');
  }"""
html,n_log=re.subn(
    r"function methodLogTextV110\(log\)\{.*?\n  \}\n  function previousMethodLogV110",
    new_log+"\n  function previousMethodLogV110",
    html,count=1,flags=re.S
)
if n_log!=1:
    raise RuntimeError(f"V13.7 could not replace method log formatter: {n_log}")

# Persist coach-selected method fields in the canonical exercise object.
needle="override:old?.override||null};"
replacement="override:old?.override||null,method:el('fMethodV137')?.value||old?.method||'normal',methodNote:el('fMethodNoteV137')?.value.trim()||'',methodRir:el('fMethodRirV137')?.value===''?null:(Number(el('fMethodRirV137')?.value)||0),methodApply:el('fMethodApplyV137')?.value||old?.methodApply||'last'};"
if needle not in html:
    raise RuntimeError("V13.7 could not locate canonical saveExercise payload")
html=html.replace(needle,replacement,1)

# Defer cloud refresh while a workout or form interaction is active.
refresh_needle="async function refreshCloudFromRealtime(){"
if refresh_needle not in html:
    raise RuntimeError("V13.7 could not locate refreshCloudFromRealtime")
html=html.replace(
    refresh_needle,
    refresh_needle+"\n  if(window.__fjzShouldDeferRefreshV137?.()){window.__fjzDeferredCloudRefreshV137=true;return;}",
    1
)

js=r"""
<script id="v137MethodAndDesktopStabilityRuntime">
(function(){
  const METHOD_LABELS={
    dropset:'Dropset',
    rest_pause:'Rest-pause',
    superserie:'Superserie / biserie',
    myo_reps:'Myo-reps',
    cluster:'Cluster'
  };

  function escAttrV137(v){return esc(String(v??''))}
  function methodLabelV137(m){return METHOD_LABELS[m]||'Método'}
  function companionMethodV137(m){return m==='superserie'||m==='biserie'}

  function methodExerciseV137(e){
    const list=typeof exerciseLibrary!=='undefined'&&Array.isArray(exerciseLibrary)?exerciseLibrary:[];
    const id=String(e?.methodExerciseId||'');
    const name=String(e?.methodExerciseName||'').trim().toLocaleLowerCase('es');
    const found=(id?list.find(x=>String(x?.id)===id):null)||(name?list.find(x=>String(x?.name||'').trim().toLocaleLowerCase('es')===name):null);
    return found||((e?.methodExerciseId||e?.methodExerciseName)?{id:e.methodExerciseId||'',name:e.methodExerciseName||'Ejercicio asociado'}:null);
  }

  function methodExercisePickerV137(e){
    const list=(typeof exerciseLibrary!=='undefined'&&Array.isArray(exerciseLibrary)?exerciseLibrary:[])
      .filter(x=>x?.id&&x.muscle!=='Calentamiento / Activación'&&x.muscle!=='Estiramientos / Movilidad'&&String(x.id)!==String(e?.libId||''))
      .slice().sort((a,b)=>String(a.name||'').localeCompare(String(b.name||''),'es'));
    const selected=String(e?.methodExerciseId||'');
    return '<label class="tiny muted v137-method-note" id="v137MethodExerciseLabel">Elegí el ejercicio asociado<select id="fMethodExerciseId" class="input" onchange="syncMethodFormV137()"><option value="">Elegí un ejercicio de la biblioteca</option>'+list.map(x=>'<option value="'+escAttrV137(x.id)+'" '+(String(x.id)===selected?'selected':'')+'>'+esc(x.name||'Ejercicio')+'</option>').join('')+'</select><small>La guía ilustrada también aparecerá durante el entrenamiento del alumno.</small></label><div class="v137-method-exercise-preview" id="v137MethodExercisePreview"></div>';
  }

  function activeSetIndexesV137(e){
    const n=Math.max(1,Number(e?.sets)||1);
    const apply=e?.methodApply||(companionMethodV137(e?.method)?'all':'last');
    if(apply==='all')return Array.from({length:n},(_,i)=>i);
    return [n-1];
  }

  function methodStepsV137(method){
    if(method==='dropset')return [
      ['d1','Descenso 1'],['d2','Descenso 2'],['d3','Descenso 3']
    ];
    if(method==='rest_pause')return [
      ['rp1','Rest-pause 1'],['rp2','Rest-pause 2']
    ];
    if(companionMethodV137(method))return [
      ['b','Ejercicio B']
    ];
    if(method==='myo_reps')return [
      ['myo1','Miniset 1'],['myo2','Miniset 2'],['myo3','Miniset 3']
    ];
    if(method==='cluster')return [
      ['cl1','Bloque 1'],['cl2','Bloque 2'],['cl3','Bloque 3']
    ];
    return [];
  }

  function ensureMethodEntryV137(uidv,si){
    window.__fjzMethodDraftV110=window.__fjzMethodDraftV110||{};
    const root=window.__fjzMethodDraftV110;
    root[uidv]=root[uidv]||{sets:{},note:''};
    root[uidv].sets=root[uidv].sets||{};
    root[uidv].sets[si]=root[uidv].sets[si]||{};
    return root[uidv].sets[si];
  }

  window.setMethodPartV137=function(uidv,si,key,field,val){
    const row=ensureMethodEntryV137(uidv,si);
    const full=key+(field==='kg'?'kg':field==='rir'?'rir':'reps');
    const raw=String(val??'').trim();
    if(raw===''){delete row[full];if(row._confirmed)row._confirmed[key]=false;const emptyStep=document.activeElement?.closest?.('.v137-method-step');if(emptyStep)syncMethodStepV137(emptyStep);return}
    const n=Number(raw);
    if(Number.isFinite(n)&&n>=0){row[full]=n;if(row._confirmed)row._confirmed[key]=false}
    const step=document.activeElement?.closest?.('.v137-method-step');
    if(step)syncMethodStepV137(step);
  };

  function methodStepCompleteV137(step){
    return [...step.querySelectorAll('input')].length===3&&[...step.querySelectorAll('input')].every(x=>x.value.trim()!==''&&Number.isFinite(Number(x.value))&&Number(x.value)>=0);
  }
  function syncMethodStepV137(step){
    const btn=step?.querySelector('.v137-method-confirm');if(!btn)return;
    const uidv=step.dataset.methodUid,si=Number(step.dataset.methodSet),key=step.dataset.methodKey;
    const row=window.__fjzMethodDraftV110?.[uidv]?.sets?.[si];
    const confirmed=row?._confirmed?.[key]===true&&methodStepCompleteV137(step);
    step.dataset.confirmed=String(!!confirmed);
    btn.disabled=!methodStepCompleteV137(step);
    btn.setAttribute('aria-pressed',String(!!confirmed));
    btn.setAttribute('aria-label',confirmed?'Serie extra confirmada':'Confirmar serie extra');
    btn.title=btn.disabled?'Completá carga, repeticiones y RIR':(confirmed?'Desmarcar serie':'Aceptar serie');
    btn.textContent=confirmed?'✓':'';
  }
  window.confirmMethodStepV137=function(uidv,si,key,button){
    const row=ensureMethodEntryV137(uidv,si);row._confirmed=row._confirmed||{};
    const step=button?.closest('.v137-method-step');if(!step||!methodStepCompleteV137(step))return;
    const fields=[...step.querySelectorAll('input')];
    ['kg','reps','rir'].forEach((field,i)=>{const n=Number(fields[i]?.value);if(Number.isFinite(n)&&n>=0)row[key+field]=n});
    row._confirmed[key]=row._confirmed[key]!==true;
    syncMethodStepV137(step);
  };

  window.setMethodNoteV137=function(uidv,val){
    window.__fjzMethodDraftV110=window.__fjzMethodDraftV110||{};
    const root=window.__fjzMethodDraftV110;
    root[uidv]=root[uidv]||{sets:{},note:''};
    root[uidv].note=String(val||'').slice(0,180);
  };

  function prevMethodTextV137(log){
    if(!log)return '';
    const labels={
      d1:'Descenso 1',d2:'Descenso 2',d3:'Descenso 3',
      rp1:'RP 1',rp2:'RP 2',b:'Ejercicio B',
      myo1:'Miniset 1',myo2:'Miniset 2',myo3:'Miniset 3',
      cl1:'Bloque 1',cl2:'Bloque 2',cl3:'Bloque 3'
    };
    const out=[];
    Object.entries(log.sets||{}).forEach(([si,vals])=>{
      const parts=[];
      Object.entries(labels).forEach(([key,label])=>{
        const kg=vals?.[key+'kg'],reps=vals?.[key+'reps'],rir=vals?.[key+'rir'];
        if(kg!==undefined||reps!==undefined){
          parts.push(label+' '+(kg!==undefined?kg+' kg':'—')+' × '+(reps!==undefined?reps:'—')+(rir!==undefined?' · RIR '+rir:''));
        }
      });
      if(parts.length)out.push('S'+(Number(si)+1)+': '+parts.join(' · '));
    });
    if(log.note)out.push('Nota: '+log.note);
    return out.join(' | ');
  }

  function methodPanelV137(e){
    if(!e?.method||e.method==='normal')return '';
    const steps=methodStepsV137(e.method);
    if(!steps.length)return '';
    const companion=methodExerciseV137(e);
    if(companionMethodV137(e.method)&&companion?.name)steps[0]=['b',companion.name];
    const root=window.__fjzMethodDraftV110||{};
    const current=root[e.uid]||{sets:{},note:''};
    const prev=latestHistory(e)?.methodLog||null;
    const setIndexes=activeSetIndexesV137(e);
    return '<div class="v137-method-panel" data-v137-method="'+escAttrV137(e.uid)+'">'+
      '<div class="v137-method-head"><div><strong>Registrar '+esc(methodLabelV137(e.method))+'</strong><span class="v137-method-exercise-name">'+esc(e.name||'Ejercicio')+'</span>'+
      '<div class="muted micro">Cargá carga, repeticiones y RIR del ejercicio extra. Aceptá cada serie al terminar.</div>'+
      (e.methodNote?'<div class="v137-method-chip">'+esc(e.methodNote)+'</div>':'')+
      '</div><span class="v137-method-badge">'+esc(methodLabelV137(e.method))+'</span></div>'+
      (companionMethodV137(e.method)&&companion?'<div class="v137-method-companion"><strong>Ejercicio asociado · '+esc(companion.name||e.methodExerciseName||'Ejercicio')+'</strong>'+(typeof exercisePhotoHtml==='function'?exercisePhotoHtml(companion.id,companion):'')+'</div>':'')+
      setIndexes.map(si=>{
        const vals=current.sets?.[si]||{};
        return '<div class="v137-method-set"><div class="v137-method-set-title">Serie '+(si+1)+'</div>'+
          '<div class="v137-method-grid">'+steps.map(([key,label])=>{
            const complete=[vals[key+'kg'],vals[key+'reps'],vals[key+'rir']??e.methodRir].every(v=>v!==undefined&&v!==null&&String(v)!==''&&Number.isFinite(Number(v))&&Number(v)>=0);
            const confirmed=complete&&vals._confirmed?.[key]===true;
            return '<div class="v137-method-step" data-method-uid="'+escAttrV137(e.uid)+'" data-method-set="'+si+'" data-method-key="'+key+'" data-confirmed="'+(confirmed?'true':'false')+'"><div class="v137-method-step-title">'+esc(label)+(e.methodRir!=null?' · RIR objetivo '+esc(e.methodRir):'')+'</div>'+
              '<label class="tiny muted">Kg<input class="input" inputmode="decimal" type="number" min="0" step="0.5" value="'+(vals[key+'kg']??'')+'" oninput="setMethodPartV137(\''+e.uid+'\','+si+',\''+key+'\',\'kg\',this.value)"></label>'+
              '<label class="tiny muted">Reps<input class="input" inputmode="numeric" type="number" min="0" step="1" value="'+(vals[key+'reps']??'')+'" oninput="setMethodPartV137(\''+e.uid+'\','+si+',\''+key+'\',\'reps\',this.value)"></label>'+
              '<label class="tiny muted">RIR<input class="input" inputmode="numeric" type="number" min="0" max="10" step="1" value="'+(vals[key+'rir']??(e.methodRir??''))+'" oninput="setMethodPartV137(\''+e.uid+'\','+si+',\''+key+'\',\'rir\',this.value)"></label>'+
              '<button type="button" class="v137-method-confirm" '+(complete?'':'disabled')+' aria-pressed="'+(confirmed?'true':'false')+'" onclick="confirmMethodStepV137(\''+e.uid+'\','+si+',\''+key+'\',this)">'+(confirmed?'✓':'')+'</button>'+
            '</div>';
          }).join('')+'</div></div>';
      }).join('')+
      '<label class="tiny muted v137-method-note">Nota del método<input class="input" maxlength="180" value="'+escAttrV137(current.note||'')+'" placeholder="Opcional" oninput="setMethodNoteV137(\''+e.uid+'\',this.value)"></label>'+
      (prev?'<div class="v137-method-prev"><strong>Último registro:</strong> '+esc(prevMethodTextV137(prev))+'</div>':'')+
    '</div>';
  }

  // Final workout renderer: one method panel only, and only when the coach assigned a method.
  const baseWorkoutV137=workoutExercise;
  workoutExercise=function(e,i){
    return baseWorkoutV137.apply(this,arguments)+methodPanelV137(e);
  };

  function methodCoachHtmlV137(e){
    const current=companionMethodV137(e?.method)?'superserie':(e?.method||'normal');
    const apply=e?.methodApply||(companionMethodV137(current)?'all':'last');
    return '<div class="v137-method-coach" id="v137MethodCoachBox">'+
      '<strong>Método de intensidad</strong><div class="muted tiny" style="margin-top:3px">El alumno podrá registrar carga, repeticiones y RIR de cada tramo extra.</div>'+
      '<div class="v137-method-coach-grid">'+
        '<label class="tiny muted">Método<select id="fMethodV137" class="input" onchange="syncMethodFormV137()">'+
          '<option value="normal" '+(current==='normal'?'selected':'')+'>Sin método</option>'+
          '<option value="dropset" '+(current==='dropset'?'selected':'')+'>Dropset</option>'+
          '<option value="rest_pause" '+(current==='rest_pause'?'selected':'')+'>Rest-pause</option>'+
          '<option value="superserie" '+(current==='superserie'?'selected':'')+'>Superserie / biserie</option>'+
          '<option value="myo_reps" '+(current==='myo_reps'?'selected':'')+'>Myo-reps</option>'+
          '<option value="cluster" '+(current==='cluster'?'selected':'')+'>Cluster</option>'+
        '</select></label>'+
        '<label class="tiny muted" id="v137MethodApplyLabel">Aplicar en<select id="fMethodApplyV137" class="input">'+
          '<option value="last" '+(apply==='last'?'selected':'')+'>Última serie</option>'+
          '<option value="all" '+(apply==='all'?'selected':'')+'>Todas las series</option>'+
        '</select></label>'+
      '</div>'+
      methodExercisePickerV137(e)+
      '<label class="tiny muted v137-method-note" id="v137MethodNoteLabel">Detalle adicional (opcional)<input id="fMethodNoteV137" class="input" maxlength="180" value="'+escAttrV137(e?.methodNote||'')+'" placeholder="Ej: 3 × 12, sin descanso entre ejercicios"></label>'+
      '<label class="tiny muted v137-method-note" id="v137MethodRirLabel">RIR objetivo del tramo extra<input id="fMethodRirV137" class="input" type="number" min="0" max="10" step="1" value="'+(e?.methodRir??'')+'" placeholder="Opcional"></label>'+
    '</div>';
  }

  window.syncMethodFormV137=function(){
    const m=el('fMethodV137')?.value||'normal';
    const show=m!=='normal';
    const a=el('v137MethodApplyLabel'),n=el('v137MethodNoteLabel'),r=el('v137MethodRirLabel'),x=el('v137MethodExerciseLabel'),preview=el('v137MethodExercisePreview');
    if(a)a.style.display=show?'block':'none';
    if(n)n.style.display=show?'block':'none';
    if(r)r.style.display=show?'block':'none';
    if(x)x.style.display=companionMethodV137(m)?'block':'none';
    if(preview){preview.style.display=companionMethodV137(m)?'block':'none';const exercise=methodExerciseV137({methodExerciseId:el('fMethodExerciseId')?.value});preview.innerHTML=exercise&&typeof exercisePhotoHtml==='function'?exercisePhotoHtml(exercise.id,exercise):''}
    if(companionMethodV137(m)&&el('fMethodApplyV137'))el('fMethodApplyV137').value='all';
  };

  const baseShowExerciseV137=showExerciseForm;
  showExerciseForm=function(dayIndex,exIndex,e){
    const out=baseShowExerciseV137.apply(this,arguments);
    const grid=el('modal')?.querySelector('.form-grid');
    if(grid&&!el('v137MethodCoachBox')){
      grid.insertAdjacentHTML('beforeend',methodCoachHtmlV137(e));
      syncMethodFormV137();
    }
    return out;
  };

  function methodBadgeV137(e){
    if(!e?.method||e.method==='normal')return '';
    const apply=(e.methodApply||'last')==='all'?'todas las series':'última serie';
    return '<span class="v137-method-chip">'+esc(methodLabelV137(e.method))+' · '+esc(apply)+'</span>';
  }

  function enhanceCoachRoutineV137(){
    if(currentProfile?.role!=='coach'||coachTab!=='student'||coachStudentTab!=='routine')return;
    const s=student();
    (s?.days||[]).forEach(d=>(d.exercises||[]).forEach(e=>{
      if(!e.method||e.method==='normal')return;
      const row=document.querySelector('[data-v73-exercise-uid="'+CSS.escape(e.uid)+'"]');
      if(!row||row.querySelector('.v137-method-chip'))return;
      const host=row.querySelector('div');
      if(host)host.insertAdjacentHTML('beforeend',methodBadgeV137(e));
    }));
  }

  // ---- interaction / background refresh stability ----
  let deferredRenderV137=false;
  let flushTimerV137=null;
  window.__fjzDeferredCloudRefreshV137=false;
  window.__fjzInteractionUntilV137=0;

  function activeFormV137(){
    const a=document.activeElement;
    return !!(a&&a.matches?.('input,select,textarea,[contenteditable="true"]'));
  }

  window.__fjzShouldDeferRefreshV137=function(){
    if(currentProfile?.role==='student'&&studentTab==='workout')return true;
    if(activeFormV137())return true;
    return Date.now()<Number(window.__fjzInteractionUntilV137||0);
  };

  function markInteractionV137(ms=500){
    window.__fjzInteractionUntilV137=Date.now()+ms;
    document.body?.classList.add('v137-interacting');
    clearTimeout(flushTimerV137);
    flushTimerV137=setTimeout(()=>{
      document.body?.classList.remove('v137-interacting');
      flushDeferredV137();
    },ms+40);
  }

  function flushDeferredV137(){
    if(window.__fjzShouldDeferRefreshV137())return;
    if(deferredRenderV137){
      deferredRenderV137=false;
      baseScheduleV137?.();
    }
    if(window.__fjzDeferredCloudRefreshV137){
      window.__fjzDeferredCloudRefreshV137=false;
      try{refreshCloudFromRealtime()}catch(e){}
    }
  }

  document.addEventListener('pointerdown',()=>markInteractionV137(450),true);
  document.addEventListener('input',()=>markInteractionV137(650),true);
  document.addEventListener('focusin',()=>markInteractionV137(650),true);
  document.addEventListener('focusout',()=>setTimeout(flushDeferredV137,180),true);
  document.addEventListener('pointerup',()=>setTimeout(flushDeferredV137,220),true);

  const baseScheduleV137=window.fjzScheduleRenderV125;
  if(typeof baseScheduleV137==='function'){
    window.fjzScheduleRenderV125=function(){
      if(window.__fjzShouldDeferRefreshV137()){
        deferredRenderV137=true;
        return;
      }
      return baseScheduleV137.apply(this,arguments);
    };
  }

  const baseRenderV137=render;
  render=function(){
    const out=baseRenderV137.apply(this,arguments);
    fjzPostRenderV125('routine-method-v137',enhanceCoachRoutineV137);
    if(!(currentProfile?.role==='student'&&studentTab==='workout'))setTimeout(flushDeferredV137,0);
    return out;
  };

  window.__fjzV137={
    version:'13.7',
    methodWeightAndReps:true,
    conditionalMethodFields:true,
    interactionRefreshGuard:true,
    desktopScrollbarStability:true
  };
})();
</script>
"""

html=html.replace("</head>",css+"\n</head>",1)
html=html.replace("</body>",js+"\n</body>",1)

# Build-time validations.
for marker in [
    "Método de intensidad",
    "setMethodPartV137",
    "conditionalMethodFields:true",
    "__fjzShouldDeferRefreshV137",
    "scrollbar-gutter:stable"
]:
    if marker not in html:
        raise RuntimeError("V13.7 missing marker: "+marker)
if html.count("v137-method-panel")<2:
    raise RuntimeError("V13.7 method panel CSS/runtime incomplete")

p.write_text(html,encoding="utf-8")
print("TEAM FJZ V13.7 method tracking + desktop stability:",len(html),"bytes")
print("V13.7 old method block disabled:",n_old,"history formatter:",n_log)
