import base64
import pathlib
import re
import urllib.request
import urllib.parse
import os

PINNED_SOURCE = pathlib.Path("base/team-fjz-source-v20.7.html")
PRODUCTION_SUPABASE_URL = "https://cujipwacwwpejhqjhnkr.supabase.co"
PRODUCTION_SUPABASE_REF = "cujipwacwwpejhqjhnkr"
PRODUCTION_SUPABASE_PUBLISHABLE_KEY = "sb_publishable_TWE-dICHv3QemUtM302CTg_8i2zVx3G"
DEV_SENTINEL = pathlib.Path(".team-fjz-development")
STAGING_SENTINEL = pathlib.Path(".team-fjz-staging")
STAGING_BACKEND_URL = "https://ztopsjzvxuvfsrqdhtvz.supabase.co"
RAW_APP_ENV = os.environ.get("TEAM_FJZ_ENV", "").strip().lower()
RELEASE_BUILD = RAW_APP_ENV == "production" and os.environ.get("TEAM_FJZ_RELEASE_BUILD") == "1"

# V22 development branch is fail-closed: an explicit non-production
# environment is mandatory while the branch sentinel exists.
if DEV_SENTINEL.exists() and not RELEASE_BUILD:
    if not RAW_APP_ENV:
        raise RuntimeError(
            "TEAM FJZ V22 dev guard: TEAM_FJZ_ENV must be explicitly set "
            "to development or test."
        )
    if RAW_APP_ENV not in {"development", "test"} and not (RAW_APP_ENV == "staging" and STAGING_SENTINEL.exists()):
        raise RuntimeError(
            "TEAM FJZ V22 dev guard: this development branch refuses "
            f"TEAM_FJZ_ENV={RAW_APP_ENV!r}."
        )

APP_ENV = RAW_APP_ENV or "production"

if APP_ENV not in {"production", "staging", "staging-local", "development", "test"}:
    raise RuntimeError(f"TEAM FJZ safety guard: unknown TEAM_FJZ_ENV={APP_ENV!r}")

if not PINNED_SOURCE.exists():
    raise RuntimeError(
        "TEAM FJZ reproducible-build guard: pinned base source is missing: "
        f"{PINNED_SOURCE}"
    )

# Reproducible baseline: builds start from the exact V20.7 base stored in Git.
# We no longer fetch a mutable Edge Function during the build.
html = PINNED_SOURCE.read_text(encoding="utf-8")

if APP_ENV == "staging-local":
    # Safe zero-cost staging: cloud access is deliberately disabled.
    # The final staging guard patch forces local synthetic/demo state.
    url_pattern = r"const DEFAULT_SUPABASE_URL='[^']+';"
    key_pattern = r"const DEFAULT_SUPABASE_KEY='[^']+';"
    html, url_count = re.subn(
        url_pattern,
        "const DEFAULT_SUPABASE_URL='https://staging-local.invalid';",
        html,
        count=1,
    )
    html, key_count = re.subn(
        key_pattern,
        "const DEFAULT_SUPABASE_KEY='staging-local-cloud-disabled';",
        html,
        count=1,
    )
    if url_count != 1 or key_count != 1:
        raise RuntimeError(
            "TEAM FJZ staging-local guard: expected exactly one Supabase URL/key constant."
        )
elif APP_ENV != "production":
    staging_url = os.environ.get("TEAM_FJZ_SUPABASE_URL", "").strip().rstrip("/")
    staging_key = os.environ.get("TEAM_FJZ_SUPABASE_PUBLISHABLE_KEY", "").strip()

    if not staging_url or not staging_key:
        raise RuntimeError(
            "TEAM FJZ staging guard: non-production cloud builds require "
            "TEAM_FJZ_SUPABASE_URL and TEAM_FJZ_SUPABASE_PUBLISHABLE_KEY."
        )

    prod_markers = (
        PRODUCTION_SUPABASE_URL,
        PRODUCTION_SUPABASE_REF,
        PRODUCTION_SUPABASE_PUBLISHABLE_KEY,
    )
    candidate = staging_url + "\n" + staging_key
    if any(marker and marker in candidate for marker in prod_markers):
        raise RuntimeError(
            "TEAM FJZ dev guard: production Supabase configuration detected."
        )

    if APP_ENV == "staging":
        if not STAGING_SENTINEL.exists() or staging_url != STAGING_BACKEND_URL:
            raise RuntimeError("TEAM FJZ staging guard: only the isolated V22 staging Supabase project is allowed.")
        if not staging_key.startswith(("sb_publishable_", "eyJ")):
            raise RuntimeError("TEAM FJZ staging guard: use only a frontend publishable/anon key, never a secret or service-role key.")

    if APP_ENV in {"development", "test"}:
        parsed = urllib.parse.urlparse(staging_url)
        if parsed.hostname not in {"127.0.0.1", "localhost"}:
            raise RuntimeError(
                "TEAM FJZ V22 dev guard: development/test must use local "
                "Supabase on 127.0.0.1 or localhost."
            )
        if parsed.scheme not in {"http", "https"}:
            raise RuntimeError("TEAM FJZ V22 dev guard: invalid local Supabase URL.")
        if ".supabase.co" in staging_url.lower():
            raise RuntimeError(
                "TEAM FJZ V22 dev guard: hosted Supabase is forbidden in development."
            )

    url_pattern = r"const DEFAULT_SUPABASE_URL='[^']+';"
    key_pattern = r"const DEFAULT_SUPABASE_KEY='[^']+';"
    html, url_count = re.subn(
        url_pattern,
        "const DEFAULT_SUPABASE_URL=" + repr(staging_url) + ";",
        html,
        count=1,
    )
    html, key_count = re.subn(
        key_pattern,
        "const DEFAULT_SUPABASE_KEY=" + repr(staging_key) + ";",
        html,
        count=1,
    )
    if url_count != 1 or key_count != 1:
        raise RuntimeError(
            "TEAM FJZ staging guard: expected exactly one Supabase URL/key "
            "constant in the pinned base."
        )

OUT = pathlib.Path("public")
OUT.mkdir(parents=True, exist_ok=True)

if "<!doctype html" not in html.lower() or "TEAM FJZ" not in html:
    raise RuntimeError("La fuente de TEAM FJZ no devolvió la aplicación esperada.")

# V8.4: misma aplicación V8.3, con ajustes finales de publicación/PWA.
html = html.replace("TEAM FJZ V8.3", "TEAM FJZ V8.4")
html = html.replace("// ===== TEAM FJZ V8.3", "// ===== TEAM FJZ V8.4")
html = html.replace("/* TEAM FJZ V8.3", "/* TEAM FJZ V8.4")
html = html.replace(
    "<link rel=\"manifest\" href=\"./manifest.json\">",
    "<link rel=\"manifest\" href=\"./manifest.json\">\n"
    "<link rel=\"apple-touch-icon\" href=\"./icon-v84.webp\">\n"
    "<meta name=\"format-detection\" content=\"telephone=no\">"
)

# Ajustes finales de producción.
# Elimina el registro antiguo duplicado del service worker; se conserva registerPwaV82().
html = html.replace(
    "if('serviceWorker' in navigator && location.protocol.startsWith('http'))window.addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}));",
    ""
)

# Todos los iconos/runtime apuntan al asset versionado para evitar caché vieja.
html = html.replace("icon.webp", "icon-v84.webp")

# El alta pública es únicamente para alumnos. El perfil Coach existente se mantiene.
html = html.replace(
    '<label class="tiny muted">Tipo de cuenta<select id="authRole" class="input"><option value="coach">Coach</option><option value="student">Alumno</option></select></label>',
    '<input id="authRole" type="hidden" value="student"><div class="card" style="padding:10px 12px"><strong>Cuenta de alumno</strong><div class="muted tiny">El acceso Coach se administra de forma privada.</div></div>'
)
html = html.replace(
    "const full_name=el('authName').value.trim(),role=el('authRole').value,email=el('authEmail').value.trim(),password=el('authPass').value;",
    "const full_name=el('authName').value.trim(),role='student',email=el('authEmail').value.trim(),password=el('authPass').value;"
)

# Extrae el logo WebP embebido para usarlo como icono PWA.
icons = re.findall(r"data:image/webp;base64,([A-Za-z0-9+/=]+)", html)
if icons:
    logo_b64 = max(icons, key=len)
    icon_bytes = base64.b64decode(logo_b64)
    if len(icon_bytes) < 1000:
        raise RuntimeError("El icono TEAM FJZ encontrado es demasiado pequeño.")
    (OUT / "icon-v84.webp").write_bytes(icon_bytes)
else:
    raise RuntimeError("No se encontró el icono TEAM FJZ embebido.")

if APP_ENV in {"development", "test"}:
    html = html.replace(
        "</head>",
        f'<meta name="fjz-environment" content="{APP_ENV}">\n</head>',
        1,
    )

(OUT / "index.html").write_text(html, encoding="utf-8")

manifest = """{
  "name": "TEAM FJZ",
  "short_name": "TEAM FJZ",
  "description": "Coaching de entrenamiento, seguimiento, nutrición y progreso.",
  "start_url": "./",
  "scope": "./",
  "display": "standalone",
  "background_color": "#08080a",
  "theme_color": "#0a0a0c",
  "orientation": "portrait-primary",
  "icons": [
    {
      "src": "./icon-v84.webp",
      "sizes": "any",
      "type": "image/webp",
      "purpose": "any maskable"
    }
  ]
}
"""
(OUT / "manifest.json").write_text(manifest, encoding="utf-8")

sw = """const CACHE='team-fjz-v8-4';
const ASSETS=['./','./index.html','./manifest.json','./icon-v84.webp'];

self.addEventListener('install',event=>{
  event.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).catch(()=>{}));
  self.skipWaiting();
});

self.addEventListener('activate',event=>{
  event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))));
  self.clients.claim();
});

self.addEventListener('fetch',event=>{
  const req=event.request;
  if(req.method!=='GET') return;
  const url=new URL(req.url);
  if(url.origin!==self.location.origin) return;
  if(req.mode==='navigate'){
    event.respondWith(
      fetch(req).then(res=>{
        if(res.ok){
          const copy=res.clone();
          caches.open(CACHE).then(c=>c.put('./index.html',copy)).catch(()=>{});
        }
        return res;
      }).catch(()=>caches.match('./index.html'))
    );
    return;
  }
  event.respondWith(caches.match(req).then(hit=>hit||fetch(req)));
});
"""
(OUT / "sw.js").write_text(sw, encoding="utf-8")

print("TEAM FJZ V8.4 lista para publicar:", len(html), "bytes")


# Producción cerrada: un alumno registrado no accede a la app hasta vincular el código del coach.
html = html.replace(
    "function startLocalV4(){cloudEnabled=false;currentUser=null;currentProfile=null;hideGate();setCloudStatus('', 'Local');render()}",
    "function startLocalV4(){showAuthGate('login','El modo local está deshabilitado. Ingresá con tu cuenta TEAM FJZ.');}"
)

html = html.replace(
    "if(!data){data={id:currentUser.id,full_name:currentUser.user_metadata?.full_name||'',role:currentUser.user_metadata?.role==='coach'?'coach':'student'}}",
    "if(!data){data={id:currentUser.id,full_name:currentUser.user_metadata?.full_name||'',role:'student'}}"
)

