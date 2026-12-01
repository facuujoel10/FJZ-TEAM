(() => {
  const format = new Intl.NumberFormat('es-AR');
  const dateKey = new Intl.DateTimeFormat('sv-SE', {timeZone:'America/Argentina/Buenos_Aires'});
  const weekday = new Intl.DateTimeFormat('es-AR', {weekday:'short',timeZone:'UTC'});
  const displayDate = new Intl.DateTimeFormat('es-AR', {day:'numeric',month:'long',timeZone:'UTC'});

  function render(panel, context, goal, logs, notice='') {
    const {coach, canLog, preview, day, days, name} = context;
    const inline = panel.id === 'stepPanelInline';
    const inputId = inline ? 'stepInlineAmount' : 'stepAmount';
    const helpId = inline ? 'stepInlineHelp' : 'stepHelp';
    const today = logs.find(log => log.day === day)?.steps;
    const ratio = goal && today != null ? Math.min(today / goal, 1) : 0;
    const percent = goal && today != null ? Math.round(today / goal * 100) : null;
    const hint = goal ? 'Meta diaria · '+format.format(goal)+' pasos' : 'Sin meta diaria asignada';
    const summary = today == null ? 'Sin registro hoy' : format.format(today);
    const max = Math.max(goal || 0, ...logs.map(log => log.steps), 1);
    const week = days.map(date => {
      const key = date.toISOString().slice(0,10);
      const total = logs.find(log => log.day === key)?.steps;
      const height = total == null ? 0 : Math.max(4, Math.round(total / max * 100));
      return '<li aria-label="'+weekday.format(date)+': '+(total == null ? 'sin registro' : format.format(total)+' pasos')+'"'+
        (key === day ? ' aria-current="date"' : '')+'><strong>'+(total == null ? '—' : format.format(total))+
        '</strong><div class="step-bar"><i style="--height:'+height+'%"></i></div><span>'+weekday.format(date)+'</span></li>';
    }).join('');

    panel.innerHTML='<section class="step-hero"><div class="step-ring" aria-hidden="true" style="--angle:'+ratio*360+'deg"><span>'+
      (percent == null ? '—' : format.format(percent)+'%')+'</span></div><div><small>Hoy · '+displayDate.format(days.at(-1))+
      '</small><strong>'+summary+'</strong><span>'+hint+'</span></div></section>'+
      (coach || canLog ? '<form class="step-form"><label for="'+inputId+'">'+(coach ? 'Meta diaria de '+esc(name) : preview ? 'Total de pasos de '+esc(name)+' hoy' : 'Total de pasos de hoy')+
        '</label><p id="'+helpId+'">'+(coach ? 'El alumno verá esta meta cuando abra Pasos.' :
        'Copiá el total de Fitness, Google Fit o tu reloj. Si ya lo cargaste hoy, guardar actualiza el total.')+'</p>'+
        (coach ? '<div class="step-presets" aria-label="Metas rápidas">'+[6000,8000,10000].map(n=>
          '<button class="btn small" type="button" data-step-preset="'+n+'">'+format.format(n)+' pasos</button>').join('')+'</div>' : '')+
        '<div class="step-form-row"><input id="'+inputId+'" class="input" type="number" inputmode="numeric" required step="1" min="'+
        (coach ? 1 : 0)+'" max="150000" aria-describedby="'+helpId+'" placeholder="Ej. 8000" value="'+((coach ? goal : today) ?? '')+
        '"><button class="btn primary" type="submit">'+(coach ? 'Guardar meta' : 'Guardar pasos')+'</button></div></form>' : '')+
      '<p class="step-status" role="status"></p><section class="step-history"><h4>Últimos 7 días</h4><ol class="step-week">'+week+'</ol></section>';
    const status=panel.querySelector('[role=status]');
    status.textContent=notice;
    const form=panel.querySelector('form');
    if(!form)return;
    const input=form.querySelector('input');
    form.querySelectorAll('[data-step-preset]').forEach(button=>{
      button.onclick=()=>{input.value=button.dataset.stepPreset;input.focus()};
    });
    form.onsubmit=async event=>{
      event.preventDefault();
      const save=form.querySelector('[type=submit]');
      if(save.disabled)return;
      const value=input.valueAsNumber;
      Array.from(form.elements).forEach(control=>{control.disabled=true});
      status.textContent='Guardando…';
      try{
        const {data,error}=await supabaseClient.from(coach?'step_targets':'daily_steps')
          .upsert(coach?{athlete_id:context.id,target:value}:{athlete_id:context.id,day,steps:value},
            {onConflict:coach?'athlete_id':'athlete_id,day'}).select(coach?'target':'day,steps').single();
        if(error || (coach ? data?.target!==value : data?.steps!==value || data?.day!==day)){
          throw error||new Error('Unconfirmed step save');
        }
        if(!panel.isConnected)return;
        const nextLogs=coach?logs:[...logs.filter(log=>log.day!==day),data];
        render(panel,context,coach?data.target:goal,nextLogs,coach?'✓ Meta guardada.':'✓ Pasos guardados.');
      }catch{
        status.textContent='No se pudo confirmar. Probá guardar de nuevo.';
        Array.from(form.elements).forEach(control=>{control.disabled=false});
      }
    };
  }

  function openSteps(trigger){
    const id=trackingAthleteId();
    if(!id||!supabaseClient){toast('Abrí una ficha vinculada para ver Pasos.');return}
    const coach=currentProfile?.role==='coach'&&mode==='coach';
    const preview=currentProfile?.role==='coach'&&mode==='student';
    const canLog=currentProfile?.role==='student'||preview;
    const name=student()?.name||'Alumno';
    const day=dateKey.format(new Date());
    const days=Array.from({length:7},(_,index)=>new Date(Date.parse(day+'T00:00:00Z')-(6-index)*86400000));
    const context={id,coach,canLog,preview,name,day,days};
    let panel;
    if(trigger?.classList.contains('fjz-steps-home') && matchMedia('(min-width:761px)').matches){
      if(trigger.nextElementSibling?.id==='stepPanelInline'){
        trigger.nextElementSibling.remove();
        trigger.setAttribute('aria-expanded','false');
        return;
      }
      trigger.setAttribute('aria-expanded','true');
      panel=document.createElement('section');
      panel.id='stepPanelInline';
      panel.className='fjz-step-panel fjz-steps-inline';
      panel.setAttribute('aria-label','Registro de pasos diarios');
      trigger.after(panel);
    }else{
      showModal('<div class="modal-head"><div><h3>'+(coach?'Pasos de '+esc(name):'Pasos diarios')+
      '</h3></div><button class="btn step-close" type="button" aria-label="Cerrar pasos" onclick="closeModal()">×</button></div>'+
      '<section id="stepPanel" class="fjz-step-panel"><p role="status">Cargando pasos…</p></section>');
      panel=document.getElementById('stepPanel');
    }
    async function load(){
      panel.innerHTML='<p role="status">Cargando pasos…</p>';
      try{
        const [target,logs]=await Promise.all([
          supabaseClient.from('step_targets').select('target').eq('athlete_id',id).maybeSingle(),
          supabaseClient.from('daily_steps').select('day,steps').eq('athlete_id',id)
            .gte('day',days[0].toISOString().slice(0,10)).lte('day',day)
        ]);
        if(target.error||logs.error)throw new Error('Steps unavailable');
        if(panel.isConnected)render(panel,context,target.data?.target,logs.data||[]);
      }catch{
        if(!panel.isConnected)return;
        panel.innerHTML='<p role="status">No se pudieron cargar los pasos.</p><button type="button" class="btn">Reintentar</button>';
        panel.querySelector('button').onclick=load;
      }
    }
    load();
  }
  window.openDailySteps=openSteps;
})();
