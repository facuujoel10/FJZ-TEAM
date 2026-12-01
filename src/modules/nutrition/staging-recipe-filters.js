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
    ['Meriendas',r=>/^meriendas?$/.test(normalize(r.category))],
    ['Saladas',r=>matches(r,/\bsaladas?\b/)||/^(almuerzo|cena)$/.test(normalize(r.category))]
  ];
  const bar=document.createElement('div');
  bar.id='v71RecipeShortcuts';
  bar.className='v71-recipe-shortcuts';
  bar.setAttribute('aria-label','Filtros rápidos de recetas');
  let active=0;

  function refresh(){
    const q=normalize(search.value);
    const selected=normalize(category.value);
    const rows=recipeCacheV70.filter(r=>{
      const ingredients=(r.ingredients||[]).map(x=>typeof x==='object'?Object.values(x||{}).join(' '):x);
      const searchable=normalize([r.title,r.description,r.category,...ingredients,...(r.tags||[])].join(' '));
      return filters[active][1](r)&&(!selected||normalize(r.category)===selected)&&q.split(/\s+/).every(term=>searchable.includes(term));
    });
    grid.innerHTML=rows.length?rows.map(recipeCardV70).join(''):'<div class="empty">No encontré recetas con ese filtro.</div>';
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