html = html.replace(
    "if(!linked){showClaimGate();return}",
    "if(!linked){linkedAthleteId=null;cloudAthletes=new Map();cloudApplying=true;window.__fjzCloudApplying=true;state={version:5,selectedStudentId:'',templates:state.templates?.length?state.templates:clone(initialState.templates),students:[]};localStorage.setItem('fjz_v4_state',JSON.stringify(state));cloudApplying=false;window.__fjzCloudApplying=false;showClaimGate();return}"
)

html = html.replace(
    '<div style="display:flex;justify-content:space-between;gap:8px;margin-top:14px"><button class="btn ghost small" onclick="showCloudConfigForm()">Configurar nube</button><button class="btn ghost small" onclick="startLocalV4()">Modo local</button></div>',
    '<div class="muted micro" style="margin-top:14px;text-align:center">Acceso privado TEAM FJZ · Los alumnos necesitan un código de vinculación del coach.</div>'
)

html = html.replace(
    "<p>Pedile a tu coach el código de invitación que aparece dentro de tu ficha de TEAM FJZ.</p>",
    "<p>Tu cuenta fue creada correctamente. Para entrar a TEAM FJZ necesitás el código de vinculación que te entrega tu coach.</p><div class=\"card\" style=\"padding:10px 12px;margin:10px 0\"><strong>Acceso bloqueado hasta vincular</strong><div class=\"muted tiny\">Sin un código válido no se cargan rutinas, nutrición, progreso, agenda ni datos de alumnos.</div></div>"
)


# V8.5: eliminación de alumnos desde Coach + realtime más estable para reducir parpadeos/lag.
html = html.replace(
    "if(Date.now()-cloudLastWrite<1200)return;",
    "if(Date.now()-cloudLastWrite<3000)return;"
)
html = html.replace(
    "cloudRefreshTimer=setTimeout(refreshCloudFromRealtime,500)",
    "cloudRefreshTimer=setTimeout(refreshCloudFromRealtime,900)"
)

html = re.sub(
    r"function studentRows\(arr\)\{return arr\.map\(s=>`.*?`\)\.join\(''\)\}",
    """function studentRows(arr){return arr.map(s=>`<div class="student-row"><div class="student-main"><div class="avatar">${esc(s.name.slice(0,2).toUpperCase())}</div><div><strong>${esc(s.name)}</strong><div class="muted tiny">${esc(s.goal)}</div></div></div><div><strong>${adherence(s)}%</strong><div class="muted tiny">Adherencia</div></div><div><strong>${fmtDate(s.lastWorkout)}</strong><div class="muted tiny">Último entreno</div></div><div>${badge(statusFor(s))}</div><div class="pill-row" style="justify-content:flex-end"><button class="btn small" onclick="openStudent('${s.id}')">Abrir</button><button class="btn small" style="border-color:rgba(255,31,47,.55);color:#ff7a84" onclick="deleteStudentCloud('${s.id}')">Eliminar</button></div></div>`).join('')}""",
    html,
    count=1,
    flags=re.S
)

delete_fn = r"""
async function deleteStudentCloud(id){
  const s=state.students.find(x=>x.id===id);
  const row=cloudAthletes.get(id);
  if(!s||!row){toast('No se encontró el alumno en la nube');return}
  if(!confirm('¿Eliminar a '+s.name+' de TEAM FJZ? Se borrarán su ficha, rutina, registros, nutrición, check-ins y acceso.'))return;
  if(!confirm('Esta acción es definitiva. ¿Confirmás eliminar al alumno?'))return;
  try{
    setCloudStatus('syncing','Eliminando');
    const {error}=await supabaseClient.rpc('delete_my_athlete',{p_athlete:row.id});
    if(error)throw error;
    cloudAthletes.delete(id);
    state.students=state.students.filter(x=>x.id!==id);
    state.selectedStudentId=state.students[0]?.id||'';
    localStorage.setItem('fjz_v4_state',JSON.stringify(state));
    coachTab='dashboard';
    coachStudentTab='summary';
    render();
    setCloudStatus('online','En nube');
    toast('Alumno eliminado');
  }catch(e){
    console.error(e);
    setCloudStatus('error','Error');
    alert('No se pudo eliminar el alumno. Probá de nuevo.');
  }
}
"""
html = html.replace("function openStudent(id){", delete_fn + "\nfunction openStudent(id){", 1)

html = re.sub(
    r"async function refreshCloudFromRealtime\(\)\{.*?\}\nfunction setupRealtime\(\)",
    r"""async function refreshCloudFromRealtime(){
  if(!cloudEnabled||!currentProfile)return;
  if(window.__fjzRtBusy){window.__fjzRtQueued=true;return}
  window.__fjzRtBusy=true;
  try{
    cloudApplying=true;window.__fjzCloudApplying=true;
    if(currentProfile.role==='coach'){
      await loadCoachCloud();
    }else{
      const linked=await loadStudentCloud();
      if(!linked){
        linkedAthleteId=null;
        cloudAthletes=new Map();
        state={version:5,selectedStudentId:'',templates:state.templates?.length?state.templates:clone(initialState.templates),students:[]};
        localStorage.setItem('fjz_v4_state',JSON.stringify(state));
        cloudApplying=false;window.__fjzCloudApplying=false;
        showClaimGate('Tu acceso no está vinculado. Pedile un nuevo código a tu coach.');
        setCloudStatus('online','En nube');
        return;
      }
    }
    cloudApplying=false;window.__fjzCloudApplying=false;
    render();
    setCloudStatus('online','Actualizado');
  }catch(e){
    cloudApplying=false;window.__fjzCloudApplying=false;
    console.error(e);
  }finally{
    window.__fjzRtBusy=false;
    if(window.__fjzRtQueued){
      window.__fjzRtQueued=false;
      clearTimeout(window.__fjzRtQueueTimer);
      window.__fjzRtQueueTimer=setTimeout(()=>refreshCloudFromRealtime(),900);
    }
  }
}
function setupRealtime()""",
    html,
    count=1,
    flags=re.S
)


# FINAL_REWRITE_V85: las transformaciones añadidas arriba deben persistirse después de aplicarse.
(OUT / "index.html").write_text(html, encoding="utf-8")
print("TEAM FJZ V8.5 final:", len(html), "bytes")


# V8.6 final patch
exec(compile(open("v86_patch.py", encoding="utf-8").read(), "v86_patch.py", "exec"))


# V8.7 final UI polish
exec(compile(open("v87_patch.py", encoding="utf-8").read(), "v87_patch.py", "exec"))


# V8.8 final fixes
exec(compile(open("v88_patch.py", encoding="utf-8").read(), "v88_patch.py", "exec"))


# V9.4 nutrition + tracking
exec(compile(open("v94_nutrition_tracking.py", encoding="utf-8").read(), "v94_nutrition_tracking.py", "exec"))

# V9.4 training guidance
exec(compile(open("v94_training.py", encoding="utf-8").read(), "v94_training.py", "exec"))

# V9.6 professional alerts
exec(compile(open("v96_alerts.py", encoding="utf-8").read(), "v96_alerts.py", "exec"))

# V9.7 migrated profile metadata
exec(compile(open("v97_migration_profiles.py", encoding="utf-8").read(), "v97_migration_profiles.py", "exec"))

# V9.8 precision UI polish
exec(compile(open("v98_ui_precision.py", encoding="utf-8").read(), "v98_ui_precision.py", "exec"))

# V9.9 full audit
exec(compile(open("v99_full_audit.py", encoding="utf-8").read(), "v99_full_audit.py", "exec"))

# V10.0 consolidated core cleanup
exec(compile(open("v100_core_cleanup.py", encoding="utf-8").read(), "v100_core_cleanup.py", "exec"))

# V10.0 remove superseded legacy layers
exec(compile(open("v100_post_cleanup.py", encoding="utf-8").read(), "v100_post_cleanup.py", "exec"))

# V10.4 exact repetition schemes
exec(compile(open("v104_rep_scheme.py", encoding="utf-8").read(), "v104_rep_scheme.py", "exec"))

# V10.5 Ariel historical routine import
exec(compile(open("v105_ariel_routine.py", encoding="utf-8").read(), "v105_ariel_routine.py", "exec"))

# V10.6 allow partial workout session saves
exec(compile(open("v106_partial_sessions.py", encoding="utf-8").read(), "v106_partial_sessions.py", "exec"))

# V11.0 method loads + coach intelligence + final polish
exec(compile(open("v110_final_polish.py", encoding="utf-8").read(), "v110_final_polish.py", "exec"))


# V11.1 production release cleanup
exec(compile(open("v111_release_cleanup.py", encoding="utf-8").read(), "v111_release_cleanup.py", "exec"))


# V11.2 synchronization hardening
exec(compile(open("v112_sync_hardening.py", encoding="utf-8").read(), "v112_sync_hardening.py", "exec"))


# V11.3 exercise ordering and descriptions
exec(compile(open("v113_exercise_order_descriptions.py", encoding="utf-8").read(), "v113_exercise_order_descriptions.py", "exec"))


# V11.4 editable student profiles
exec(compile(open("v114_editable_student_profiles.py", encoding="utf-8").read(), "v114_editable_student_profiles.py", "exec"))


# V11.5 student profile height editing
exec(compile(open("v115_student_profile_height.py", encoding="utf-8").read(), "v115_student_profile_height.py", "exec"))


# V11.6 student avatar fix
exec(compile(open("v116_student_avatar_fix.py", encoding="utf-8").read(), "v116_student_avatar_fix.py", "exec"))


# V11.7 remove duplicate student profile UI
exec(compile(open("v117_profile_dedup.py", encoding="utf-8").read(), "v117_profile_dedup.py", "exec"))


# V11.8 audit cleanup
exec(compile(open("v118_audit_cleanup.py", encoding="utf-8").read(), "v118_audit_cleanup.py", "exec"))


# V11.9 hard profile dedup + PWA refresh
exec(compile(open("v119_profile_hard_dedup.py", encoding="utf-8").read(), "v119_profile_hard_dedup.py", "exec"))


# V12.0 progress photo replace/delete
exec(compile(open("v120_progress_photo_manage.py", encoding="utf-8").read(), "v120_progress_photo_manage.py", "exec"))


# V12.2 scheduled check-ins and payment tracking
exec(compile(open("v122_followups_payments.py", encoding="utf-8").read(), "v122_followups_payments.py", "exec"))


# V12.3 consolidate coach alert center
exec(compile(open("v123_alert_center_cleanup.py", encoding="utf-8").read(), "v123_alert_center_cleanup.py", "exec"))


# V12.4 coach admin visibility + manual alerts + release fix
exec(compile(open("v124_coach_admin.py", encoding="utf-8").read(), "v124_coach_admin.py", "exec"))


# V12.5 render/performance consolidation
exec(compile(open("v125_render_optimization.py", encoding="utf-8").read(), "v125_render_optimization.py", "exec"))


# V12.6 stable layout + profile first
exec(compile(open("v126_stable_layout.py", encoding="utf-8").read(), "v126_stable_layout.py", "exec"))


# V13.0 canonical profile persistence
exec(compile(open("v130_profile_persistence.py", encoding="utf-8").read(), "v130_profile_persistence.py", "exec"))

# V13.1 profile integrity
exec(compile(open("v131_profile_integrity.py", encoding="utf-8").read(), "v131_profile_integrity.py", "exec"))

# V13.2 Coach Assistant 360 + realtime batching
exec(compile(open("v132_assistant_realtime_audit.py", encoding="utf-8").read(), "v132_assistant_realtime_audit.py", "exec"))

