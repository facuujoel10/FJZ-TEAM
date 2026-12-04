import json
import pathlib
import re

html_path=pathlib.Path("public/index.html")
html=html_path.read_text(encoding="utf-8")
for marker in ("v96StudentBell","fjz4a-targets","const exerciseLibrary=[","const initialState={"):
    if marker not in html:
        raise RuntimeError("V22.77 expected app marker missing: "+marker)

# Add every illustrated guide that is not already selectable in the routine builder.
guides=json.loads(pathlib.Path("src/modules/activity/exercise-guides.json").read_text(encoding="utf-8"))
library_start=html.index("const exerciseLibrary=[")
library_end=html.index("].map(x=>",library_start)
library_text=html[library_start:library_end]
existing=set(re.findall(r"\['([^']+)'",library_text))
groups={
 "Pecho":["press_conv","bench_smith","incline_smith","decline_machine","assisted_dips","db_fly","high_low_fly"],
 "Hombros":["arnold_press","front_raise_db","front_raise_cable","rear_cable","upright_rope","landmine_press"],
 "Espalda":["supine_pulldown","close_neutral_pulldown","assisted_pullup","uni_machine_row","high_machine_row","meadows_row","smith_row","seal_row","bar_shrug","smith_shrug"],
 "Bíceps":["preacher_ez","preacher_machine","bayesian_curl","spider_curl","concentration_curl","rope_hammer","reverse_ez","cross_hammer"],
 "Tríceps":["uni_pushdown","cable_kickback","db_skull","dip_machine"],
 "Cuádriceps":["smith_squat","belt_squat","goblet_squat","horizontal_press","uni_leg_ext","step_up","reverse_lunge"],
 "Femoral":["standing_leg_curl","nordic_assisted","single_rdl"],
 "Glúteos":["pull_through","smith_hip_thrust","backext_glute","cable_abduction"],
 "Aductores":["cable_adduction"],
 "Gemelos":["single_calf","donkey_calf","tibialis_raise"],
 "Abdominales":["floor_crunch","decline_crunch","reverse_crunch","hanging_knee","lying_leg_raise","captain_knee","ab_machine_v65","ab_wheel_knees","dead_bug","hollow_hold","side_plank","pallof","woodchop"],
 "Antebrazos":["wrist_curl_bar","wrist_ext_bar","wrist_curl_db","wrist_ext_db","reverse_ez","cross_hammer","farmer_walk","plate_pinch","wrist_roller","pron_sup_db","wrist_cable","dead_hang"]
}
muscle_by_id={key:muscle for muscle,ids in groups.items() for key in ids}
overrides={
 "farmer_walk":("Antebrazos","Mancuernas"),
 "plate_pinch":("Antebrazos","Discos"),
 "wrist_roller":("Antebrazos","Rodillo de muñeca"),
 "pron_sup_db":("Antebrazos","Mancuerna"),
 "dead_hang":("Espalda","Barra"),
 "step_up":("Cuádriceps/Glúteos","Banco o cajón"),
 "goblet_squat":("Cuádriceps/Glúteos","Mancuerna o kettlebell"),
 "assisted_dips":("Pecho/Tríceps","Máquina asistida"),
 "dip_machine":("Pecho/Tríceps","Máquina"),
 "hanging_knee":("Abdominales","Barra"),
 "captain_knee":("Abdominales","Silla romana"),
 "ab_machine_v65":("Abdominales","Máquina"),
 "pallof":("Core","Polea"),
 "woodchop":("Core","Polea"),
 "backext_glute":("Femoral/Glúteos","Banco 45°"),
 "single_calf":("Gemelos","Mancuerna"),
 "tibialis_raise":("Tibial anterior","Peso corporal")
}
def equipment_for(key):
    if key in overrides:
        return overrides[key][1]
    if "smith" in key:
        return "Smith"
    if "landmine" in key:
        return "Landmine"
    if any(x in key for x in ("cable","woodchop","pull_through","pallof")):
        return "Polea"
    if any(x in key for x in ("db","dumbbell","concentration","cross_hammer")):
        return "Mancuernas"
    if any(x in key for x in ("bar","preacher_ez","reverse_ez")):
        return "Barra"
    if any(x in key for x in ("machine","press_conv","horizontal_press","decline_machine")):
        return "Máquina"
    if key in ("assisted_pullup","nordic_assisted"):
        return "Máquina asistida"
    if key in ("floor_crunch","reverse_crunch","dead_bug","hollow_hold","side_plank","ab_wheel_knees","reverse_lunge"):
        return "Peso corporal"
    if key in ("belt_squat",):
        return "Belt squat"
    if key in ("goblet_squat",):
        return "Mancuerna o kettlebell"
    if key in ("step_up",):
        return "Banco o cajón"
    if key in ("plate_pinch",):
        return "Discos"
    if key in ("farmer_walk",):
        return "Mancuernas"
    if key in ("dead_hang",):
        return "Barra"
    if key in ("single_rdl",):
        return "Mancuernas"
    if key in ("hanging_knee","captain_knee"):
        return "Barra / silla romana"
    if key in ("ab_machine_v65",):
        return "Máquina"
    if key in ("wrist_roller",):
        return "Rodillo de muñeca"
    if key in ("pron_sup_db","single_calf"):
        return "Mancuerna"
    return "Peso corporal"

