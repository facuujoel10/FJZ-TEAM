// Replaces the historical shortcuts that compared meal categories with dessert types.
function injectRecipeShortcutsV71(){
  const grid=el('v70RecipeGrid');
  const search=el('v70RecipeSearch');
  const category=el('v70RecipeCategory');
  const toolbar=search?.closest('.v70-recipe-toolbar');
  if(!grid||!category||!toolbar||el('v71RecipeShortcuts'))return;

  const normalize=normalizeTextV70;
  const matches=(recipe, pattern)=>pattern.test(normalize([recipe.title, ...(recipe.tags||[])].join(' ')));
  const filters=[
    ['Todas',()=>true],
    ['Budines',r=>matches(r,/\bbudin(es)?\b/)],
    ['Tortas',r=>matches(r,/\btortas?\b/)],
    ['Muffins',r=>matches(r,/\bmuffins?\b/)],
    ['Postres',r=>normalize(r.category)==='postre'||normalize(r.category)==='postres'],
    ['Dulces',r=>matches(r,/\bdulces?\b/)||/^postres?$/.test(normalize(r.category))],
    ['Desayunos',r=>normalize(r.category)==='desayuno'],
    ['Almuerzos',r=>normalize(r.category)==='almuerzo'],
    ['Cenas',r=>normalize(r.category)==='cena'],
    ['Meriendas',r=>/^meriendas?$/.test(normalize(r.category))],
    ['Saladas',r=>matches(r,/\bsaladas?\b/)||/^(almuerzo|cena)$/.test(normalize(r.category))]
  ];
  const bar=document.createElement('div');
  bar.id='v71RecipeShortcuts';
  bar.className='v71-recipe-shortcuts';
  bar.setAttribute('aria-label','Filtros rápidos de recetas');
  let active=0;

  const macroFields=[
    ['kcal_per_serving','kcal','kcal',70],
    ['protein_g','protein_g','g de proteína',7],
    ['carbs_g','carbs_g','g de carbos',10],
    ['fat_g','fat_g','g de grasas',6]
  ];
  const number=new Intl.NumberFormat('es-AR',{maximumFractionDigits:1});
  const signed=new Intl.NumberFormat('es-AR',{maximumFractionDigits:1,signDisplay:'exceptZero'});
  const plan=nutritionCache.plan;
  const meals=plan?.athlete_id===nutritionAthleteId()&&plan?.active!==false?plan?.plan?.meals:[];
  const references=(Array.isArray(meals)?meals:[]).flatMap(meal=>(
    (meal.options||[]).filter(option=>option.items?.length).map((option,index)=>({
      meal:meal.name||'Comida',option:option.name||'Opción '+(index+1),totals:nutritionOptionTotals(option)
    })).filter(ref=>ref.totals.kcal>0)
  ));
  let compare=null,comparison=null;
  if(references.length){
    comparison=document.createElement('section');
    comparison.className='fjz-recipe-compare';
    comparison.innerHTML='<label for="fjzRecipeCompare">Compará con tu plan</label>'+
      '<select id="fjzRecipeCompare" class="input"><option value="">Elegí una comida de tu plan</option></select>'+
      '<p class="muted tiny" role="status">Compará una porción con los macros de la opción indicada por tu coach.</p>';
    compare=comparison.querySelector('select');
    references.forEach((ref,index)=>compare.add(new Option(ref.meal+' · '+ref.option,String(index))));
    toolbar.before(comparison);
    compare.onchange=()=>{
      active=0;
      category.value='';
      refresh();
    };
  }
  function comparisonFor(recipe,reference){
    const gaps=macroFields.map(([key,target,unit,minimum])=>{
      const value=recipe[key];
      if(value==null||value===''||!Number.isFinite(Number(value)))return null;
      const goal=reference.totals[target];
      const delta=Number(value)-goal;
      return {delta,unit,ratio:Math.abs(delta)/Math.max(minimum,goal*.2)};
    });
    if(gaps.some(gap=>gap===null))return {score:Infinity,details:'Macros incompletos para comparar'};
    const close=gaps.every(gap=>gap.ratio<=1);
    return {
      score:gaps.reduce((sum,gap)=>sum+gap.ratio,0),
      details:(close?'Macros parecidos':'Diferencia por porción')+' · '+gaps.map(gap=>signed.format(gap.delta)+' '+gap.unit).join(' · ')
    };
  }
  function refresh(){
    const q=normalize(search.value);
    const selected=normalize(category.value);
    const reference=compare?.value?references[Number(compare.value)]:null;
    const rows=recipeCacheV70.filter(r=>{
      const ingredients=(r.ingredients||[]).map(x=>typeof x==='object'?Object.values(x||{}).join(' '):x);
      const searchable=normalize([r.title,r.description,r.category,...ingredients,...(r.tags||[])].join(' '));
      return filters[active][1](r)&&(!selected||normalize(r.category)===selected)&&q.split(/\s+/).every(term=>searchable.includes(term));
    });
    let cards=rows.map(recipe=>({recipe,match:reference?comparisonFor(recipe,reference):null}));
    if(reference){
      cards.sort((a,b)=>a.match.score-b.match.score);
      comparison.querySelector('p').textContent='Tu opción aporta '+macroFields.map(([,key,unit])=>number.format(reference.totals[key])+' '+unit).join(' · ')+'. Las recetas se ordenan por similitud de macros.';
    }else if(comparison){
      comparison.querySelector('p').textContent='Compará una porción con los macros de la opción indicada por tu coach.';
    }
    grid.innerHTML=cards.length?cards.map(({recipe,match})=>recipeCardV70(recipe).replace(
      '</h4>','</h4>'+(match?'<p class="fjz-recipe-delta">'+esc(match.details)+'</p>':'')
    )).join(''):'<div class="empty">No encontré recetas con ese filtro.</div>';
    Array.from(bar.children).forEach((button,index)=>button.setAttribute('aria-pressed',String(index===active&&!selected)));
  }
  filters.forEach(([label],index)=>{
    const button=document.createElement('button');
    button.type='button';
    button.className='btn small';
    button.textContent=label;
    button.onclick=()=>{
      active=index;
      search.value='';
      category.value='';
      refresh();
    };
    bar.append(button);
  });
  search.oninput=refresh;
  category.onchange=()=>{active=0;refresh()};
  toolbar.insertAdjacentElement('afterend',bar);
  refresh();
}