# V13.3 platform-standard PWA icons
exec(compile(open("v133_pwa_icons.py", encoding="utf-8").read(), "v133_pwa_icons.py", "exec"))

# V13.6 final nutrition + render/data stability
exec(compile(open("v136_final_stability.py", encoding="utf-8").read(), "v136_final_stability.py", "exec"))

# V13.7 method tracking + desktop stability
exec(compile(open("v137_method_tracking_stability.py", encoding="utf-8").read(), "v137_method_tracking_stability.py", "exec"))

# V13.8 stable nutrition habits guide
exec(compile(open("v138_nutrition_habits_guide.py", encoding="utf-8").read(), "v138_nutrition_habits_guide.py", "exec"))

# V14.0 consolidated runtime / final optimization
exec(compile(open("v140_consolidated_runtime.py", encoding="utf-8").read(), "v140_consolidated_runtime.py", "exec"))

# V14.3 final interaction QA
exec(compile(open("v143_interaction_qa.py", encoding="utf-8").read(), "v143_interaction_qa.py", "exec"))

# V14.4 stretching / mobility library
exec(compile(open("v144_stretching_library.py", encoding="utf-8").read(), "v144_stretching_library.py", "exec"))

# V14.5 workout draft autosave / resume
exec(compile(open("v145_workout_autosave.py", encoding="utf-8").read(), "v145_workout_autosave.py", "exec"))

# V14.6 render stability / background refresh guard
exec(compile(open("v146_render_stability.py", encoding="utf-8").read(), "v146_render_stability.py", "exec"))

# V14.7 coach-programmed routine authority
exec(compile(open("v147_program_authority.py", encoding="utf-8").read(), "v147_program_authority.py", "exec"))

# V14.8 coach/student session deletion
exec(compile(open("v148_session_delete.py", encoding="utf-8").read(), "v148_session_delete.py", "exec"))

# V14.9 clearer progress metrics / audited release
exec(compile(open("v149_progress_clarity.py", encoding="utf-8").read(), "v149_progress_clarity.py", "exec"))

# V15.1 bodyweight / weighted / assisted load modes + mixed-exercise hardening
exec(compile(open("v150_bodyweight_load_modes.py", encoding="utf-8").read(), "v150_bodyweight_load_modes.py", "exec"))

# V15.1 full audit hardening / single-save editor
exec(compile(open("v151_audit_hardening.py", encoding="utf-8").read(), "v151_audit_hardening.py", "exec"))

# V15.2 routine day deletion
exec(compile(open("v152_day_delete.py", encoding="utf-8").read(), "v152_day_delete.py", "exec"))

# V15.3 nutrition calculator / logging reliability
exec(compile(open("v153_nutrition_logging.py", encoding="utf-8").read(), "v153_nutrition_logging.py", "exec"))

# V15.4 interactive weekly check-in scores
exec(compile(open("v154_checkin_scores.py", encoding="utf-8").read(), "v154_checkin_scores.py", "exec"))

# V15.5 mobile modal / exercise editor scroll fix
exec(compile(open("v155_modal_scroll_fix.py", encoding="utf-8").read(), "v155_modal_scroll_fix.py", "exec"))

# V15.6 tab interaction audit + calculator hardening
exec(compile(open("v156_interaction_calculator_audit.py", encoding="utf-8").read(), "v156_interaction_calculator_audit.py", "exec"))

# V15.7 compact check-in inputs
exec(compile(open("v157_compact_checkin.py", encoding="utf-8").read(), "v157_compact_checkin.py", "exec"))

# V15.8 fluid navigation / render stability
exec(compile(open("v158_fluid_navigation.py", encoding="utf-8").read(), "v158_fluid_navigation.py", "exec"))

# V15.9 mobile layout + check-in + render polish
exec(compile(open("v159_mobile_layout_checkin_render.py", encoding="utf-8").read(), "v159_mobile_layout_checkin_render.py", "exec"))

# V16.0 final simple check-in numeric inputs
exec(compile(open("v160_simple_checkin_inputs.py", encoding="utf-8").read(), "v160_simple_checkin_inputs.py", "exec"))

# V16.1 unified coach summary 360
exec(compile(open("v161_unified_coach_summary.py", encoding="utf-8").read(), "v161_unified_coach_summary.py", "exec"))

# V16.2 coach panel dedup + smart integrated guidance
exec(compile(open("v162_coach_panel_dedup_guidance.py", encoding="utf-8").read(), "v162_coach_panel_dedup_guidance.py", "exec"))

# V16.3 streamline coach summary identity
exec(compile(open("v163_summary_identity_cleanup.py", encoding="utf-8").read(), "v163_summary_identity_cleanup.py", "exec"))

# V16.4 agenda reliability + performance
exec(compile(open("v164_agenda_reliability.py", encoding="utf-8").read(), "v164_agenda_reliability.py", "exec"))

# V16.5 agenda hard reset / direct handlers
exec(compile(open("v165_agenda_hard_reset.py", encoding="utf-8").read(), "v165_agenda_hard_reset.py", "exec"))

# V16.6 explicit date reminders
exec(compile(open("v166_explicit_date_reminders.py", encoding="utf-8").read(), "v166_explicit_date_reminders.py", "exec"))

# V16.7 clean submitted check-in + full coach view
exec(compile(open("v167_checkin_cleanup_full_coach.py", encoding="utf-8").read(), "v167_checkin_cleanup_full_coach.py", "exec"))

# V17.0 consolidated coach/check-in runtime + dashboard polish
exec(compile(open("v170_consolidated_runtime.py", encoding="utf-8").read(), "v170_consolidated_runtime.py", "exec"))

# V17.3 safe summary dedup + payments navigation
exec(compile(open("v173_safe_summary_payments.py", encoding="utf-8").read(), "v173_safe_summary_payments.py", "exec"))

# V17.4 single canonical 360 + integrated coach assistant
exec(compile(open("v174_single_360_assistant.py", encoding="utf-8").read(), "v174_single_360_assistant.py", "exec"))

# V17.5 profile/layout + agenda attention + unified coach center
exec(compile(open("v175_profile_agenda_coach_center.py", encoding="utf-8").read(), "v175_profile_agenda_coach_center.py", "exec"))

# V17.6 mobile UX + measurement editing + grouped meals + nutrition cleanup
exec(compile(open("v176_mobile_tracking_meals_cleanup.py", encoding="utf-8").read(), "v176_mobile_tracking_meals_cleanup.py", "exec"))

# V17.7 mobile stability + reliable measurement editing
exec(compile(open("v177_mobile_stability_measurements.py", encoding="utf-8").read(), "v177_mobile_stability_measurements.py", "exec"))

# V17.8 final mobile/render audit + post-render consolidation
exec(compile(open("v178_final_mobile_render_audit.py", encoding="utf-8").read(), "v178_final_mobile_render_audit.py", "exec"))

# V17.9 compact mobile layout + check-in time + measurement editing
exec(compile(open("v179_compact_mobile_time_measure_edit.py", encoding="utf-8").read(), "v179_compact_mobile_time_measure_edit.py", "exec"))

# V18.0 visual stability + canonical navigation scroll
exec(compile(open("v180_visual_stability_navigation.py", encoding="utf-8").read(), "v180_visual_stability_navigation.py", "exec"))

# V18.1 tracking date-field symmetry
exec(compile(open("v181_tracking_date_symmetry.py", encoding="utf-8").read(), "v181_tracking_date_symmetry.py", "exec"))

# V18.2 geometry + coach dashboard polish
exec(compile(open("v182_geometry_dashboard_polish.py", encoding="utf-8").read(), "v182_geometry_dashboard_polish.py", "exec"))

# V18.3 student measurement scope + input alignment
exec(compile(open("v183_student_scope_input_alignment.py", encoding="utf-8").read(), "v183_student_scope_input_alignment.py", "exec"))

# V18.4 hard measurement isolation + exact date geometry
exec(compile(open("v184_hard_measure_isolation_date_geometry.py", encoding="utf-8").read(), "v184_hard_measure_isolation_date_geometry.py", "exec"))

# V18.5 production rendering/runtime optimization
exec(compile(open("v185_production_runtime_optimization.py", encoding="utf-8").read(), "v185_production_runtime_optimization.py", "exec"))

# V18.6 exact tracking field alignment
exec(compile(open("v186_exact_tracking_field_alignment.py", encoding="utf-8").read(), "v186_exact_tracking_field_alignment.py", "exec"))

# V18.7 strict 2-by-2 tracking geometry
exec(compile(open("v187_strict_paired_tracking_geometry.py", encoding="utf-8").read(), "v187_strict_paired_tracking_geometry.py", "exec"))

# V18.8 panel click scroll fix
exec(compile(open("v188_panel_click_scroll_fix.py", encoding="utf-8").read(), "v188_panel_click_scroll_fix.py", "exec"))

# V19.0 session save confirmation + alert badge geometry
exec(compile(open("v190_session_save_alert_badge_hardening.py", encoding="utf-8").read(), "v190_session_save_alert_badge_hardening.py", "exec"))

# V19.1 action geometry + overflow audit
exec(compile(open("v191_action_geometry_audit.py", encoding="utf-8").read(), "v191_action_geometry_audit.py", "exec"))

# V19.2 general stability / realtime / visual audit
exec(compile(open("v192_general_stability_audit.py", encoding="utf-8").read(), "v192_general_stability_audit.py", "exec"))

# V19.3 interaction persistence / modal protection
exec(compile(open("v193_interaction_persistence.py", encoding="utf-8").read(), "v193_interaction_persistence.py", "exec"))

# V19.4 final UI symmetry + functional audit
exec(compile(open("v194_final_ui_functional_audit.py", encoding="utf-8").read(), "v194_final_ui_functional_audit.py", "exec"))

# V19.5 routine method dedup + field geometry
exec(compile(open("v195_routine_method_geometry_fix.py", encoding="utf-8").read(), "v195_routine_method_geometry_fix.py", "exec"))

# V19.6 fresh workout loads + routine builder stability
exec(compile(open("v196_fresh_workout_routine_flow.py", encoding="utf-8").read(), "v196_fresh_workout_routine_flow.py", "exec"))

# V19.7 reviewed alert archival
exec(compile(open("v197_alert_archive_behavior.py", encoding="utf-8").read(), "v197_alert_archive_behavior.py", "exec"))

# V19.8 method panel persistence
exec(compile(open("v198_method_panel_persistence.py", encoding="utf-8").read(), "v198_method_panel_persistence.py", "exec"))

# V20.0 state/save/routine stability authority
exec(compile(open("v200_state_save_routine_stability.py", encoding="utf-8").read(), "v200_state_save_routine_stability.py", "exec"))

# V20.1 definitive workout save + empty load inputs
exec(compile(open("v201_definitive_workout_save.py", encoding="utf-8").read(), "v201_definitive_workout_save.py", "exec"))

# V20.3 terminal workout save flow
exec(compile(open("v203_terminal_workout_save.py", encoding="utf-8").read(), "v203_terminal_workout_save.py", "exec"))

# V20.4 terminal save + zero-jump reorder
exec(compile(open("v204_terminal_save_scroll_stability.py", encoding="utf-8").read(), "v204_terminal_save_scroll_stability.py", "exec"))

# V20.5 canonical workout completion + progress visuals
exec(compile(open("v205_canonical_workout_progress.py", encoding="utf-8").read(), "v205_canonical_workout_progress.py", "exec"))

