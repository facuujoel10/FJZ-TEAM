(()=>{
  const legacySaveDay=window.saveDay;
  const baseEditDay=window.editDay;
  let editing=null;
  let saving=false;

  window.editDay=function(index){
    if(saving)return;
    const athlete=student();
    editing={athleteId:athlete?.id,dayId:athlete?.days?.[index]?.id};
    return baseEditDay.apply(this,arguments);
  };
  editDay=window.editDay;

  window.saveDay=async function(index){
    if(!cloudEnabled||currentProfile?.role!=='coach')return legacySaveDay.apply(this,arguments);
    if(saving)return;
    const target=editing;
    const athlete=student();
    const cloudId=cloudAthletes.get(athlete?.id)?.id;
    const nameInput=el('dName');
    const musclesInput=el('dMuscles');
    const name=nameInput?.value.trim();
    const muscles=musclesInput?.value.trim()||'';
    if(!cloudId||target?.athleteId!==athlete?.id||!target?.dayId||!name||name.length>160||muscles.length>250){
      toast('Revisá el nombre y los grupos musculares de este día.');
      return;
    }
    const button=el('modal')?.querySelector('button[onclick^="saveDay("]');
    saving=true;
    if(button)button.disabled=true;
    try{
      const {data,error}=await supabaseClient.rpc('rename_athlete_routine_day',{
        p_athlete_id:cloudId,p_day_id:target.dayId,p_name:name,p_muscles:muscles
      });
      if(error)throw error;
      if(data?.id!==target.dayId||data.name!==name||data.muscles!==muscles){
        throw new Error('La nube no confirmó el cambio de la rutina.');
      }
      const targetStudent=state.students.find(row=>row.id===target.athleteId);
      const localDay=targetStudent?.days?.find(day=>day.id===target.dayId);
      if(localDay)Object.assign(localDay,{name:data.name,muscles:data.muscles});
      if(el('dName')===nameInput)closeModal();
      render();
      window.__fjzQuickSavedV264?.('Rutina guardada');
    }catch(error){
      toast(error?.message||'No se pudo confirmar el cambio de la rutina.');
    }finally{
      saving=false;
      if(button)button.disabled=false;
    }
  };
  saveDay=window.saveDay;
})();