added=[]
for muscle,ids in groups.items():
    for key in ids:
        guide=guides.get(key)
        if not guide or guide.get("archived") or guide.get("src")=="fjz" or key in existing:
            continue
        m,e=overrides.get(key,(muscle,equipment_for(key)))
        added.append([key,guide["name"],m,e,guide.get("cue","Técnica controlada y recorrido cómodo.")])
        existing.add(key)

# The inclined shoulder machine has its own clear library name and reuses the shoulder-machine guide.
if "machine_shoulder_incline" not in existing:
    added.append(["machine_shoulder_incline","Press de hombros en máquina inclinada","Hombros","Máquina inclinada","Ajustá el respaldo y empujá en el plano de la máquina, sin arquear la zona lumbar."])

if len(added)<60:
    raise RuntimeError("V22.77 expected broad guide coverage; added only "+str(len(added)))
payload=json.dumps(added,ensure_ascii=False,separators=(",",":"))
js="exerciseLibrary.push(..."+payload+".map(x=>({id:x[0],name:x[1],muscle:x[2],equipment:x[3],cue:x[4]})));\n"
anchor="const initialState={"
if html.count(anchor)!=1:
    raise RuntimeError("V22.77 routine library insertion point mismatch")
html=html.replace(anchor,js+anchor,1)

bell_css="""/* TEAM FJZ · 22.77 · Keep the student alert bell legible as one compact action. */
#view .v224-student-hero #v96StudentBell{
  display:inline-flex!important;
  align-items:center;
  justify-content:center;
  gap:7px;
  grid-column:1/-1;
  justify-self:start;
  width:max-content!important;
  min-width:96px;
  max-width:100%;
  flex:0 0 auto;
  margin-top:8px;
  white-space:nowrap!important;
  word-break:keep-all!important;
  overflow-wrap:normal!important;
  line-height:1.2;
}
#view .v224-student-hero #v96StudentBell .v96-bell-count{flex:0 0 auto}
"""
styles=list(re.finditer(r"<style(?P<attrs>[^>]*)>(?P<body>.*?)</style>",html,re.S|re.I))
if len(styles)!=1:
    raise RuntimeError("V22.77 expected one consolidated stylesheet, got "+str(len(styles)))
sm=styles[0]
html=html[:sm.end("body")]+"\n"+bell_css+"\n"+html[sm.end("body"):]
if html.count("</head>")!=1:
    raise RuntimeError("V22.77 head insertion point mismatch")
html=html.replace("</head>",'<meta name="fjz-v22-77-exercise-and-mobile-labels" content="22.77">\n</head>',1)
html_path.write_text(html,encoding="utf-8")