# V20.6 fluidity/runtime audit
exec(compile(open("v206_fluidity_runtime_audit.py", encoding="utf-8").read(), "v206_fluidity_runtime_audit.py", "exec"))

# V20.7 confirmed session commit state machine
exec(compile(open("v207_confirmed_session_commit.py", encoding="utf-8").read(), "v207_confirmed_session_commit.py", "exec"))

# V20.8 consolidate superseded workout completion wrappers.
exec(compile(open("v208_workout_save_wrapper_consolidation.py", encoding="utf-8").read(), "v208_workout_save_wrapper_consolidation.py", "exec"))

# V20.9 consolidate superseded routine save/reorder authorities.
exec(compile(open("v209_routine_authority_consolidation.py", encoding="utf-8").read(), "v209_routine_authority_consolidation.py", "exec"))

# V20.10 consolidate duplicate alert realtime into the unified authority.
exec(compile(open("v210_alert_realtime_consolidation.py", encoding="utf-8").read(), "v210_alert_realtime_consolidation.py", "exec"))

# V20.11 delegate the original core realtime subscription to V13.2.
exec(compile(open("v211_core_realtime_delegation.py", encoding="utf-8").read(), "v211_core_realtime_delegation.py", "exec"))

# V20.12 delegate exercise feedback realtime to the unified authority.
exec(compile(open("v212_feedback_realtime_delegation.py", encoding="utf-8").read(), "v212_feedback_realtime_delegation.py", "exec"))

# V20.13 inventory the final realtime surface without behavior changes.
exec(compile(open("v213_nutrition_habit_realtime_delegation.py", encoding="utf-8").read(), "v213_nutrition_habit_realtime_delegation.py", "exec"))

# V20.14 delegate global music realtime to the unified authority.
exec(compile(open("v214_global_music_realtime_delegation.py", encoding="utf-8").read(), "v214_global_music_realtime_delegation.py", "exec"))

# V20.15 delegate V80 media/feedback realtime to the unified authority.
exec(compile(open("v215_v80_realtime_delegation.py", encoding="utf-8").read(), "v215_v80_realtime_delegation.py", "exec"))

# V20.16 delegate core nutrition realtime to the unified authority.
exec(compile(open("v216_core_nutrition_realtime_delegation.py", encoding="utf-8").read(), "v216_core_nutrition_realtime_delegation.py", "exec"))

# V20.17 delegate nutrition templates/revisions realtime to V13.2.
exec(compile(open("v217_nutrition_extra_realtime_delegation.py", encoding="utf-8").read(), "v217_nutrition_extra_realtime_delegation.py", "exec"))

# V20.18 delegate agenda realtime to the unified authority.
exec(compile(open("v218_agenda_realtime_delegation.py", encoding="utf-8").read(), "v218_agenda_realtime_delegation.py", "exec"))

# V20.19 consolidate profile render work into the V14 authority.
exec(compile(open("v219_profile_render_wrapper_consolidation.py", encoding="utf-8").read(), "v219_profile_render_wrapper_consolidation.py", "exec"))

# V20.20 consolidate V17.7 tracking repair wrappers into V19.2.
exec(compile(open("v220_tracking_repair_wrapper_consolidation.py", encoding="utf-8").read(), "v220_tracking_repair_wrapper_consolidation.py", "exec"))

# V20.21 remove the duplicate V11.9 profile cleanup render wrapper.
exec(compile(open("v221_general_repair_render_consolidation.py", encoding="utf-8").read(), "v221_general_repair_render_consolidation.py", "exec"))

# V20.22 integrate the V15.8 fluid render transaction into V17.8.
exec(compile(open("v222_fluid_render_transaction_consolidation.py", encoding="utf-8").read(), "v222_fluid_render_transaction_consolidation.py", "exec"))

# V20.23 professional visual foundation; CSS-only/runtime-topology neutral.
exec(compile(open("v223_professional_ui_foundation.py", encoding="utf-8").read(), "v223_professional_ui_foundation.py", "exec"))

# V20.24 professional student home using existing data/actions only.
exec(compile(open("v224_student_dashboard_pro.py", encoding="utf-8").read(), "v224_student_dashboard_pro.py", "exec"))

# V20.25 professional coach dashboard preserving V80 attention/feed authority.
exec(compile(open("v225_coach_dashboard_pro.py", encoding="utf-8").read(), "v225_coach_dashboard_pro.py", "exec"))

# V20.26 professional canonical coach-student profile / Resumen 360.
exec(compile(open("v226_profile_360_pro.py", encoding="utf-8").read(), "v226_profile_360_pro.py", "exec"))

# V20.27 professional workout experience; visual-only.
exec(compile(open("v227_workout_experience_pro.py", encoding="utf-8").read(), "v227_workout_experience_pro.py", "exec"))

# V20.28 professional tracking/progress experience; visual-only.
exec(compile(open("v228_tracking_progress_pro.py", encoding="utf-8").read(), "v228_tracking_progress_pro.py", "exec"))

# V20.29 professional nutrition experience; visual-only.
exec(compile(open("v229_nutrition_pro.py", encoding="utf-8").read(), "v229_nutrition_pro.py", "exec"))

# V20.30 professional agenda/alerts experience; visual-only, payments untouched.
exec(compile(open("v230_agenda_alerts_pro.py", encoding="utf-8").read(), "v230_agenda_alerts_pro.py", "exec"))

# V20.31 professional routine builder/library experience; visual-only.
exec(compile(open("v231_routine_builder_pro.py", encoding="utf-8").read(), "v231_routine_builder_pro.py", "exec"))

# V20.32 reconcile any previously pending workout before another can start.
exec(compile(open("v232_pending_session_recovery.py", encoding="utf-8").read(), "v232_pending_session_recovery.py", "exec"))

# V20.33 static UX states/accessibility; no runtime topology changes.
exec(compile(open("v233_ux_states_accessibility.py", encoding="utf-8").read(), "v233_ux_states_accessibility.py", "exec"))

# V20.35 functional coach workflow upgrade using existing dashboard/feed data.
exec(compile(open("v235_coach_workflow_pro.py", encoding="utf-8").read(), "v235_coach_workflow_pro.py", "exec"))

# V20.36 coach work queue: sort + next priority using existing data.
exec(compile(open("v236_coach_work_queue.py", encoding="utf-8").read(), "v236_coach_work_queue.py", "exec"))

# V20.37 per-student coach review baseline + changes/decisions.
exec(compile(open("v237_coach_review_hub.py", encoding="utf-8").read(), "v237_coach_review_hub.py", "exec"))

# V20.38 dashboard review loop: new changes / unreviewed / current.
exec(compile(open("v238_coach_review_loop.py", encoding="utf-8").read(), "v238_coach_review_loop.py", "exec"))

# V20.39 bounded coach decision/review history inside student snapshot.
exec(compile(open("v239_coach_decision_log.py", encoding="utf-8").read(), "v239_coach_decision_log.py", "exec"))

# V20.40 per-student coach review cadence and overdue-review queue.
exec(compile(open("v240_coach_review_cadence.py", encoding="utf-8").read(), "v240_coach_review_cadence.py", "exec"))

# V20.41 structured student feedback attached to confirmed workout session.
exec(compile(open("v241_student_session_feedback.py", encoding="utf-8").read(), "v241_student_session_feedback.py", "exec"))

# V20.42 coach response + visible next step for session feedback.
exec(compile(open("v242_coach_session_feedback_response.py", encoding="utf-8").read(), "v242_coach_session_feedback_response.py", "exec"))

# V20.43 student journey + session-feedback coach priority.
exec(compile(open("v243_student_journey_feedback_priority.py", encoding="utf-8").read(), "v243_student_journey_feedback_priority.py", "exec"))

# V20.44 unified workout/session feedback/coach response history.
exec(compile(open("v244_unified_session_history.py", encoding="utf-8").read(), "v244_unified_session_history.py", "exec"))

# V20.45 student smart action hub + coach-response acknowledgement.
exec(compile(open("v245_student_action_hub.py", encoding="utf-8").read(), "v245_student_action_hub.py", "exec"))

# V20.46 confirmed check-in success modal after cloud persistence.
exec(compile(open("v246_confirmed_checkin_success.py", encoding="utf-8").read(), "v246_confirmed_checkin_success.py", "exec"))

# V20.47 professional coach review + student reply for weekly check-ins.
exec(compile(open("v247_professional_checkin_review.py", encoding="utf-8").read(), "v247_professional_checkin_review.py", "exec"))

# V20.48 Student Home check-in reply + acknowledgement back to Coach.
exec(compile(open("v248_checkin_reply_loop.py", encoding="utf-8").read(), "v248_checkin_reply_loop.py", "exec"))

# V20.49 four-week performance/adherence/wellness progress pulse.
exec(compile(open("v249_progress_pulse.py", encoding="utf-8").read(), "v249_progress_pulse.py", "exec"))

# V20.50 selected-student operational weekly brief in Resumen 360.
exec(compile(open("v250_coach_weekly_brief.py", encoding="utf-8").read(), "v250_coach_weekly_brief.py", "exec"))

# V20.51 populated warm-up / activation / stretching library.
exec(compile(open("v251_warmup_mobility_library.py", encoding="utf-8").read(), "v251_warmup_mobility_library.py", "exec"))

# V20.52 consolidated coach priority center.
exec(compile(open("v252_coach_priority_center.py", encoding="utf-8").read(), "v252_coach_priority_center.py", "exec"))

# V20.53 unified Student Home workout/feedback/check-in/coach flow.
exec(compile(open("v253_student_week_flow.py", encoding="utf-8").read(), "v253_student_week_flow.py", "exec"))

# V20.54 per-exercise strength/hypertrophy performance progress.
exec(compile(open("v254_exercise_performance_progress.py", encoding="utf-8").read(), "v254_exercise_performance_progress.py", "exec"))

# V20.55 mobile geometry/input/modal stability hardening.
exec(compile(open("v255_mobile_stability_pass.py", encoding="utf-8").read(), "v255_mobile_stability_pass.py", "exec"))

# V20.56 final consolidation/authority gate; removes obsolete Home DOM pass.
exec(compile(open("v256_consolidation_gate.py", encoding="utf-8").read(), "v256_consolidation_gate.py", "exec"))

# V20.57 adds a dedicated weekly priority to the professional check-in review.
exec(compile(open("v257_checkin_weekly_focus.py", encoding="utf-8").read(), "v257_checkin_weekly_focus.py", "exec"))

# V20.58 keeps the latest reviewed coach plan visible on Student Home.
exec(compile(open("v258_student_current_plan.py", encoding="utf-8").read(), "v258_student_current_plan.py", "exec"))

# V20.59 coach action center 2.0 + operational calendar.
exec(compile(open("v259_coach_action_calendar.py", encoding="utf-8").read(), "v259_coach_action_calendar.py", "exec"))

# V20.60 fast four-week coach snapshot per athlete.
exec(compile(open("v260_coach_four_week_snapshot.py", encoding="utf-8").read(), "v260_coach_four_week_snapshot.py", "exec"))

# V20.62 visual-only premium polish and accessibility refinement.
exec(compile(open("v262_premium_polish.py", encoding="utf-8").read(), "v262_premium_polish.py", "exec"))

# V20.63 preproduction auth/session hardening.
exec(compile(open("v263_preproduction_hardening.py", encoding="utf-8").read(), "v263_preproduction_hardening.py", "exec"))

