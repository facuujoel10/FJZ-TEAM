// The catalog is supplied by the build. Custom names can use common gym synonyms.
const guideNameKey = value => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
const guideIdsByName = new Map(Object.entries(exerciseGuides).filter(([,g])=>!g.archived).map(([id,g])=>[guideNameKey(g.name),id]));
const guideNameCore = value => guideNameKey(value)
 .replace(/\b\d+(?:[.,]\d+)?\s*(?:kg|kilos?|series?|reps?|x|×)\b.*$/,'')
 .replace(/[^a-z0-9]+/g,' ').replace(/\b(?:de|del|la|el|los|las|con|en|por|para|agarre|agarre|maquina|libre)\b/g,' ')
 .replace(/\s+/g,' ').trim();
function exerciseGuideId(id,assigned){
 if(Object.hasOwn(exerciseGuides,assigned?.techniqueGuideId))return assigned.techniqueGuideId;
 if(Object.hasOwn(exerciseGuides,id))return id;
 if(id==='machine_shoulder_incline')return 'machine_shoulder';
 if(assigned?.name==='Press QA' && assigned.muscle==='Pecho' && assigned.equipment==='Máquina')return 'chest_press';
 const raw=guideNameKey(assigned?.name||'').replace(/\b\d+(?:[.,]\d+)?\s*(?:kg|kilos?|series?|reps?|x|×)\b.*$/,'').trim();
 const exact=guideIdsByName.get(raw);if(exact)return exact;
 const core=guideNameCore(raw);
 const aliases=[
   [/\bfrances\b/.test(core)&&/\b(?:mancuernas?|dumbbells?|db)\b/.test(core),'db_skull'],
   [/\b(?:curl|flexion(?:es)?)\b/.test(core)&&/\b(?:biceps?|polea|cable)\b/.test(core)&&/\b(?:martillo|hammer|cuerda|soga)\b/.test(core),'rope_hammer'],
   [(/\b(?:curl|flexion(?:es)?)\b/.test(core)||/\bbiceps?\b/.test(core))&&/\b(?:polea|cable)\b/.test(core),'cable_curl'],
   [/\b(?:triceps?|extension(?:es)?)\b/.test(core)&&/\b(?:polea|cable)\b/.test(core)&&/\b(?:cuerda|soga)\b/.test(core),'rope_pushdown'],
   [/\b(?:triceps?|extension(?:es)?)\b/.test(core)&&/\b(?:polea|cable)\b/.test(core),'pushdown'],
   [/\b(?:posterior|inverso|reverse)\b/.test(core)&&/\b(?:peck|pec|deck|aperturas?)\b/.test(core),'reverse_pec']
 ];
 const alias=aliases.find(([matches])=>matches)?.[1];if(alias&&Object.hasOwn(exerciseGuides,alias))return alias;
 const coreMatch=[...Object.entries(exerciseGuides)].find(([key,g])=>!g.archived&&guideNameCore(g.name)===core);
 return coreMatch?.[0]|| (raw==='facepull'?'face_pull':undefined);
}

function resolveCompanionGuide(value){
 const clean=guideNameKey(value).replace(/\b\d+\s*(?:series|reps|[x×]\s*\d+).*$/,'').replace(/[.,:;–-]+$/,'').trim();
 const normalize=name=>guideNameKey(name).replace(/\b(?:soga|cuerda)\b/g,'cuerda').replace(/\b(?:con|en|de|del|la|el)\b/g,' ').replace(/\s+/g,' ').trim();
 const key=normalize(clean);
 const aliases={'martillo cuerda':'rope_hammer','martillo':'hammer','posterior peck deck':'reverse_pec','posterior pec deck':'reverse_pec','facepull':'face_pull'};
 return aliases[key]||Object.keys(exerciseGuides).find(id=>!exerciseGuides[id].archived&&normalize(exerciseGuides[id].name)===key);
}
function exercisePhotoHtml(id,assigned){
 const key=exerciseGuideId(id,assigned),guide=exerciseGuides[key];
 if(!guide)return '';
 const base=guide.src==='fjz'?'':'./exercise-media/';
 const labels=guide.files.length===1?['Posición']:['Inicio','Posición de trabajo'];
 const figures=labels.map((label,i)=>{
   const visual='<img loading="lazy" decoding="async" width="256" height="216" src="'+base+guide.files[i]+'" alt="'+esc(guide.name+' · '+label)+'">';
   return '<figure>'+visual+'<figcaption>'+label+'</figcaption></figure>';
 }).join('');
 return '<details class="exercise-demo fjz-tech-guide" '+(assigned?'open':'')+'><summary>Guía de técnica</summary>'+(guide.attachment?'<p>'+esc(guide.attachment)+'</p>':'')+'<div class="fjz-tech-frames">'+figures+'</div>'+
 '<details class="fjz-tech-instructions"><summary>Cómo hacerlo</summary><ol>'+guide.steps.map(step=>'<li>'+esc(step)+'</li>').join('')+'</ol><p><strong>Clave técnica</strong> '+esc(guide.cue)+'</p></details></details>';
}

function installExerciseGuidePicker(modal,exercise){
 if(!modal)return;
 const cue=modal.querySelector('#fCue');if(!cue)return;
 const field=cue.closest('label')||cue;
 const preview=document.createElement('div');preview.className='span2 fjz-coach-guide';
 field.after(preview);
 const id=exercise?.libId||exercise?.id;
 preview.innerHTML=exercisePhotoHtml(id,exercise);
 const label=document.createElement('label');label.textContent='Demostración del ejercicio';
 const select=document.createElement('select');select.id='fjzGuidePicker';select.className='input';
 select.add(new Option('Elegir una guía de la biblioteca',''));
 for(const [id,guide] of Object.entries(exerciseGuides).sort((a,b)=>a[1].name.localeCompare(b[1].name,'es'))){
   if(!guide.archived||exercise?.techniqueGuideId===id)select.add(new Option(guide.name,id));
 }
 select.value=exerciseGuideId(exercise?.libId,exercise)||'';
 select.onchange=()=>{preview.innerHTML=exercisePhotoHtml(id,{...exercise,techniqueGuideId:select.value})};
 label.append(select);field.after(label);
}