# V20.64 consistent confirmed-save feedback across Coach and Student flows.
exec(compile(open("v264_confirmed_save_feedback.py", encoding="utf-8").read(), "v264_confirmed_save_feedback.py", "exec"))

# V20.65 release-candidate box alignment + anti-warp geometry hardening.
exec(compile(open("v265_release_candidate_geometry.py", encoding="utf-8").read(), "v265_release_candidate_geometry.py", "exec"))

# V20.66 Coach athlete workspace redesign.
exec(compile(open("v266_coach_athlete_workspace.py", encoding="utf-8").read(), "v266_coach_athlete_workspace.py", "exec"))

# V20.67 Coach profile/avatar + strict input contracts.
exec(compile(open("v267_coach_profile_input_contracts.py", encoding="utf-8").read(), "v267_coach_profile_input_contracts.py", "exec"))

# V20.68 Remove music + coach cockpit + robust avatar surface.
exec(compile(open("v268_coach_cockpit_music_avatar.py", encoding="utf-8").read(), "v268_coach_cockpit_music_avatar.py", "exec"))

# V20.69 Routine library / preparation separation + modal geometry.
exec(compile(open("v269_routine_library_preparation.py", encoding="utf-8").read(), "v269_routine_library_preparation.py", "exec"))

# V20.70 360/390 mobile geometry + resilient profile-avatar loading.
exec(compile(open("v270_mobile_edge_avatar_resilience.py", encoding="utf-8").read(), "v270_mobile_edge_avatar_resilience.py", "exec"))

# V20.71 Explicit Coach -> Student preview context and one-tap return.
exec(compile(open("v271_coach_student_preview_context.py", encoding="utf-8").read(), "v271_coach_student_preview_context.py", "exec"))

# V20.72 single preparation authority + advanced coach macro calculator.
exec(compile(open("v272_preparation_nutrition_calculator.py", encoding="utf-8").read(), "v272_preparation_nutrition_calculator.py", "exec"))

# V20.73 persist preparation migration + harden macro calculator.
exec(compile(open("v273_preparation_nutrition_hardening.py", encoding="utf-8").read(), "v273_preparation_nutrition_hardening.py", "exec"))

# V20.74 final runtime stability consolidation.
exec(compile(open("v274_final_runtime_stability.py", encoding="utf-8").read(), "v274_final_runtime_stability.py", "exec"))

# V20.75 premium student mobile HUD + visual progress overview.
exec(compile(open("v275_mobile_hud_progress.py", encoding="utf-8").read(), "v275_mobile_hud_progress.py", "exec"))

# V20.76 premium Coach mobile HUD + detailed nutrition/macros.
exec(compile(open("v276_coach_hud_nutrition_detail.py", encoding="utf-8").read(), "v276_coach_hud_nutrition_detail.py", "exec"))

# V20.77 unified save confirmations + final symmetry/geometry pass.
exec(compile(open("v277_save_confirmation_geometry.py", encoding="utf-8").read(), "v277_save_confirmation_geometry.py", "exec"))

# V20.78 specific smart alerts + professional progress charts.
exec(compile(open("v278_smart_alerts_progress.py", encoding="utf-8").read(), "v278_smart_alerts_progress.py", "exec"))

# V20.79 final save/render/lag/mobile stability polish.
exec(compile(open("v279_final_stability_polish.py", encoding="utf-8").read(), "v279_final_stability_polish.py", "exec"))

# V20.80 recover Coach priorities/calendar in staging.
exec(compile(open("v280_priority_calendar_recovery.py", encoding="utf-8").read(), "v280_priority_calendar_recovery.py", "exec"))

# V20.81 restore Coach workflow authorities + integrity gate.
exec(compile(open("v281_coach_integrity_recovery.py", encoding="utf-8").read(), "v281_coach_integrity_recovery.py", "exec"))

# V20.82 harden Coach Agenda route + dashboard calendar host.
exec(compile(open("v282_calendar_route_hardening.py", encoding="utf-8").read(), "v282_calendar_route_hardening.py", "exec"))

# V20.83 isolate legacy routes + harden mobile geometry/state recovery.
exec(compile(open("v283_mobile_legacy_isolation.py", encoding="utf-8").read(), "v283_mobile_legacy_isolation.py", "exec"))

# V20.84 final independent Coach calendar authority.
exec(compile(open("v284_final_calendar_authority.py", encoding="utf-8").read(), "v284_final_calendar_authority.py", "exec"))

# V20.85 final release-candidate hardening.
exec(compile(open("v285_final_release_candidate.py", encoding="utf-8").read(), "v285_final_release_candidate.py", "exec"))

# V20.86 desktop typography + single mobile athlete navigation + feedback symmetry.
exec(compile(open("v286_typography_mobile_nav_feedback.py", encoding="utf-8").read(), "v286_typography_mobile_nav_feedback.py", "exec"))

# V20.87 show exercise comments inside session review + persist snapshot.
exec(compile(open("v287_session_exercise_comments.py", encoding="utf-8").read(), "v287_session_exercise_comments.py", "exec"))

# V20.88 improve Coach desktop typography/readability.
exec(compile(open("v288_desktop_coach_readability.py", encoding="utf-8").read(), "v288_desktop_coach_readability.py", "exec"))

# V20.89 increase desktop readability + quarantine retired runtime/payment paths.
exec(compile(open("v289_desktop_readability_legacy_cleanup.py", encoding="utf-8").read(), "v289_desktop_readability_legacy_cleanup.py", "exec"))

# V20.90 final product layer: Today + habits/streaks + PRs + adherence risk + check-in assistant.
exec(compile(open("v290_final_product_layer.py", encoding="utf-8").read(), "v290_final_product_layer.py", "exec"))

# V20.91 harden PR/new-feature UX + finish-workout readability.
exec(compile(open("v291_new_feature_hardening.py", encoding="utf-8").read(), "v291_new_feature_hardening.py", "exec"))

# V20.92 single canonical coach-athlete navigation.
exec(compile(open("v292_single_coach_nav.py", encoding="utf-8").read(), "v292_single_coach_nav.py", "exec"))

# V20.93 password recovery hardening.
exec(compile(open("v293_password_recovery_hardening.py", encoding="utf-8").read(), "v293_password_recovery_hardening.py", "exec"))

# V20.94 auth/session resilience.
exec(compile(open("v294_session_resilience.py", encoding="utf-8").read(), "v294_session_resilience.py", "exec"))

# V20.95 visual/profile/workout geometry + session feedback fix.
exec(compile(open("v295_visual_feedback_fix.py", encoding="utf-8").read(), "v295_visual_feedback_fix.py", "exec"))

# V20.96 general audit hardening.
exec(compile(open("v296_general_audit_hardening.py", encoding="utf-8").read(), "v296_general_audit_hardening.py", "exec"))

# V20.97 fix stuck Coach operational summary + archive reviewed alerts everywhere.
exec(compile(open("v297_coach_summary_alert_archive.py", encoding="utf-8").read(), "v297_coach_summary_alert_archive.py", "exec"))

# V20.98 exact Coach cockpit final-state fix + explicit review acknowledgement.
exec(compile(open("v298_review_ok_cockpit_fix.py", encoding="utf-8").read(), "v298_review_ok_cockpit_fix.py", "exec"))

# V20.99 unified Coach alert/review lifecycle: new -> seen -> resolved.
exec(compile(open("v299_alert_review_system.py", encoding="utf-8").read(), "v299_alert_review_system.py", "exec"))

# V21.01 guided reviews + verified OK persistence + professional review center/focus.
exec(compile(open("v301_review_workflow_pro.py", encoding="utf-8").read(), "v301_review_workflow_pro.py", "exec"))

# V21.02 authoritative resolved-state lifecycle. Seen != resolved; OK owns removal.
exec(compile(open("v302_review_resolution_authority.py", encoding="utf-8").read(), "v302_review_resolution_authority.py", "exec"))

# V21.03 save integrity: verified check-in read-back + persistent confirmed-save receipt.
exec(compile(open("v303_save_integrity.py", encoding="utf-8").read(), "v303_save_integrity.py", "exec"))

# V21.04 global save integrity across workout/routine/agenda/nutrition/progress/feedback.
exec(compile(open("v304_global_save_integrity.py", encoding="utf-8").read(), "v304_global_save_integrity.py", "exec"))

# V21.05 check-in resubmission lifecycle: resubmit becomes pending and visible again.
exec(compile(open("v305_checkin_resubmission_lifecycle.py", encoding="utf-8").read(), "v305_checkin_resubmission_lifecycle.py", "exec"))

# V21.06 check-in freshness and human-readable week/submission labels.
exec(compile(open("v306_checkin_freshness.py", encoding="utf-8").read(), "v306_checkin_freshness.py", "exec"))

# V21.07 coach profile sync UI: instant profile, silent background refresh.
exec(compile(open("v307_coach_profile_sync_ui.py", encoding="utf-8").read(), "v307_coach_profile_sync_ui.py", "exec"))

# V21.08 stop repeated first-review cards and migrate already-resolved reviews.
exec(compile(open("v308_review_recurrence_fix.py", encoding="utf-8").read(), "v308_review_recurrence_fix.py", "exec"))

# V21.09 use one general Brazo and one general Muslo in Progress/measurements.
exec(compile(open("v309_general_body_measurements.py", encoding="utf-8").read(), "v309_general_body_measurements.py", "exec"))

# V21.10 shared student agenda + hard general body measurement dedupe.
exec(compile(open("v310_shared_agenda_measure_fix.py", encoding="utf-8").read(), "v310_shared_agenda_measure_fix.py", "exec"))

# V21.11 permanent per-athlete Profile 360 review acknowledgement.
exec(compile(open("v311_permanent_profile_review.py", encoding="utf-8").read(), "v311_permanent_profile_review.py", "exec"))

# V21.12 unify legacy review state with cloud authority and show student appointments.
exec(compile(open("v312_review_agenda_authority.py", encoding="utf-8").read(), "v312_review_agenda_authority.py", "exec"))

# V21.13 make the recovered coach calendar respect permanent cloud review state.
exec(compile(open("v313_review_calendar_authority.py", encoding="utf-8").read(), "v313_review_calendar_authority.py", "exec"))

# V21.14 agenda linkage clarity + always-visible student scheduled dates.
exec(compile(open("v314_operational_integrity_ux.py", encoding="utf-8").read(), "v314_operational_integrity_ux.py", "exec"))

# V21.15 decimal workout weights: accept 17.5 and 17,5 safely on mobile.
exec(compile(open("v315_decimal_workout_weights.py", encoding="utf-8").read(), "v315_decimal_workout_weights.py", "exec"))

# V21.16 protect confirmed workout sessions from stale snapshot overwrites.
exec(compile(open("v316_session_loss_protection.py", encoding="utf-8").read(), "v316_session_loss_protection.py", "exec"))

# V21.18 hide derived review cards whose original alert is already resolved.
exec(compile(open("v318_review_event_archive_authority.py", encoding="utf-8").read(), "v318_review_event_archive_authority.py", "exec"))

# V21.19 make permanent cloud review state the only authority for first-review UI.
exec(compile(open("v319_first_review_authority.py", encoding="utf-8").read(), "v319_first_review_authority.py", "exec"))

# V21.20 remove redundant render wrappers, reuse agenda cache and throttle recovery sweeps.
exec(compile(open("v320_runtime_flow_cleanup.py", encoding="utf-8").read(), "v320_runtime_flow_cleanup.py", "exec"))

# V21.21 make cloud review state authoritative across legacy review surfaces and normalize workout set geometry.
exec(compile(open("v321_first_review_geometry_authority.py", encoding="utf-8").read(), "v321_first_review_geometry_authority.py", "exec"))

# V21.22 require confirmed server review signals before painting Review Center cards.
exec(compile(open("v322_review_server_authority.py", encoding="utf-8").read(), "v322_review_server_authority.py", "exec"))

# V21.23 bridge Review Center feed identity through the stable client_id -> athlete_id authority.
exec(compile(open("v323_review_alert_identity.py", encoding="utf-8").read(), "v323_review_alert_identity.py", "exec"))

# V21.24 unlock Review Center from the canonical dashboard feed hydration and repaint after it completes.
exec(compile(open("v324_review_dashboard_hydration.py", encoding="utf-8").read(), "v324_review_dashboard_hydration.py", "exec"))

# V21.25 surface session/exercise comments in the coach dashboard and athlete 360.
exec(compile(open("v325_training_comments_center.py", encoding="utf-8").read(), "v325_training_comments_center.py", "exec"))

# V21.26 make permanent cloud profile review the final authority for first-review UI and retire automatic V308 baseline promotion.
exec(compile(open("v326_first_review_final_authority.py", encoding="utf-8").read(), "v326_first_review_final_authority.py", "exec"))

# V21.27 remove first-review/missing-baseline as an alert signal; only real activity changes can create review cards.
exec(compile(open("v327_no_first_review_alerts.py", encoding="utf-8").read(), "v327_no_first_review_alerts.py", "exec"))

# V21.28 route coach training comments directly to the exact workout session/day.
exec(compile(open("v328_comment_session_deeplink.py", encoding="utf-8").read(), "v328_comment_session_deeplink.py", "exec"))

# V21.29 durable OK for training comments + exact exercise/comment focus in session history.
exec(compile(open("v329_comment_ack_exercise_focus.py", encoding="utf-8").read(), "v329_comment_ack_exercise_focus.py", "exec"))

# V21.30 make the comments center a true pending inbox; reviewed items leave the panel.
exec(compile(open("v330_comments_pending_inbox.py", encoding="utf-8").read(), "v330_comments_pending_inbox.py", "exec"))

# V21.31 group dashboard alerts by athlete and show concrete metrics (especially weight in kg).
exec(compile(open("v331_professional_alert_grouping.py", encoding="utf-8").read(), "v331_professional_alert_grouping.py", "exec"))

# V21.32 keep nutrition option macros readable on mobile and move option actions below them.
exec(compile(open("v332_nutrition_mobile_macro_geometry.py", encoding="utf-8").read(), "v332_nutrition_mobile_macro_geometry.py", "exec"))

# V21.35 make progress alerts concrete, coach-readable and free of percentage-only improvement copy.
exec(compile(open("v335_professional_progress_alert_copy.py", encoding="utf-8").read(), "v335_professional_progress_alert_copy.py", "exec"))

# V21.36 harden grouped review OK persistence and exercise-comment acknowledgement.
exec(compile(open("v336_review_comment_hardening.py", encoding="utf-8").read(), "v336_review_comment_hardening.py", "exec"))

# V21.37 keep load×reps volume internal; coach alerts use real load/reps/sets context.
exec(compile(open("v337_coach_alert_logic.py", encoding="utf-8").read(), "v337_coach_alert_logic.py", "exec"))

# V21.38 group every active alert under one athlete curtain and resolve the group in one durable action.
exec(compile(open("v338_athlete_alert_curtain.py", encoding="utf-8").read(), "v338_athlete_alert_curtain.py", "exec"))

# V21.39 make the canonical Review Center a real athlete curtain with every alert visible and individual OK.
exec(compile(open("v339_review_center_curtain.py", encoding="utf-8").read(), "v339_review_center_curtain.py", "exec"))

# V21.40 validate workout inputs before cloud commit and recover safe delayed-session backups.
exec(compile(open("v340_session_input_recovery.py", encoding="utf-8").read(), "v340_session_input_recovery.py", "exec"))

# V21.41 reduce active-workout snapshot churn and block in-memory state replacement during mobile training.
exec(compile(open("v341_mobile_workout_stability.py", encoding="utf-8").read(), "v341_mobile_workout_stability.py", "exec"))

# V22 Etapa 0C final desktop Agenda + training-comments UI authority.
exec(compile(open("v342_v22_0c_ui_authority.py", encoding="utf-8").read(), "v342_v22_0c_ui_authority.py", "exec"))

# V22 Etapa 1A architecture foundation: canonical date core + one bounded integration.
exec(compile(open("v343_v22_1a_architecture_foundation.py", encoding="utf-8").read(), "v343_v22_1a_architecture_foundation.py", "exec"))

# V22 Etapa 2A premium workout: one explicit bridge from modular source to the certified legacy runtime.
exec(compile(open("v344_v22_2a_premium_workout.py", encoding="utf-8").read(), "v344_v22_2a_premium_workout.py", "exec"))

# V22 Etapa 2C intelligent training: bounded timer + derived records/progression/summary.
exec(compile(open("v345_v22_2c_intelligent_training.py", encoding="utf-8").read(), "v345_v22_2c_intelligent_training.py", "exec"))

# V22 Etapa 3A Coach Command Center: one bounded Coach dashboard authority.
exec(compile(open("v346_v22_3a_coach_command_center.py", encoding="utf-8").read(), "v346_v22_3a_coach_command_center.py", "exec"))

# V22 Etapa 3B Athlete 360 Workspace: bounded Coach student-profile authority.
exec(compile(open("v347_v22_3b_athlete_360_workspace.py", encoding="utf-8").read(), "v347_v22_3b_athlete_360_workspace.py", "exec"))

# V22 Etapa 4A Nutrition Premium: bounded nutrition presentation and persistence orchestration.
exec(compile(open("v348_v22_4a_nutrition_premium.py", encoding="utf-8").read(), "v348_v22_4a_nutrition_premium.py", "exec"))

# V22 Etapa 4A-UX Nutrition final polish: CSS-only hierarchy and responsive composition.
exec(compile(open("v349_v22_4a_ux_nutrition_final_polish.py", encoding="utf-8").read(), "v349_v22_4a_ux_nutrition_final_polish.py", "exec"))

# V22 Etapa 4B Progress + Check-ins Premium: bounded tracking presentation over certified authorities.
exec(compile(open("v350_v22_4b_progress_checkins_premium.py", encoding="utf-8").read(), "v350_v22_4b_progress_checkins_premium.py", "exec"))

# V22 Etapa 4C Agenda Premium: bounded agenda presentation over AgendaRepository + verified legacy writes.
exec(compile(open("v351_v22_4c_agenda_premium.py", encoding="utf-8").read(), "v351_v22_4c_agenda_premium.py", "exec"))

# V22 Etapa 4D: student bell geometry, nutrition units, and complete illustrated exercise catalog.
exec(compile(open("v352_v22_4d_catalog_notice_geometry.py", encoding="utf-8").read(), "v352_v22_4d_catalog_notice_geometry.py", "exec"))

# Safe zero-cost local staging: synthetic/demo data only, cloud hard-disabled.
if APP_ENV == "staging-local":
    exec(compile(open("staging_local_guard.py", encoding="utf-8").read(), "staging_local_guard.py", "exec"))

# V12.7 centralized release + PWA update system
exec(compile(open("v127_release_system.py", encoding="utf-8").read(), "v127_release_system.py", "exec"))

# V22 development-only sanitization of historical frontend identifiers.
# These are not backend calls, but V22 intentionally permits zero hosted
# Supabase references in the generated development artifact.
if APP_ENV in {"development", "test"}:
    dev_path = pathlib.Path("public/index.html")
    dev_artifact = dev_path.read_text(encoding="utf-8")
    dev_artifact = dev_artifact.replace(
        "sb-" + PRODUCTION_SUPABASE_REF + "-auth-token",
        "sb-team-fjz-v22-local-auth-token",
    )
    dev_artifact = dev_artifact.replace(
        "https://xxxxx.supabase.co",
        "http://127.0.0.1:54321",
    )
    dev_path.write_text(dev_artifact, encoding="utf-8")

# V22 development artifact isolation check. This runs after every patch so a
# late script cannot reintroduce a production backend reference.
if APP_ENV in {"development", "test"}:
    dev_artifact = pathlib.Path("public/index.html").read_text(encoding="utf-8")
    forbidden = (
        PRODUCTION_SUPABASE_URL,
        PRODUCTION_SUPABASE_REF,
        PRODUCTION_SUPABASE_PUBLISHABLE_KEY,
        ".supabase.co",
    )
    leaked = [x for x in forbidden if x and x.lower() in dev_artifact.lower()]
    if leaked:
        raise RuntimeError(
            "TEAM FJZ V22 dev guard: generated artifact contains production "
            "Supabase markers: " + repr(leaked)
        )
    if "fjz-environment" not in dev_artifact:
        raise RuntimeError("TEAM FJZ V22 dev guard: environment marker missing.")

# Assemble the hosted V22 app after all historical patches.
if APP_ENV == "staging" or RELEASE_BUILD:
    staging_artifact_path = pathlib.Path("public/index.html")
    staging_artifact = staging_artifact_path.read_text(encoding="utf-8")
    if APP_ENV == "staging":
        staging_artifact = staging_artifact.replace(PRODUCTION_SUPABASE_URL, STAGING_BACKEND_URL)
        staging_artifact = staging_artifact.replace(PRODUCTION_SUPABASE_REF, "ztopsjzvxuvfsrqdhtvz")
        staging_artifact = staging_artifact.replace(PRODUCTION_SUPABASE_PUBLISHABLE_KEY, staging_key)
        prohibited = (PRODUCTION_SUPABASE_URL, PRODUCTION_SUPABASE_REF, PRODUCTION_SUPABASE_PUBLISHABLE_KEY)
        if any(x.lower() in staging_artifact.lower() for x in prohibited):
            raise RuntimeError("Production backend reference leaked into the staging artifact.")
        if STAGING_BACKEND_URL not in staging_artifact:
            raise RuntimeError("Staging backend missing from the generated artifact.")
        staging_artifact = staging_artifact.replace("</head>", '<meta name="robots" content="noindex,nofollow,noarchive">\n<meta name="fjz-environment" content="staging">\n</head>', 1)
        staging_artifact = staging_artifact.replace('<div class="footer-note">', '<div class="footer-note"><span id="fjz-stage-notice" aria-label="Entorno de pruebas">STAGING V22 · DATOS DE PRUEBA</span>', 1)
    if "</head>" not in staging_artifact or "</body>" not in staging_artifact:
        raise RuntimeError("Expected a valid HTML document.")
    # Stage-only defensive normalization: imported synthetic snapshots can omit
    # legacy arrays. The legacy Coach profile reads s.days.length synchronously
    # before Athlete 360 mounts, so missing arrays crash both Coach and preview.
    # Preserve every existing value when present; never modify production code.
    coach_load = "const s=clone(by.get(r.id)||defaultStudent(r.client_id,r.name,r.goal));"
    coach_safe = ("const s=Object.assign(defaultStudent(r.client_id,r.name,r.goal),"
                  "clone(by.get(r.id)||{}));"
                  "s.days=Array.isArray(s.days)?s.days:[];"
                  "s.sessions=Array.isArray(s.sessions)?s.sessions:[];"
                  "s.checkins=Array.isArray(s.checkins)?s.checkins:[];")
    student_load = "const s=clone(snap?.data||defaultStudent(ath.client_id,ath.name,ath.goal));"
    student_safe = ("const s=Object.assign(defaultStudent(ath.client_id,ath.name,ath.goal),"
                    "clone(snap?.data||{}));"
                    "s.days=Array.isArray(s.days)?s.days:[];"
                    "s.sessions=Array.isArray(s.sessions)?s.sessions:[];"
                    "s.checkins=Array.isArray(s.checkins)?s.checkins:[];")
    for original,replacement in ((coach_load,coach_safe),(student_load,student_safe)):
        if staging_artifact.count(original)!=1:
            raise RuntimeError("TEAM FJZ staging guard: expected unique legacy cloud loader for normalization.")
        staging_artifact=staging_artifact.replace(original,replacement,1)
    for snippet in (coach_safe,student_safe):
        if snippet not in staging_artifact:
            raise RuntimeError("TEAM FJZ staging guard: snapshot normalization missing.")
    # Staging-only Coach -> Student preview transition.
    # Athlete 360 mounts its own view and hides the legacy HUD; the historical
    # preview button did not call Athlete 360 leave() on this route.
    preview_click = "onclick=\"mode='student';studentTab='home';render()\""
    preview_hook = 'onclick="return window.__fjzStagingEnterStudentPreviewV22()"'
    if staging_artifact.count(preview_click) < 1:
        raise RuntimeError("TEAM FJZ staging preview guard: legacy Coach preview button not found.")
    staging_artifact = staging_artifact.replace(preview_click, preview_hook)
    # The header Coach / Alumno toggle is a second entry point, distinct from
    # the legacy profile button. Route both through the same cleanup authority.
    header_toggle = "el('studentMode').onclick=()=>{mode='student';render()};"
    header_hook = "el('studentMode').onclick=()=>window.__fjzStagingEnterStudentPreviewV22();"
    if staging_artifact.count(header_toggle) != 1:
        raise RuntimeError("TEAM FJZ staging preview guard: Coach/Alumno toggle anchor mismatch.")
    staging_artifact = staging_artifact.replace(header_toggle,header_hook,1)
    preview_runtime = r'''
<script id="fjzStagingCoachStudentPreviewTransitionV22">
(function(){
  'use strict';
  let active=false;
  const banner=(title,detail)=>{
    let el=document.getElementById('fjz-staging-preview-diagnostic');
    if(!el){
      el=document.createElement('section');
      el.id='fjz-staging-preview-diagnostic';
      el.setAttribute('role','alert');
      el.style.cssText='position:relative;z-index:110;max-width:920px;margin:18px auto;padding:18px;background:#1a1014;color:#fff;border:2px solid #ff3853;border-radius:14px;font:14px/1.5 system-ui;white-space:pre-wrap;';
      const host=document.getElementById('view')?.parentElement||document.querySelector('.app')||document.body;
      host.insertBefore(el,host.firstChild);
    }
    el.replaceChildren();
    const h=document.createElement('strong');h.textContent=title;
    const p=document.createElement('p');p.textContent=detail;p.style.margin='8px 0 0';
    const b=document.createElement('button');b.type='button';b.textContent='Volver a Coach';b.className='btn primary';b.style.marginTop='12px';
    b.onclick=()=>{try{mode='coach';coachTab='student';document.body.classList.remove('fjz-stage-student-preview');el.remove();render()}catch(e){p.textContent=String(e?.message||e)}};
    el.append(h,p,b);
  };
  function displayVisible(node){
    if(!node)return false;
    const cs=getComputedStyle(node);
    return cs.display!=='none'&&cs.visibility!=='hidden'&&Number(cs.opacity)!==0&&node.getClientRects().length>0;
  }
  window.__fjzStagingEnterStudentPreviewV22=function(){
    if(active)return false;
    if(typeof currentProfile==='undefined'||currentProfile?.role!=='coach')return false;
    const selected=typeof student==='function'?student():null;
    if(!selected?.id){banner('Alumno no seleccionado','No hay un alumno seleccionado en la cuenta Coach.');return false;}
    active=true;
    const view=document.getElementById('view'),nav=document.getElementById('bottomNav');
    const clean=()=>{
      view?.classList.remove('fjz3b-mounted');
      nav?.classList.remove('fjz3b-hide-legacy-nav','fjz3a-hide-legacy-nav');
      try{sessionStorage.removeItem('team-fjz-v22-athlete360-route')}catch(_e){}
    };
    try{
      document.getElementById('fjz-staging-preview-diagnostic')?.remove();
      state.selectedStudentId=selected.id;
      clean();
      coachTab='preview';mode='student';studentTab='home';
      document.body.classList.add('fjz-stage-student-preview');
      try{render();}catch(err){console.warn('TEAM FJZ staging render error',err)}
      clean();
      if(!view?.querySelector('.v224-student-hero')){
        if(typeof renderStudent!=='function')throw new Error('renderStudent is unavailable');
        renderStudent();renderBottomNav?.();
        clean();
      }
      const home=view?.querySelector('.v224-student-hero');
      if(!home)throw new Error('Student home missing from DOM after explicit rendering.');
      if(!displayVisible(view)||!displayVisible(home)){
        // Preserve rendered contents and bypass stale Coach-only visibility
        // without modifying permanent styles for any other navigation.
        view.style.setProperty('display','block','important');
        view.style.setProperty('visibility','visible','important');
        view.style.setProperty('opacity','1','important');
        view.style.setProperty('min-height','300px','important');
        home.style.setProperty('display','grid','important');
        home.style.setProperty('visibility','visible','important');
        clean();
      }
      if(!displayVisible(home))throw new Error('Student home is present but hidden by stylesheet; viewClass='+String(view.className));
      window.__fjzEnsureCoachPreviewV271?.();
      return false;
    }catch(err){
      console.error('TEAM FJZ staging preview diagnosis',err);
      banner('Error de vista de Alumno (staging)',
        String(err?.message||err)+'\nAlumno: '+String(selected.id)+'\nModo: '+String(mode)+'\nVista visible: '+String(displayVisible(view))+
        '\nContenido: '+String((view?.textContent||'').trim().slice(0,120)||'[vacío]'));
      return false;
    }finally{active=false;}
  };
  const standardPreview=window.__fjzEnsureCoachPreviewV271;
  window.__fjzEnsureCoachPreviewV271=function(){
    standardPreview?.();
    const preview=currentProfile?.role==='coach'&&mode==='student';
    const view=document.getElementById('view');
    if(!view)return;
    document.body.classList.toggle('fjz-stage-student-preview',preview);
    window.__fjzSyncCoachWorkspaceNavV22?.();
    let menu=document.getElementById('fjzPreviewSections');
    if(!preview){menu?.remove();return}
    if(!menu){
      menu=document.createElement('nav');
      menu.id='fjzPreviewSections';
      menu.setAttribute('aria-label','Secciones de la vista Alumno');
      const sections={home:'Inicio',training:'Entrenamiento',nutrition:'Nutrición',tracking:'Check-in',progress:'Progreso',history:'Historial',agenda:'Agenda'};
      const brand=document.querySelector('#fjzCoachGlobalNav .fjz-coach-nav-brand')?.cloneNode(true)||document.createElement('strong');
      if(!brand.textContent)brand.textContent='TEAM FJZ';
      brand.classList.add('student-menu-brand');
      const subtitle=brand.querySelector('small');
      if(subtitle)subtitle.textContent='ALUMNO';
      menu.append(brand);
      const paths={home:'M3 11l9-8 9 8v10h-6v-7H9v7H3z',training:'M3 9v6m3-9v12m0-6h12m0-6v12m3-9v6',nutrition:'M4 3v6q3 4 6 0V3M7 3v18m12-18q-6 5-4 10h4m0-10v18',tracking:'M7 5H4v16h16V5h-3M8 3h8v4H8zM7 14l3 3 6-7',progress:'M3 3v18h18M6 16l5-6 4 3 6-8',history:'M3 5v5h5M3 10a9 9 0 1 1 1 8m8-12v6l4 2',agenda:'M3 6h18v15H3zM7 3v6m10-6v6M3 11h18'};
      for(const [tab,label] of Object.entries(sections)){
        const button=document.createElement('button');
        button.type='button';
        button.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="'+paths[tab]+'"/></svg><span>'+label+'</span>';
        button.dataset.tab=tab;
        button.onclick=()=>{
          if(mode!=='student'||currentProfile?.role!=='coach')return;
          studentTab=tab;render();window.__fjzEnsureCoachPreviewV271();
        };
        menu.append(button);
      }
      view.before(menu);
    }
    menu.dataset.athlete=student()?.name||'Vista alumno';
    for(const button of menu.querySelectorAll('button[data-tab]')){
      if(button.dataset.tab===(studentTab==='workout'?'training':studentTab))button.setAttribute('aria-current','page');
      else button.removeAttribute('aria-current');
    }
  };
  // Capture the header action before legacy runtime handlers: both direct
  // profile preview and Coach/Alumno switch have the same guarded transition.
  document.addEventListener('click',function(e){
    const button=e.target?.closest?.('#studentMode');
    if(!button||typeof currentProfile==='undefined'||currentProfile?.role!=='coach')return;
    e.preventDefault();e.stopImmediatePropagation();
    window.__fjzStagingEnterStudentPreviewV22();
  },true);
})();
</script>
'''
    if staging_artifact.count('</body>') != 1:
        raise RuntimeError("TEAM FJZ staging preview guard: body anchor mismatch.")
    staging_artifact=staging_artifact.replace('</body>',preview_runtime+'</body>',1)
    if "fjzStagingCoachStudentPreviewTransitionV22" not in staging_artifact:
        raise RuntimeError("TEAM FJZ staging preview transition injection failed.")
    # Staging-only presentation layer, deliberately appended after all legacy/V22
    # modules so existing !important geometry and mobile overrides stay auditable.
    visual_css = (pathlib.Path("src/ui/staging-visual-rhythm.css").read_text(encoding="utf-8").strip() + "\n" + pathlib.Path("src/ui/staging-finance-center.css").read_text(encoding="utf-8").strip() + "\n" + pathlib.Path("src/ui/staging-v21-mobile-first.css").read_text(encoding="utf-8").strip())
    if not visual_css or "<style" in visual_css.lower() or "</style" in visual_css.lower():
        raise RuntimeError("TEAM FJZ staging visual stylesheet is missing or contains HTML tags")
    consolidated_styles = list(re.finditer(r"<style(?P<attrs>[^>]*)>(?P<body>.*?)</style>", staging_artifact, re.S | re.I))
    if len(consolidated_styles) != 1:
        raise RuntimeError("TEAM FJZ staging visual guard: expected one consolidated stylesheet")
    existing_style = consolidated_styles[0]
    staging_artifact = (
        staging_artifact[:existing_style.end("body")] + "\n" + visual_css + "\n"
        + staging_artifact[existing_style.end("body"):]
    )
    staging_artifact = staging_artifact.replace(
        "</head>", '<meta name="fjz-staging-visual-rhythm" content="22.global.1">\n</head>', 1
    )
    # Route Finanzas before the historical dispatcher normalizes unknown tabs.
    guard = "const allowedCoach=new Set(['dashboard','agenda','student']);"
    if staging_artifact.count(guard) != 1:
        raise RuntimeError("Staging Coach route dispatcher changed")
    staging_artifact = staging_artifact.replace(guard,
        "if(coachTab==='payments' && window.__fjzRenderCoachFinancesV22?.())return;" + guard, 1)
    coach_nav_js = pathlib.Path("src/modules/coach/staging-workspace-nav.js").read_text(encoding="utf-8").strip()
    if not coach_nav_js or "<script" in coach_nav_js.lower() or "</script" in coach_nav_js.lower():
        raise RuntimeError("TEAM FJZ staging Coach navigation is absent or contains HTML tags")
    if staging_artifact.count("</body>") != 1:
        raise RuntimeError("TEAM FJZ staging Coach navigation body anchor mismatch")
    staging_artifact = staging_artifact.replace(
        "</body>", '<script id="fjzStagingCoachGlobalNavV22">\n' + coach_nav_js + '\n</script>\n</body>', 1
    )
    finance_js = pathlib.Path("src/modules/coach/staging-finance-center.js").read_text(encoding="utf-8").strip()
    if not finance_js or "<script" in finance_js.lower() or "</script" in finance_js.lower():
        raise RuntimeError("TEAM FJZ staging Finance script missing or contains script tags")
    if staging_artifact.count("</body>") != 1:
        raise RuntimeError("TEAM FJZ staging Finance body anchor mismatch")
    staging_artifact = staging_artifact.replace("</body>", '<script id="fjzStagingCoachFinanceV22">\n' + finance_js + '\n</script>\n</body>', 1)
    macro_start = staging_artifact.index('${r.protein_g!=null?', staging_artifact.index('function recipeCardV70('))
    macro_end = staging_artifact.index('</div>', macro_start)
    staging_artifact = staging_artifact[:macro_start] + """</div><small>Por porción · aprox.</small><div class="v70-recipe-meta">${[['kcal_per_serving','kcal'],['protein_g','g proteína'],['carbs_g','g carbos'],['fat_g','g grasas']].map(([key,unit])=>`<span class="v70-recipe-pill">${r[key]==null?'—':nFmt(r[key],1)} ${unit}</span>`).join('')}""" + staging_artifact[macro_end:]
    recipe_detail_start = staging_artifact.index('async function openRecipeV70(')
    detail_macros = staging_artifact.index('<div class="v70-recipe-macros">', recipe_detail_start)
    staging_artifact = staging_artifact[:detail_macros] + '<h4 class="fjz-recipe-serving">Por 1 porción · valores aproximados</h4>' + staging_artifact[detail_macros:]
    staging_artifact = staging_artifact.replace('<strong>Ingredientes</strong><ul class="v70-recipe-list">', '<strong>Ingredientes para la receta completa</strong><ul class="v70-recipe-list">', 1)
    staging_artifact = staging_artifact.replace(' P ${nFmt(f.protein_100g,1)} · C ${nFmt(f.carbs_100g,1)} · G ${nFmt(f.fat_100g,1)} /100g', ' Proteína ${nFmt(f.protein_100g,1)} g · Carbos ${nFmt(f.carbs_100g,1)} g · Grasas ${nFmt(f.fat_100g,1)} g / 100 g', 1)
    shortcuts_start = staging_artifact.index("function injectRecipeShortcutsV71(){")
    shortcuts_end = staging_artifact.index("const _renderRecipesStudentV71Base", shortcuts_start)
    filters_js = pathlib.Path("src/modules/nutrition/staging-recipe-filters.js").read_text(encoding="utf-8")
    staging_artifact = staging_artifact[:shortcuts_start] + filters_js + "\n" + staging_artifact[shortcuts_end:]
    for module in ("exercise-photos", "steps", "checkin-reminders"):
        source = pathlib.Path("src/modules/activity", module + ".js").read_text()
        if module == "checkin-reminders":
            route = "function renderStudent(){\n  if(studentTab==='workout')"
            if staging_artifact.count(route) != 1:
                raise RuntimeError("Student route for check-in reminders changed")
            staging_artifact = staging_artifact.replace(route, """function renderStudent(){
  const reminderUrl=new URL(location.href);
  if(currentProfile?.role==='student' && reminderUrl.searchParams.get('checkin')==='message'){
    reminderUrl.searchParams.delete('checkin');window.history.replaceState(null,'',reminderUrl);
    queueMicrotask(()=>document.getElementById('fjzNoticeCenter')?.click());
  }
  if(currentProfile?.role==='student' && ['weekly','monthly'].includes(reminderUrl.searchParams.get('checkin'))){
    studentTab='tracking';reminderUrl.searchParams.delete('checkin');window.history.replaceState(null,'',reminderUrl);
  }
  if(studentTab==='workout')""")
            source = "const fjzPushPublicKey=" + json.dumps(os.environ.get("FJZ_VAPID_PUBLIC_KEY", "")).replace("<", r"\u003c") + ";\n" + source
            with (staging_artifact_path.parent / "sw.js").open("a") as worker:
                worker.write(pathlib.Path("src/modules/activity/checkin-push-sw.js").read_text())
        if module == "exercise-photos":
            staging_artifact = staging_artifact.replace("['pulldown','Jalón al pecho'", "['fjz_pulldown_v', 'Jalón al pecho con agarre V', 'Espalda', 'Polea', 'Pecho alto, codos hacia abajo.'],['fjz_pulldown_bar', 'Jalón al pecho con barra larga', 'Espalda', 'Polea', 'Pecho alto, codos hacia abajo.'],['pulldown','Jalón al pecho'", 1)
            guides = json.loads(pathlib.Path("src/modules/activity/exercise-guides.json").read_text())
            from scripts.staging_exercise_assets import package
            package(guides, staging_artifact_path.parent)
            staging_artifact = staging_artifact.replace("modal?.classList.add('v269-exercise-modal');", "installExerciseGuidePicker(modal,e); modal?.classList.add('v269-exercise-modal');")
            staging_artifact = staging_artifact.replace("libId:libId||old?.libId||'custom',", "libId:libId||old?.libId||'custom', techniqueGuideId:el('fjzGuidePicker')?.value ?? old?.techniqueGuideId ?? '',")
            source = "const exerciseGuides=" + json.dumps(guides, ensure_ascii=False).replace("<", r"\u003c") + ";\n" + source
            staging_artifact = staging_artifact.replace('<div class="footer-note">', '<div class="footer-note"><a href="https://repdb.co" rel="nofollow">Exercise data by RepDB (repdb.co)</a> · ', 1)
        staging_artifact = staging_artifact.replace("</body>", "<script>" + source + "</script>\n</body>", 1)
    library_card = """'<div class="library-item"><h4>'+esc(x.name)+'</h4><p>'"""
    if library_card not in staging_artifact:
        raise RuntimeError("Exercise library template missing")
    staging_artifact = staging_artifact.replace(library_card, library_card.replace("</h4><p>", "</h4>'+exercisePhotoHtml(x.id)+'<p>"))
    workout_anchor = "const prescription=parsePrescription(head);"
    if staging_artifact.count(workout_anchor) != 1:
        raise RuntimeError("Workout illustration anchor changed")
    staging_artifact = staging_artifact.replace(workout_anchor, """const assigned=student()?.days?.[currentDay]?.exercises?.[index];
    if(assigned?.uid)card.dataset.exerciseUid=assigned.uid;
    if(assigned)copy.insertAdjacentHTML('beforeend',exercisePhotoHtml(assigned.libId,assigned));
    """ + workout_anchor)
    # Keep the existing home and alerts handlers in the shared section header.
    old_header = """<section class="hero"><div><button class="btn ghost small" onclick="studentTab='home';render()">← Inicio</button><h2 style="margin-top:10px">${title}</h2><p>${esc(student().name)}</p></div></section><div id="studentSubBody">"""
    new_header = """<section class="hero fjz-section-header"><div class="fjz-section-tools"><button type="button" class="btn ghost small" onclick="studentTab='home';render()">← Inicio</button></div><div class="fjz-section-title"><h2>${title}</h2><p>${esc(student().name)}</p></div></section><div id="studentSubBody">"""
    if staging_artifact.count(old_header) != 1:
        raise RuntimeError("Student section header changed")
    staging_artifact = staging_artifact.replace(old_header, new_header)
    staging_artifact = staging_artifact.replace("const actions=hero.querySelector('.pill-row');if(actions)actions.prepend(btn);else hero.appendChild(btn);", "const tools=hero.querySelector('.fjz-section-tools');const actions=hero.querySelector('.pill-row');if(tools)tools.append(btn);else if(actions)actions.prepend(btn);else hero.appendChild(btn);")
    staging_artifact = staging_artifact.replace("hero.appendChild(btn);\n    updateStudentAlertsV96(false);", "(hero.querySelector('.fjz-section-tools')||hero).appendChild(btn);\n    updateStudentAlertsV96(false);")
    student_steps_anchor = '<div class="grid kpi v224-kpi-grid">'
    coach_steps_anchor = '<div class="fjz3b-header-actions"><button type="button" class="fjz3b-routine-shortcut"'
    if staging_artifact.count(student_steps_anchor) != 1 or staging_artifact.count(coach_steps_anchor) != 1:
        raise RuntimeError("Steps entry points changed")
    staging_artifact = staging_artifact.replace(student_steps_anchor,
        '<button type="button" class="fjz-steps-home" aria-expanded="false" onclick="openDailySteps(this)">'
        '<span><strong>Pasos de hoy</strong><small>Cargá tu total y seguí tu meta</small></span>'
        '<span class="fjz-steps-open">Ver y cargar <span aria-hidden="true">›</span></span></button>'
        + student_steps_anchor, 1)
    staging_artifact = staging_artifact.replace(coach_steps_anchor, coach_steps_anchor.replace(
        '><button', '><button type="button" class="btn small fjz-steps-coach" onclick="openDailySteps()">Meta de pasos</button><button', 1), 1)
    from scripts.staging_student_views import update as update_student_views
    staging_artifact = update_student_views(staging_artifact)
    day_editor_js = pathlib.Path("src/modules/workouts/staging-save-routine-day.js").read_text(encoding="utf-8")
    staging_artifact = staging_artifact.replace("</body>", "<script>" + day_editor_js + "</script>\n</body>", 1)
    if RELEASE_BUILD:
        staging_artifact = staging_artifact.replace('COACH · STAGING','COACH')
        staging_artifact = staging_artifact.replace('Finanzas V22 · staging · Sin conexión automática a bancos. Los datos que registres aquí se guardan únicamente en el entorno de prueba.','Sin conexión automática a bancos.')
        staging_artifact = staging_artifact.replace('No hay conexión segura con staging.','No hay conexión con la base de datos.')
        if STAGING_BACKEND_URL in staging_artifact or PRODUCTION_SUPABASE_URL not in staging_artifact:
            raise RuntimeError("Unexpected backend in the production release artifact.")
    staging_artifact_path.write_text(staging_artifact, encoding="utf-8")

    (staging_artifact_path.parent / "drive-picker.html").write_text(
        '<!doctype html><html lang="es"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Drive en pausa · TEAM FJZ</title>'
        '<main><h1>Google Drive en pausa</h1>'
        '<p><a href="/">Volver a TEAM FJZ</a></p></main></html>',
        encoding="utf-8",
    )

# Production must pass the same artifact audits as staging before Render can publish it.
# Staging already runs preflight externally in its build command, so avoid duplicate work there.
if APP_ENV != "staging-local":
    import runpy
    runpy.run_path("preflight.py", run_name="__main__")
