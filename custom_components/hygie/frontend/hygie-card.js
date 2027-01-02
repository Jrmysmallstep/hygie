/* Hygie card. Copyright (C) 2026-2027 Jrmysmallstep. SPDX-License-Identifier: GPL-3.0-or-later
   https://github.com/Jrmysmallstep/hygie */
(() => {
  const VERSION = '1.4.1';
  const SECTIONS = [['forme','Forme du jour'],['journee','Ma journée'],['rapport','Rapport IA'],['normale','Ma normale'],['sommeil','Sommeil'],['coeur','Cœur et oxygène'],['stress','Stress'],['corps','Corps'],['activite','Activité'],['entrainement','Entraînement'],['sortie','Dernière sortie'],['seances','Dernières séances']];
  // Ready-made choices of blocks. Compact is drawn on its own: the rings and the sentence of the day.
  const VIEWS = [['full','Complet'],['essential','Essentiel : forme, journée et sommeil',['forme','journee','sommeil']],['sport','Sport : forme, journée, entraînement, sortie, séances et activité',['forme','journee','entrainement','sortie','seances','activite']],['health','Santé : forme, ma normale, sommeil, cœur, stress et corps',['forme','normale','sommeil','coeur','stress','corps']],['compact','Compact : les anneaux et la phrase du jour']];
  // What can be hidden: the readings of the sources, then the fields of the past days. Weight takes along what would give it away.
  const HIDE = [['weight','Poids et IMC',['weight','bmi','fat_free_mass']],['composition','Masse grasse et musculaire',['fat_ratio','muscle_mass','fat_free_mass']],['blood_pressure','Tension',['systolic_blood_pressure','diastolic_blood_pressure']],['vascular_age','Âge vasculaire',['vascular_age','pulse_wave_velocity']],['fitness_age','Âge physique',['fitness_age','chronological_age','achievable_fitness_age']],
    ['heart_rate','Pouls',['resting_heart_rate','last_7_days_avg_resting_heart_rate','latest_heart_rate','min_heart_rate','max_heart_rate','avg_sleep_heart_rate','lactate_threshold_hr'],['rhr']],['hrv','VFC',['hrv_status','hrv_last_night_avg','hrv_weekly_avg','hrv_baseline','hrv_last_night_5min_high'],['hrv']],['oxygen','Oxygène du sang',['latest_spo2','avg_spo2','lowest_spo2'],['spo2']],['respiration','Respiration',['latest_respiration'],['resp']],
    ['skin_temperature','Température de la peau',['skin_temp_change'],['skin']],['calories','Calories actives',['active_calories']],['sedentary','Temps sédentaire',['sedentary_time'],['sedentary_minutes']]];
  const FORM = {title:['Titre'],view:['Affichage','Un modèle tout prêt, ou « Personnalisé » pour choisir les blocs. Vide : tous les blocs.'],sections:['Blocs à afficher','Dans l’ordre où tu les ajoutes. Vide : tous les blocs.'],hide:['Mesures à masquer','Pour un écran que tout le monde voit. Le rapport de l’IA peut encore en parler.'],profile:['Personne à afficher','À laisser vide si tu es seul à utiliser Hygie.'],show_graphs:['Graphiques et frise','Désactivé : seulement les chiffres.'],battery_style:['Courbe Body Battery'],sleep_stages:['Phases du sommeil','La ligne de temps demande l’intégration Garmin Connect 3.3.0 ou plus récente.'],show_settings:['Bouton Paramètres','Ouvre Hygie dans les intégrations. Visible par les administrateurs seulement.'],background_mode:['Fond']};
  const BATTERY = [['line','Ligne colorée'],['bars','Barres']];
  const NIGHT = [['stages','Phases (totaux)'],['timeline','Ligne de temps']];
  const STAGE = {awake:['Éveillé','level2'],rem:['Paradoxal','calm'],light:['Léger','cold'],deep:['Profond','wind']};
  const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
  const years = v => v == null ? null : fmt(v, Number.isInteger(v) ? 0 : 1);
  const icon = n => `<ha-icon icon="mdi:${n}"></ha-icon>`;

  // Texts are written in French; EN translates them. Every other language gets English.
  const EN = {
    'Courbe Body Battery':'Body Battery chart', 'Ligne colorée':'Coloured line', 'Barres':'Bars', 'Phases du sommeil':'Sleep stages', 'Phases (totaux)':'Stages (totals)', 'Ligne de temps':'Timeline',
    'La ligne de temps demande l’intégration Garmin Connect 3.3.0 ou plus récente.':'The timeline needs the Garmin Connect integration 3.3.0 or newer.', 'Bouton Paramètres':'Settings button', 'Ouvre Hygie dans les intégrations. Visible par les administrateurs seulement.':'Opens Hygie in the integrations. Only administrators see it.',
    'Contenu':'Content', 'Point de midi':'Midday update', 'Bilan du soir':'Evening review', 'Apparence':'Appearance', 'Affichage':'View', 'Personnalisé':'Custom', 'Complet':'Full', 'Essentiel : forme, journée et sommeil':'Essential: form, day and sleep',
    'Sport : forme, journée, entraînement, sortie, séances et activité':'Sport: form, day, training, outing, workouts and activity', 'Dernière sortie':'Latest outing', 'VTT':'Mountain biking', 'Gravel':'Gravel', 'Vélo électrique':'E-bike', 'Trail':'Trail running', 'Dénivelé':'Climb', 'Vitesse moyenne':'Average speed', 'Allure moyenne':'Average pace', 'Charge':'Load', 'Montée par heure':'Climb per hour', 'Santé : forme, ma normale, sommeil, cœur, stress et corps':'Health: form, my normal, sleep, heart, stress and body', 'Compact : les anneaux et la phrase du jour':'Compact: the rings and the sentence of the day',
    'Un modèle tout prêt, ou « Personnalisé » pour choisir les blocs. Vide : tous les blocs.':'A ready-made choice, or “Custom” to pick the blocks. Empty: every block.', 'Blocs à afficher':'Blocks to show', 'Dans l’ordre où tu les ajoutes. Vide : tous les blocs.':'In the order you add them. Empty: every block.',
    'Mesures à masquer':'Readings to hide', 'Pour un écran que tout le monde voit. Le rapport de l’IA peut encore en parler.':'For a screen that everyone can see. The AI report may still mention them.', 'Personne à afficher':'Person to show', 'À laisser vide si tu es seul à utiliser Hygie.':'Leave empty if you are the only one using Hygie.', 'Désactivé : seulement les chiffres.':'Off: numbers only.',
    'Poids et IMC':'Weight and BMI', 'Masse grasse et musculaire':'Body fat and muscle mass', 'Pouls':'Heart rate', 'Oxygène du sang':'Blood oxygen', 'Température de la peau':'Skin temperature', 'Temps sédentaire':'Sedentary time',
    'Forme du jour':'Today’s form', 'Ma journée':'My day', 'Rapport IA':'AI report', 'Ma normale':'My normal', 'Sommeil':'Sleep', 'Cœur et oxygène':'Heart and oxygen', 'Stress':'Stress',
    'Corps':'Body', 'Activité':'Activity', 'Entraînement':'Training', 'Dernières séances':'Recent workouts', 'Santé':'Health', 'Pic de forme':'Peaking', 'Productif':'Productive',
    'Maintien':'Maintaining', 'Récupération':'Recovery', 'Non productif':'Unproductive', 'Désentraînement':'Detraining', 'Surcharge':'Overreaching', 'Sous tension':'Strained', 'En pause':'Paused',
    'Pas encore de statut':'No status yet', 'Équilibré':'Balanced', 'Déséquilibré':'Unbalanced', 'Bas':'Low', 'Faible':'Low', 'Calme':'Calm', 'Stressant':'Stressful',
    'Très stressant':'Very stressful', 'Excellent':'Excellent', 'Bon':'Good', 'Correct':'Fair', 'Faible|note':'Poor', 'Vélo':'Cycling', 'Musculation':'Strength', 'Randonnée':'Hiking', 'Marche':'Walking',
    'Course':'Running', 'Ski':'Skiing', 'Natation':'Swimming', 'Yoga':'Yoga', 'Séance':'Workout', 'Sieste':'Nap', 'Priorité au repos aujourd’hui':'Make rest the priority today',
    'Reste sur une séance légère':'Keep it to a light workout', 'Une séance modérée convient bien':'A moderate workout is a good fit',
    'Une séance soutenue est envisageable':'You can go for a hard workout', 'bonne préparation':'good readiness', 'préparation moyenne':'average readiness', 'préparation basse':'low readiness',
    'bonnes réserves':'good energy reserves', 'réserves moyennes':'average energy reserves', 'réserves basses':'low energy reserves', 'bonne nuit':'good night', 'nuit moyenne':'average night',
    'mauvaise nuit':'poor night', 'récupération encore en cours':'still recovering', 'séance intense il y a moins de 24 heures':'hard workout less than 24 hours ago',
    'séance intense il y a moins de deux jours':'hard workout less than two days ago', 'sommeil insuffisant':'not enough sleep', 'VFC sous ta plage habituelle':'HRV below your usual range',
    'charge d’entraînement élevée':'high training load', 'Body Battery presque vide':'Body Battery almost empty', 'reprise progressive après une longue pause':'easing back in after a long break',
    'Manque d’endurance douce':'Low aerobic shortage', 'Manque d’intensité aérobie':'High aerobic shortage', 'Manque d’anaérobie':'Anaerobic shortage', 'Axé endurance douce':'Low aerobic focus',
    'Axé intensité aérobie':'High aerobic focus', 'Axé anaérobie':'Anaerobic focus', 'Au-dessus des cibles':'Above targets', 'Sous les cibles':'Below targets', 'Pouls au repos':'Resting heart rate',
    'VFC de la nuit':'Overnight HRV', 'Respiration, hier':'Breathing, yesterday', 'Oxygène moyen, hier':'Oxygen, yesterday', 'Stress moyen, hier':'Stress, yesterday',
    'Rapport du matin':'Morning report', 'Après la séance':'After your workout', 'Bilan de la semaine':'Weekly review', 'Rapport':'Report', 'par min':'/min', 'ans':'years', 'sur 100':'/ 100',
    'Calme de la nuit':'Restlessness', 'Pic de VFC':'Peak HRV', 'Peau, la nuit':'Skin, overnight', 'écart avec ton habitude':'change from your usual', 'note de Garmin':'rated by Garmin',
    'Sédentaire':'Sedentary', 'Actif':'Active', 'Très actif':'Highly active', 'Pas':'Steps', 'Étages montés':'Floors climbed', 'Calories actives':'Active calories',
    'Minutes intensives':'Intensity minutes', 'Distance':'Distance', 'Au repos':'Resting', 'Dernière mesure':'Latest reading', 'Oxymètre (SpO₂)':'Pulse oximeter (SpO₂)', 'Respiration':'Breathing',
    'Tension':'Blood pressure', 'Âge vasculaire':'Vascular age', 'Vitesse d’onde de pouls':'Pulse wave velocity', 'Profond':'Deep', 'Léger':'Light', 'Paradoxal':'REM', 'Éveillé':'Awake',
    'Score':'Score', 'Durée':'Duration', 'Pouls moyen':'Average heart rate', 'Body Battery':'Body Battery', 'gagné cette nuit':'gained overnight', 'Score de sommeil':'Sleep score', 'Repos':'Rest',
    'Moyen':'Medium', 'Élevé':'High', 'Stress moyen':'Average stress', 'Statut':'Status', 'Statut VFC':'HRV status', 'statut Garmin pas encore disponible':'Garmin status not available yet',
    'VO₂ max':'VO₂ max', 'Âge physique':'Fitness age', 'Score d’endurance':'Endurance score', 'Score en côte':'Hill score', 'Charge aiguë':'Acute load', 'Équilibre de charge':'Load focus',
    'Seuil lactique':'Lactate threshold', 'FTP vélo':'Cycling FTP', 'Habitué à la chaleur':'Heat acclimation', 'Habitué à l’altitude':'Altitude acclimation', 'VFC nocturne':'Overnight HRV',
    'Masse grasse':'Body fat', 'Masse musculaire':'Muscle mass', 'IMC':'BMI', 'Masse maigre':'Fat-free mass', 'Poids':'Weight', 'Préparation':'Readiness', 'VFC':'HRV', 'Titre':'Title',
    'Sections affichées':'Sections shown', 'Personne (capteur Forme du jour)':'Person (Today’s form sensor)', 'Graphiques et frise':'Charts and timeline', 'Fond':'Background', 'Verre':'Glass',
    'Fond du thème':'Theme background',
  };
  let FR = true, LOC = 'fr-FR', H12 = false, MI = false, F = false;
  const speak = h => {
    const lang = h?.language || document.documentElement?.lang || navigator.language || 'en', tf = h?.locale?.time_format, us = h?.config?.unit_system;
    FR = /^fr/i.test(lang); LOC = FR ? 'fr-FR' : /^en(-US)?$/i.test(lang) ? 'en-US' : 'en-GB';
    H12 = tf === '12' || (tf !== '24' && !!new Intl.DateTimeFormat(tf === 'system' ? undefined : lang, {hour:'numeric'}).resolvedOptions().hour12);
    MI = us?.length === 'mi'; F = us?.temperature === '°F';
    return [lang, tf, MI, F].join();
  };
  // "word|context" tells apart two uses of the same French word.
  const t = s => FR ? String(s).split('|')[0] : EN[s] ?? s, L = (fr, en) => FR ? fr : en, many = (n, one, more = one + 's') => n === 1 ? one : more;
  const clockAt = x => new Date(x).toLocaleTimeString(LOC, H12 ? {hour:'numeric', minute:'2-digit', hourCycle:'h12'} : {hour:'2-digit', minute:'2-digit', hourCycle:'h23'});
  const date = (x, o) => new Date(x).toLocaleDateString(LOC, o), pct = v => L(`${v} %`, `${v}%`);
  const temp = (c, d) => fmt(F ? c * 1.8 + 32 : c, d), gap = c => fmt(Math.abs(F ? c * 1.8 : c), 1), deg = () => F ? '°F' : '°C';
  // Always a number: an attribute may hold any text, which must never reach the page as it is.
  const fmt = (v, d = 0) => { const n = v == null || v === '' ? NaN : Number(v); return Number.isFinite(n) ? n.toLocaleString(LOC, {minimumFractionDigits: d, maximumFractionDigits: d}) : '–'; };
  const hm = m => m == null ? '–' : m < 60 ? `${Math.round(m)} min` : L(`${Math.floor(Math.round(m) / 60)} h ${String(Math.round(m) % 60).padStart(2, '0')}`, `${Math.floor(Math.round(m) / 60)}h${Math.round(m) % 60 ? ` ${String(Math.round(m) % 60).padStart(2, '0')}m` : ''}`);
  // Opening Garmin Connect makes the watch sync. The Home Assistant app for Android launches app:// links; elsewhere, the website.
  const garminApp = () => { const ua = navigator.userAgent || ''; return /Android/.test(ua) && /Home Assistant/.test(ua) ? 'app://com.garmin.android.apps.connectmobile' : /iPhone/.test(ua) ? 'gcm-ciq://' : 'https://connect.garmin.com/'; };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  const TRAIN = {peaking:['Pic de forme','calm'],productive:['Productif','calm'],maintaining:['Maintien','calm'],recovery:['Récupération','cold'],unproductive:['Non productif','level2'],detraining:['Désentraînement','level1'],overreaching:['Surcharge','level3'],strained:['Sous tension','level2'],paused:['En pause','cold'],no_status:['Pas encore de statut','none']};
  const HRV = {balanced:['Équilibré','calm'],unbalanced:['Déséquilibré','level2'],low:['Bas','level3'],poor:['Faible|note','level3']};
  const STRESS = {calm:['Calme','calm'],balanced:['Équilibré','calm'],stressful:['Stressant','level2'],very_stressful:['Très stressant','level3']};
  const SLEEPQ = {excellent:['Excellent','calm'],good:['Bon','calm'],fair:['Correct','level1'],poor:['Faible|note','level3']};
  const SPORT = [[/mountain|mtb|gravel|cycl|bik/, 'bike', 'Vélo'], [/strength|fitness_equipment/, 'dumbbell', 'Musculation'], [/hik/, 'hiking', 'Randonnée'], [/walk/, 'walk', 'Marche'], [/run/, 'run', 'Course'], [/ski|snowboard/, 'ski', 'Ski'], [/swim/, 'swim', 'Natation'], [/yoga|pilates|breath/, 'yoga', 'Yoga']];

  const OUT = [[/e_?bik|e_?mtb/, 'bicycle-electric', 'Vélo électrique'], [/mountain|mtb|enduro|downhill_bik/, 'bike', 'VTT'], [/gravel|cyclocross/, 'bike', 'Gravel'], [/trail_run|ultra_run/, 'run', 'Trail'], ...SPORT];
  const LEVEL = {rest:'Priorité au repos aujourd’hui',light:'Reste sur une séance légère',moderate:'Une séance modérée convient bien',sustained:'Une séance soutenue est envisageable'};
  const WHY = {high_readiness:'bonne préparation',medium_readiness:'préparation moyenne',low_readiness:'préparation basse',high_battery:'bonnes réserves',medium_battery:'réserves moyennes',low_battery:'réserves basses',high_sleep:'bonne nuit',medium_sleep:'nuit moyenne',low_sleep:'mauvaise nuit',recovery_time:'récupération encore en cours',hard_session_24h:'séance intense il y a moins de 24 heures',hard_session_48h:'séance intense il y a moins de deux jours',short_sleep:'sommeil insuffisant',low_hrv:'VFC sous ta plage habituelle',overload:'charge d’entraînement élevée',empty_battery:'Body Battery presque vide',long_break:'reprise progressive après une longue pause'};
  const FOCUS = {aerobic_low_shortage:'Manque d’endurance douce',aerobic_high_shortage:'Manque d’intensité aérobie',anaerobic_shortage:'Manque d’anaérobie',aerobic_low_focus:'Axé endurance douce',aerobic_high_focus:'Axé intensité aérobie',anaerobic_focus:'Axé anaérobie',balanced:'Équilibré',above_targets:'Au-dessus des cibles',below_targets:'Sous les cibles'};
  const TINT = {walk:'calm','heart-outline':'heat','weather-night':'wind','head-heart-outline':'level2','chart-timeline-variant':'cold','scale-bathroom':'level1',dumbbell:'calm','text-box-outline':'wind','tune-variant':'level1'};
  const USUAL = {rhr:['Pouls au repos','bpm'],hrv:['VFC de la nuit','ms'],resp:['Respiration, hier','par min'],spo2:['Oxygène moyen, hier','%'],sleep:['Sommeil',''],stress:['Stress moyen, hier','']};
  const KIND = {morning:'Rapport du matin',midday:'Point de midi',evening:'Bilan du soir',activity:'Après la séance',weekly:'Bilan de la semaine',manual:'Rapport'};

  const CSS = `
  :host{display:block;color:var(--primary-text-color,#26334b);font-family:var(--paper-font-body1_-_font-family,inherit);
    --fg:var(--primary-text-color,#26334b);--fg2:var(--secondary-text-color,#5f6880);--line:var(--divider-color,#dde1e9);
    --wind:var(--hestia-wind-color,var(--niak-wind-color,oklch(.8 .07 250)));--calm:var(--hestia-calm-color,var(--niak-calm-color,oklch(.83 .075 150)));
    --heat:var(--hestia-heat-color,var(--niak-heat-color,oklch(.83 .085 42)));--cold:var(--hestia-cold-color,var(--niak-cold-color,oklch(.85 .05 220)));
    --level1:var(--hestia-level1-color,var(--niak-level1-color,oklch(.88 .1 96)));--level2:var(--hestia-level2-color,var(--niak-level2-color,oklch(.81 .105 64)));
    --level3:var(--hestia-level3-color,var(--niak-level3-color,oklch(.74 .115 18)));--none:var(--fg2)}
  ha-card{display:block;container:card/inline-size;overflow:hidden;border-radius:var(--ha-card-border-radius,14px);background:color-mix(in srgb,var(--primary-background-color,#fff) 72%,transparent);backdrop-filter:blur(12px) saturate(1.15);-webkit-backdrop-filter:blur(12px) saturate(1.15)}
  ha-card.theme{background:var(--ha-card-background,var(--card-background-color,#fff));backdrop-filter:none;-webkit-backdrop-filter:none}
  section{container-type:inline-size;border-top:1px solid var(--line);min-width:0;break-inside:avoid}
  section>.in{padding:18px 22px;display:grid;gap:14px;min-width:0}
  ha-card>section:first-child{border-top:0}
  .ins{display:flex;gap:8px;margin:-4px 0 0;font-size:14px;line-height:1.45;color:var(--fg2)}.ins ha-icon{--mdc-icon-size:16px;flex:none;margin-top:2px}
  .h{display:flex;align-items:center;gap:9px;font-size:16px;font-weight:750;letter-spacing:-.1px}
  .h ha-icon{--mdc-icon-size:20px;color:var(--fg2)}
  .h .ic{display:grid;place-items:center;width:34px;height:34px;border-radius:11px;background:color-mix(in srgb,var(--c) 34%,transparent)}.h .ic ha-icon{color:var(--fg)}
  .rings{display:flex;flex-wrap:wrap;gap:14px 22px;align-items:center}
  .ring{position:relative;cursor:pointer;display:grid;justify-items:center;gap:6px;font-size:13px;color:var(--fg2)}
  .ring svg{width:var(--w);height:var(--w);display:block}.ring circle{fill:none;stroke-width:9;stroke-linecap:round}
  .ring .bg{stroke:color-mix(in srgb,var(--fg) 10%,transparent)}.ring .fg{stroke:var(--c);transform:rotate(-90deg);transform-origin:50% 50%}
  .ring .c{position:absolute;top:0;left:0;right:0;height:var(--w);display:grid;place-content:center;justify-items:center;color:var(--fg);font-weight:780;font-variant-numeric:tabular-nums;font-size:calc(var(--w) * .27);line-height:1}
  .ring .c small{font-size:12px;font-weight:500;color:var(--fg2);margin-top:5px}
  .h .r{margin-left:auto;font-size:13px;font-weight:600}
  .hero{display:grid;grid-template-columns:auto minmax(0,1fr);gap:20px 38px;align-items:center;padding:4px 0}
  .mini>.in{padding:16px 20px;gap:12px}.row0{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px 28px}.row0 .phrase{font-size:18px;flex:1 1 220px}.mini .rings{gap:12px 16px}.mini .ring{font-size:12px;min-width:66px}
  .say{display:grid;gap:18px;min-width:0}
  .big{cursor:pointer;display:grid;gap:9px}.big .n{font-size:66px;line-height:1;font-weight:780;letter-spacing:-1.5px;font-variant-numeric:tabular-nums}
  .big .n small{font-size:20px;font-weight:450;letter-spacing:0;color:var(--fg2)}
  .t{font-size:13px;color:var(--fg2)}
  .bar{height:9px;border-radius:9px;background:color-mix(in srgb,var(--fg) 11%,transparent);overflow:hidden;display:flex}
  .bar i{display:block;height:100%;background:var(--c)}
  .phrase{font-size:21px;line-height:1.45;font-weight:600;margin:0;text-wrap:pretty}
  .why{margin:5px 0 0;font-size:14px;line-height:1.5;color:var(--fg2)}
  .act{font:inherit;font-size:13px;color:var(--fg);background:transparent;border:1px solid var(--line);border-radius:999px;padding:6px 12px;cursor:pointer}.act[disabled]{opacity:.6;cursor:default}
  .tags{display:flex;flex-wrap:wrap;gap:8px}
  .tag{display:inline-flex;align-items:center;gap:7px;border-radius:999px;padding:6px 12px;font-size:13px;background:color-mix(in srgb,var(--c) 24%,transparent);cursor:pointer}
  .tag b{font-weight:750}
  .g{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px 18px}
  .m{cursor:pointer;min-width:0;display:grid;gap:3px;align-content:start}
  .m .v{font-size:23px;font-weight:750;line-height:1.2;font-variant-numeric:tabular-nums}
  .m .ar{display:inline-flex;vertical-align:-3px;margin-left:5px;color:var(--fg2);--mdc-icon-size:19px}
  .m .v small{font-size:13px;font-weight:500;color:var(--fg2)}
  .m .v.txt{font-size:18px;line-height:1.5}
  .m .bar{height:5px;margin-top:4px}
  .tl{position:relative;margin-top:2px}
  .bb{display:grid;gap:26px;margin-bottom:8px}.bb .plot{position:relative;height:104px;touch-action:pan-y}.bb svg{position:absolute;inset:0;width:100%;height:100%;display:block;overflow:visible}
  .bb u{position:absolute;left:0;right:0;border-top:1px dashed color-mix(in srgb,var(--fg) 26%,transparent);text-decoration:none;font-size:11px;line-height:1;color:var(--fg2)}.bb u span{position:absolute;left:0;bottom:3px}
  .bb .pt{position:absolute;width:9px;height:9px;margin:-4.5px;box-sizing:border-box;border-radius:50%;background:var(--fg);pointer-events:none}.bb .pt b{position:absolute;bottom:12px;left:50%;transform:translateX(-50%);font-size:14px;line-height:1;font-weight:780;font-variant-numeric:tabular-nums}.bb .pt.l b{left:0;transform:none}.bb .pt.r b{left:auto;right:0;transform:none}
  .bb .plot i{position:absolute;bottom:0}.bb .plot .nt{top:0;border-radius:8px;background:color-mix(in srgb,var(--wind) 16%,transparent)}.bars2 i{width:calc(100% / 48 - 2px);border-radius:4px 4px 0 0}.bars2 .pt{background:none}.bars2 .pt b{bottom:9px}
  .bb .plot:not(.bars2) .pt{box-shadow:0 0 0 3px var(--primary-background-color,#fff)}
  .hy{position:relative;height:98px;touch-action:pan-y}.hy i{position:absolute;height:20px;min-width:3px;border-radius:4px}.hy u{position:absolute;width:1.5px;margin-left:-.75px;background:color-mix(in srgb,var(--fg2) 45%,transparent)}
  .gear{font:inherit;color:var(--fg2);background:none;border:0;padding:0;width:36px;height:36px;margin:-1px -9px -1px auto;display:grid;place-items:center;cursor:pointer;border-radius:50%}.h .r + .gear{margin-left:-4px}.gear:hover{color:var(--fg);background:color-mix(in srgb,var(--fg) 8%,transparent)}.gear:focus-visible{outline:2px solid var(--primary-color,#03a9f4)}
  .tl .chips{position:relative;height:36px}
  .tl .chip{position:absolute;bottom:8px;transform:translateX(-50%);display:flex;align-items:center;gap:5px;height:26px;padding:0 9px;border-radius:9px;background:color-mix(in srgb,var(--c) 30%,transparent);font-size:12px;font-weight:700;white-space:nowrap}
  .tl .chip::after{content:"";position:absolute;left:50%;top:100%;height:8px;width:2px;background:var(--c)}
  .tl .chip ha-icon{--mdc-icon-size:15px}
  .tl .track{position:relative;height:24px;border-radius:8px;background:color-mix(in srgb,var(--fg) 9%,transparent)}
  .tl .track i{position:absolute;top:0;bottom:0;border-radius:7px;background:var(--c);min-width:5px;display:grid;place-items:center;color:#26334b}
  .tl .track i ha-icon{--mdc-icon-size:15px}
  .tl .now{position:absolute;right:-5px;top:50%;width:14px;height:14px;margin-top:-10px;border-radius:50%;background:var(--fg);border:3px solid var(--primary-background-color,#fff)}
  .tl .hours{position:relative;height:18px;margin-top:6px;font-size:12px;color:var(--fg2)}.tl .hours span{position:absolute;transform:translateX(-50%)}.tl .hours span.end{transform:none;right:0;font-weight:700;color:var(--fg)}
.us{display:grid;gap:7px}.us>div{display:grid;grid-template-columns:minmax(0,180px) minmax(0,1fr) 92px;gap:12px;align-items:center;font-size:13px}.us .st{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--fg2)}.us .st ha-icon{--mdc-icon-size:16px}.us .off .st{color:var(--fg);font-weight:700}
  .us .rg{position:relative;height:8px;border-radius:8px;background:color-mix(in srgb,var(--fg) 9%,transparent)}.us .rg i{position:absolute;top:0;bottom:0;border-radius:8px;background:color-mix(in srgb,var(--calm) 75%,transparent)}.us .rg em{position:absolute;top:-3px;width:14px;height:14px;margin-left:-7px;box-sizing:border-box;border-radius:50%;background:var(--fg);border:3px solid var(--primary-background-color,#fff)}
  .nights{position:relative;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:8px}.nights>div{display:grid;grid-template-rows:15px 96px 15px 18px;justify-items:center;font-size:11px;color:var(--fg2);font-variant-numeric:tabular-nums}.nights .z{position:relative;width:min(100%,46px)}.nights .z i{position:absolute;left:0;right:0;display:grid;place-items:center;font-style:normal;font-weight:700;color:var(--fg);border-radius:7px;background:color-mix(in srgb,var(--wind) 62%,transparent)}.nights .on{color:var(--fg);font-weight:700}.nights .on .z i{background:var(--wind);color:#1b2536}.nights em{font-style:normal}
  .room{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}.room th{font-weight:400;font-size:12px;color:var(--fg2)}.room td,.room th{padding:3px 0 3px 8px;text-align:right;white-space:nowrap}.room th{white-space:normal;vertical-align:bottom;line-height:1.25}.room :is(td,th):first-child{text-align:left;padding-left:0}.room td:first-child::before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;background:var(--c);margin-right:7px}.room td b{font-weight:750}
  .gr{display:grid;gap:7px;min-width:0}.gr .cap{display:flex;justify-content:space-between;gap:10px;font-size:12px;color:var(--fg2)}.gr .cap b{color:var(--fg);font-weight:700}
  .bars{position:relative;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:8px;height:104px}
  .bars div{display:grid;grid-template-rows:16px minmax(0,1fr) 18px;justify-items:center;font-size:11px;color:var(--fg2)}
  .bars div i{align-self:end;width:min(100%,46px);height:var(--h);min-height:3px;border-radius:6px 6px 3px 3px;background:color-mix(in srgb,var(--c) 62%,transparent)}
  .bars div.on i{background:var(--c)}.bars div.on{color:var(--fg);font-weight:700}
  .bars div span{font-variant-numeric:tabular-nums;white-space:nowrap}.bars div em{font-style:normal;align-self:end}
  .bars u{position:absolute;left:0;right:0;border-top:1.5px dashed color-mix(in srgb,var(--fg) 38%,transparent);bottom:calc(18px + (100% - 34px) * var(--g));pointer-events:none}
  .line svg{width:100%;height:58px;display:block;overflow:visible;touch-action:pan-y}
  .tl .track i.act1{min-width:6px}
  .bars s{text-decoration:none;color:var(--fg2);text-align:center;align-self:end}.s{font-size:12px;color:var(--fg2)}.h .r.sy{text-decoration:none;position:relative;display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:500;color:var(--fg2);cursor:pointer;--mdc-icon-size:15px}.h .r.sy::after{content:"";position:absolute;inset:-12px -8px}.h .r.sy:hover{color:var(--fg)}.h .r.sy:focus-visible{outline:2px solid var(--primary-color,#03a9f4);outline-offset:3px;border-radius:6px}.h .r.sy.late{color:var(--fg);font-weight:600;background:color-mix(in srgb,var(--level2) 55%,transparent);border-radius:999px;padding:4px 10px}.upd{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:13px;padding:10px 20px;background:color-mix(in srgb,var(--level1) 30%,transparent)}
  .leg{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--fg2)}.leg b{color:var(--fg);font-weight:700}
  .leg span.nb::before{display:none}.leg span::before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;background:var(--c);margin-right:7px}
  .map{position:relative;border-radius:14px;overflow:hidden;background:color-mix(in srgb,var(--fg) 8%,transparent);isolation:isolate}.map .w{aspect-ratio:800/340}.map .n{aspect-ratio:400/300;display:none}.map>div{position:relative;overflow:hidden}.map img{position:absolute;display:block;max-width:none}.map.dark img{filter:invert(.9) hue-rotate(170deg) brightness(1.5) contrast(1.2) saturate(.3)}
  .map svg{position:absolute;inset:0;width:100%;height:100%;display:block}.map polyline{fill:none;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke;stroke:#e2572b;stroke-width:4px}.map polyline.b{stroke:#fff;stroke-width:8px}.map circle{fill:#e2572b;stroke:#fff;stroke-width:3}.map a{position:absolute;right:6px;bottom:6px;font-size:11px;padding:2px 7px;border-radius:6px;text-decoration:none;color:#26334b;background:rgba(255,255,255,.85)}
  .cmp{display:grid}.cmp p{margin:0 0 6px;font-size:14px;line-height:1.45;color:var(--fg2)}.cmp div{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(108px,auto);gap:14px;align-items:center;font-size:15px;padding:9px 0;border-top:1px solid var(--line)}.cmp b{font-weight:750;font-variant-numeric:tabular-nums}.cmp i{font-style:normal;display:inline-flex;align-items:center;justify-content:flex-end;gap:5px;font-size:14px;color:var(--fg2);--mdc-icon-size:18px;font-variant-numeric:tabular-nums}
  .ana{border-radius:14px;padding:14px 16px;background:color-mix(in srgb,var(--wind) 20%,transparent);display:grid;gap:7px}.ana .t{display:flex;align-items:center;gap:7px;--mdc-icon-size:17px}.ana p{margin:0;font-size:15px;line-height:1.55;max-width:72ch;text-wrap:pretty;white-space:pre-line}
  .row{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:12px;align-items:center;font-size:14px}
  .row ha-icon{--mdc-icon-size:21px;color:var(--fg2)}.row b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:650}
  .row .e{text-align:right;font-variant-numeric:tabular-nums}
  .rap{margin:0;font-size:15px;line-height:1.6;max-width:72ch;white-space:pre-line}
  svg.sp{width:100%;height:62px;display:block;overflow:visible}
  .body{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:24px;align-items:center}
  .wait{display:flex;align-items:center;gap:10px;margin:0;font-size:13px;line-height:1.45;text-wrap:pretty}.wait ha-icon{--mdc-icon-size:20px;flex:none}
  .body .g{grid-template-columns:repeat(2,minmax(0,1fr))}
  .empty{font-size:14px;line-height:1.55;color:var(--fg2)}
  [data-e]:focus-visible{outline:2px solid var(--primary-color,#03a9f4);outline-offset:3px;border-radius:6px}
  @container card (min-width:900px){.bb .plot{height:140px}.cols{columns:2;column-gap:0;column-rule:1px solid var(--line);border-top:1px solid var(--line)}.cols section{border-top:0}.rap{columns:auto;max-width:90ch}}
  @container card (min-width:1400px){.cols{columns:3}}
  @container(max-width:560px){.map .w{display:none}.map .n{display:block}.cmp div{grid-template-columns:minmax(0,1fr) auto minmax(96px,auto);gap:10px}section>.in{padding:16px}.us>div{grid-template-columns:minmax(0,164px) minmax(0,1fr) 88px;gap:8px}.hero{grid-template-columns:1fr;gap:18px}.hero>.ring{justify-self:center}.say{text-align:center}.rings,.tags{justify-content:center}.g{grid-template-columns:repeat(2,minmax(0,1fr))}.body{grid-template-columns:1fr;gap:16px}.phrase{font-size:19px}.mini .rings{flex:1 1 100%;flex-wrap:nowrap;justify-content:space-between;gap:6px}.mini .ring{min-width:0;--w:60px!important}.wd{display:none!important}}`;

  class HygieCard extends HTMLElement {
    constructor() { super(); this.attachShadow({mode:'open'}); this._hist = {}; this._sig = '';
      const open = ev => { if (ev.target.closest?.('[data-reload]')) { if (ev.type === 'click') location.reload(); return; } if (ev.target.closest?.('[data-config]')) { if (ev.type === 'click') { history.pushState(null, '', '/config/integrations/integration/hygie'); window.dispatchEvent(new CustomEvent('location-changed', {detail:{replace:false}})); } return; } if (ev.target.closest?.('[data-gen]')) { if (ev.type === 'click') this._generate(); return; } const el = ev.target.closest?.('[data-e]'); if (el?.dataset.e) this.dispatchEvent(new CustomEvent('hass-more-info', {bubbles:true, composed:true, detail:{entityId:el.dataset.e}})); };
      this.shadowRoot.addEventListener('pointermove', e => this._read(e));
      this.shadowRoot.addEventListener('pointerdown', e => this._read(e));
      this.shadowRoot.addEventListener('pointerout', e => { const c = e.target.closest?.('[data-line]')?.parentNode.querySelector('[data-cap]'); if (c?.dataset.html && e.pointerType === 'mouse') c.innerHTML = c.dataset.html; });
      this.shadowRoot.addEventListener('click', open);
      this.shadowRoot.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { if (e.target.closest?.('[data-e]')) e.preventDefault(); open(e); } }); }
    _read(ev) { const g = ev.target.closest?.('[data-line]'); if (!g) return; const cap = g.parentNode.querySelector('[data-cap]'); if (!cap) return; cap.dataset.html ??= cap.innerHTML; const b = g.getBoundingClientRect(), x = (ev.clientX - b.left) / b.width * 300; cap.innerHTML = `<b>${esc(JSON.parse(g.dataset.line).reduce((a, p) => Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a)[1])}</b>`; }
    static getStubConfig() { speak(document.querySelector?.('home-assistant')?.hass); return {title:t('Santé')}; }
    static getConfigForm() {
      speak(document.querySelector?.('home-assistant')?.hass);
      const options = l => l.map(([value, label]) => ({value, label:t(label)}));
      return {
        schema:[
          {name:'title', selector:{text:{}}},
          {name:'content', type:'expandable', flatten:true, expanded:true, icon:'mdi:view-list-outline', title:t('Contenu'), schema:[
            {name:'view', selector:{select:{mode:'dropdown', options:options([...VIEWS, ['custom', 'Personnalisé']])}}},
            {name:'sections', visible:{field:'view', operator:'not_in', value:VIEWS.map(x => x[0])}, selector:{select:{multiple:true, options:options(SECTIONS)}}},
            {name:'hide', selector:{select:{multiple:true, options:options(HIDE)}}},
            {name:'profile', selector:{entity:{integration:'hygie', domain:'sensor', device_class:'enum'}}},
          ]},
          {name:'look', type:'expandable', flatten:true, icon:'mdi:palette-outline', title:t('Apparence'), schema:[
            {name:'show_graphs', default:true, selector:{boolean:{}}},
            {name:'battery_style', default:'line', selector:{select:{options:options(BATTERY)}}},
            {name:'sleep_stages', default:'stages', selector:{select:{options:options(NIGHT)}}},
            {name:'show_settings', default:true, selector:{boolean:{}}},
            {name:'background_mode', selector:{select:{options:options([['glass', 'Verre'], ['theme', 'Fond du thème']])}}},
          ]},
        ],
        computeLabel:s => FORM[s.name] ? t(FORM[s.name][0]) : undefined,
        computeHelper:s => FORM[s.name]?.[1] ? t(FORM[s.name][1]) : undefined,
      };
    }
    setConfig(c) { if (c.sections && !Array.isArray(c.sections)) throw new Error(L('« sections » doit être une liste', '“sections” must be a list')); if (c.hide && !Array.isArray(c.hide)) throw new Error(L('« hide » doit être une liste', '“hide” must be a list'));
      this._c = {background_mode:'glass', entities:{}, ...c}; const off = HIDE.filter(x => c.hide?.includes(x[0])); this._off = new Set(off.flatMap(x => x[2])); this._offDays = new Set(off.flatMap(x => x[3] || [])); this._sig = ''; this._map = null; if (this._hass) this.hass = this._hass; }
    get _compact() { return this._c?.view === 'compact'; }
    getCardSize() { return this._compact ? 3 : 14; }
    getGridOptions() { return {columns:12, min_columns:this._compact ? 4 : 6}; }
    set hass(h) {
      this._hass = h; if (!this._c) return;
      if (this._reg !== h.entities || !this._map) { this._reg = h.entities; this._discover(); }
      this._map = this._sources();
      const ids = [...new Set([...Object.values(this._map), ...Object.values(this._own)])];
      const sig = speak(h) + !!h.themes?.darkMode + ids.map(i => h.states[i]?.last_updated).join('|');
      if (sig === this._sig && this._drawn) return;
      this._sig = sig; this._render(); if (!this._compact) { this._loadHistory(); this._loadBattery(); this._loadTiles(); }
    }
    get _title() { return esc(this._c.title ?? t('Santé')); }
    _discover() {
      const c = this._c, list = Object.entries(this._hass.entities || {}).filter(([, e]) => e.platform === 'hygie');
      const form = c.profile || list.find(([, e]) => e.translation_key === 'form')?.[0];
      const dev = this._hass.entities?.[form]?.device_id;
      this._form = form; this._own = {};
      for (const [id, e] of list) if (e.device_id === dev) this._own[e.translation_key] = id;
    }
    _sources() { return Object.fromEntries(Object.entries({...(this._hass.states[this._form]?.attributes.sources || {}), ...this._c.entities}).filter(([k]) => !this._off.has(k))); }
    _shown(o) { return Object.fromEntries(Object.entries(o || {}).filter(([k]) => !this._offDays.has(k))); }
    _s(k) { const id = this._map[k], s = id && this._hass.states[id]; return s && !['unknown','unavailable',''].includes(s.state) ? s : null; }
    _n(k) { const s = this._s(k); if (!s) return null; const v = parseFloat(s.state); return Number.isFinite(v) ? v : null; }
    _min(k) { const v = this._n(k); if (v == null) return null; const u = this._s(k).attributes.unit_of_measurement; return u === 'h' ? v * 60 : u === 's' ? v / 60 : v; }
    _pick(...ks) { return ks.find(k => this._n(k) != null) || ks[0]; }
    _a(k) { const id = this._map[k]; return id ? ` data-e="${esc(id)}" tabindex="0" role="button"` : ''; }
    _m(k, label, val, unit = '', sub = '', bar = null, txt = false, mark = '') {
      return val == null || val === '–' ? '' : `<div class="m"${this._a(k)}><span class="t">${t(label)}</span><span class="v${txt ? ' txt' : ''}">${esc(val)}${unit ? ` <small>${esc(t(unit))}</small>` : ''}${mark}</span>${sub ? `<span class="s">${esc(sub)}</span>` : ''}${bar ? `<span class="bar" style="--c:var(--${bar[1]})"><i style="width:${clamp(bar[0],0,100)}%"></i></span>` : ''}</div>`; }
    _sec(ic, title, body, right = '', topic = '') { const tip = topic && this._insight(topic); return body.trim() ? `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--${TINT[ic] || 'wind'})">${icon(ic)}</span>${t(title)}${right ? `<span class="r">${right}</span>` : ''}</div>${tip ? `<p class="ins">${icon('creation')}<span>${esc(tip)}</span></p>` : ''}${body}</div></section>` : ''; }
    _insight(k) { const s = this._hass.states[this._own.report]; return this._hass.states[this._own.ai]?.state === 'on' && this._fresh(s?.state) ? s.attributes.insights?.[k] || '' : ''; }
    // A sentence only stands beside the figures it was written about: today's, and last night's.
    _fresh(at) { const d = new Date(at), woke = new Date(this._s('wake_time')?.state); return !isNaN(d) && this._iso(d) === this._iso(new Date()) && !(woke > d && woke <= new Date()); }
    _legend(parts) { return `<div class="leg">${parts.filter(x => x[1] > 0).map(x => `<span style="--c:${x[2]}">${t(x[0])} <b>${hm(x[1])}</b></span>`).join('')}</div>`; }
    _stack(parts) { const p = parts.filter(x => x[1] > 0), tot = p.reduce((a, x) => a + x[1], 0); return tot ? `<div class="bar">${p.map(x => `<i style="--c:${x[2]};width:${x[1] / tot * 100}%"></i>`).join('')}</div><div class="leg">${p.map(x => `<span style="--c:${x[2]}">${t(x[0])} <b>${hm(x[1])}</b></span>`).join('')}</div>` : ''; }
    _spark(k) { const d = this._hist[k]; if (!d || d.length < 2) return ''; const v = d.map(x => x.v), lo = Math.min(...v), hi = Math.max(...v), r = hi - lo || 1, t0 = d[0].t, dt = d.at(-1).t - t0 || 1;
      const p = d.map(x => `${((x.t - t0) / dt * 300).toFixed(1)},${(54 - (x.v - lo) / r * 46).toFixed(1)}`);
      return `<svg class="sp" viewBox="0 0 300 62" preserveAspectRatio="none" role="img" aria-label="${L(`Évolution sur 30 jours, de ${fmt(v[0],1)} à ${fmt(v.at(-1),1)}`, `30-day trend, from ${fmt(v[0],1)} to ${fmt(v.at(-1),1)}`)}"><polyline points="${p.join(' ')}" fill="none" stroke="var(--wind)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>`; }

    get _days() { return this._c.show_graphs === false ? [] : (this._hass.states[this._form]?.attributes.history || []).map(x => this._offDays.size ? this._shown(x) : x); }
    _iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
    _bars(k, label, show, color, goal = null) {
      const by = Object.fromEntries(this._days.map(x => [x.d, x])), l = [];
      for (let i = 6; i >= 0; i--) { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - i); l.push({d, v: by[this._iso(d)]?.[k]}); }
      const v = l.map(x => x.v).filter(x => x != null); if (v.length < 2) return '';
      const max = Math.max(...v, (goal || 0) * 1.08) || 1, past = l.slice(0, k === 'sleep' ? 7 : 6).map(x => x.v).filter(x => x != null), avg = past.reduce((a, b) => a + b, 0) / (past.length || 1);
      return `<div class="gr" style="--c:var(--${color})"><div class="cap"><span>${t(label)}, ${L('7 derniers jours', 'last 7 days')}</span><span>${L('moyenne', 'average')} <b>${show(avg)}</b></span></div><div class="bars" role="img" aria-label="${t(label)}${L(' :', ':')} ${l.map(x => `${date(x.d, {weekday:'long'})} ${x.v == null ? L('pas de donnée', 'no data') : show(x.v)}`).join(', ')}">${goal ? `<u style="--g:${goal / max}"></u>` : ''}${l.map((x, i) => `<div${i === 6 ? ' class="on"' : ''}><span>${x.v == null ? '' : show(x.v)}</span>${x.v == null ? '<s>–</s>' : `<i style="--h:${clamp(x.v / max * 100, 0, 100)}%"></i>`}<em>${date(x.d, {weekday:'short'}).replace('.', '')}</em></div>`).join('')}</div></div>`;
    }
    _line(k, label, unit, color) {
      const d = this._days.filter(x => x[k] != null && !(k === 'stress' && x.d === this._iso(new Date()))); if (d.length < 4) return ''; label = t(label); unit = t(unit);
      const v = d.map(x => x[k]), lo = Math.min(...v), hi = Math.max(...v), tm = d.map(x => +new Date(x.d + 'T12:00')), x = i => (tm[i] - tm[0]) / (tm.at(-1) - tm[0]) * 300, y = z => 50 - (z - lo) / (hi - lo || 1) * 42;
      const parts = []; v.forEach((z, i) => { if (!i || tm[i] - tm[i - 1] > 2.5 * 864e5) parts.push([]); parts.at(-1).push([x(i).toFixed(1), y(z).toFixed(1)]); });
      const day = s => date(s + 'T12:00', {day:'numeric', month:'short'});
      return `<div class="gr line" style="--c:var(--${color})"><div class="cap"><span>${label}, ${d.length > 21 ? L('4 semaines', '4 weeks') : L(`${d.length} jours`, `${d.length} days`)}</span><span data-cap="${L('entre', 'between')} ${fmt(lo)} ${L('et', 'and')} ${fmt(hi)} ${unit}">${L('entre', 'between')} <b>${fmt(lo)}</b> ${L('et', 'and')} <b>${fmt(hi)}</b> ${unit}</span></div><svg viewBox="0 0 300 58" preserveAspectRatio="none" role="img" aria-label="${L(`${label} : de ${fmt(v[0])} à ${fmt(v.at(-1))} ${unit}, entre ${fmt(lo)} et ${fmt(hi)}`, `${label}: from ${fmt(v[0])} to ${fmt(v.at(-1))} ${unit}, between ${fmt(lo)} and ${fmt(hi)}`)}" data-line="${esc(JSON.stringify(d.map((z, i) => [Math.round(x(i)), `${day(z.d)}${L(' :', ':')} ${fmt(z[k])} ${unit}`])))}">${parts.map(p => `<polygon points="${p[0][0]},58 ${p.join(' ')} ${p.at(-1)[0]},58" fill="var(--c)" opacity=".2"/><polyline points="${(p.length > 1 ? p : [p[0], p[0]]).join(' ')}" fill="none" stroke="var(--c)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>`).join('')}</svg><div class="cap"><span>${day(d[0].d)}</span><span>${day(d.at(-1).d)}</span></div></div>`;
    }
    _restless() {
      const q = SLEEPQ[String(this._s('sleep_score')?.attributes.restlessness_qualifier || '').toLowerCase()], n = this._n('sleep_restless_moments');
      return q ? this._m('sleep_restless_moments', 'Calme de la nuit', t(q[0]), '', n != null ? L(`${fmt(n)} moment${n > 1 ? 's' : ''} agité${n > 1 ? 's' : ''}`, `${fmt(n)} restless ${many(n, 'moment')}`) : t('note de Garmin'), null, true) : ''; }
    _peak() {
      const a = this._n('hrv_last_night_avg');
      return this._m('hrv_last_night_5min_high', 'Pic de VFC', fmt(this._n('hrv_last_night_5min_high')), 'ms', a != null ? L(`moyenne de la nuit ${fmt(a)} ms`, `overnight average ${fmt(a)} ms`) : ''); }
    _nap(night) {
      const n = this._days.find(x => x.d === this._iso(new Date()))?.nap ?? this._min('nap_time');
      return n > 0 ? this._m('nap_time', 'Sieste', hm(n), '', night ? L(`${hm(night + n)} avec la nuit`, `${hm(night + n)} including the night`) : '') : ''; }
    _skin() {
      const v = this._n('skin_temp_change'); if (v == null) return ''; const z = Math.abs(v) < .05;
      return this._m('skin_temp_change', 'Peau, la nuit', `${z ? '' : v > 0 ? '+' : '−'}${fmt(Math.abs(v), 1)}`, this._s('skin_temp_change').attributes.unit_of_measurement || '°C', t('écart avec ton habitude')); }
    _naps() {
      const d = new Date(); d.setDate(d.getDate() - 6); const l = this._days.filter(x => x.nap > 0 && x.d >= this._iso(d));
      return l.length ? `<span class="s">${(sum => L(`Sieste ${l.length === 1 ? '1 jour' : `${l.length} jours`} sur 7, ${sum} au total.`, `Naps on ${l.length} of 7 days, ${sum} in total.`))(hm(l.reduce((n, x) => n + x.nap, 0)))}</span>` : ''; }
    _nightStress() {
      if (this._c.show_graphs === false) return '';
      const at = k => +new Date(this._s(k)?.state), bed = at('bedtime') || 0, wake = at('wake_time') || Infinity;
      const d = (this._s('avg_sleep_stress')?.attributes.sleep_stress || []).map(x => ({t:+new Date(x.time), v:Number(x.value)})).filter(x => x.t >= bed && x.t <= wake && x.v >= 0).sort((a, b) => a.t - b.t);
      if (d.length < 20) return '';
      const t0 = d[0].t, step = 18e4, span = d.at(-1).t + step - t0, x = t => (t - t0) / span * 300, w = step / span * 300, top = Math.max(60, ...d.map(z => z.v)), hh = clockAt;
      const lv = v => v <= 25 ? ['cold', L('repos', 'rest')] : v <= 50 ? ['level1', L('faible', 'low')] : v <= 75 ? ['level2', L('moyen', 'medium')] : ['level3', L('élevé', 'high')], calm = pct(fmt(d.filter(z => z.v <= 25).length / d.length * 100)), name = L('Stress pendant la nuit', 'Overnight stress'), rest = L(`au repos ${calm} du temps`, `at rest ${calm} of the time`);
      return `<div class="gr line"><div class="cap"><span>${name}</span><span data-cap="${rest}">${rest.replace(calm, `<b>${calm}</b>`)}</span></div><svg viewBox="0 0 300 58" preserveAspectRatio="none" role="img" aria-label="${name}, ${rest}" data-line="${esc(JSON.stringify(d.map(z => [Math.round(x(z.t) + w / 2), `${hh(z.t)}${L(' :', ':')} ${fmt(z.v)}, ${lv(z.v)[1]}`])))}"><rect width="300" height="58" fill="transparent"/>${d.map(z => { const h = Math.max(3, z.v / top * 56); return `<rect x="${x(z.t).toFixed(2)}" y="${(58 - h).toFixed(1)}" width="${(w * .82).toFixed(2)}" height="${h.toFixed(1)}" fill="var(--${lv(z.v)[0]})"/>`; }).join('')}</svg><div class="cap"><span>${hh(bed || t0)}</span><span>${hh(wake < Infinity ? wake : t0 + span)}</span></div></div>`;
    }
    _awake() {
      const sit = this._min('sedentary_time'); if (sit == null) return '';
      const d = new Date(); d.setDate(d.getDate() - 7); const past = this._days.filter(x => x.sedentary_minutes > 0 && x.d >= this._iso(d) && x.d < this._iso(new Date())), avg = past.length >= 3 ? past.reduce((n, x) => n + x.sedentary_minutes, 0) / past.length : null;
      const bar = this._stack([['Sédentaire', sit, 'var(--level1)'], ['Actif', this._min('active_time'), 'var(--cold)'], ['Très actif', this._min('highly_active_time'), 'var(--calm)']]);
      return bar ? `<div class="gr"><div class="cap"><span>${L('Éveillé aujourd’hui', 'Awake today')}</span>${avg ? `<span>${L('sédentaire, moyenne', 'sedentary, average')} <b>${hm(avg)}</b></span>` : ''}</div>${bar}</div>` : ''; }
    _weeks(goal) {
      const w = {}; for (const x of this._days) if (x.intensity != null) { const d = new Date(x.d + 'T12:00'); d.setDate(d.getDate() - (d.getDay() + 6) % 7); const k = this._iso(d), e = w[k] ??= {v:0, vig:0}; e.v += x.intensity; e.vig += x.vigorous || 0; }
      return Object.entries(w).sort().slice(-4).map(([d, e]) => ({d, ...e}));
    }
    _weekBars(goal) {
      const w = this._weeks(), cur = w.at(-1), split = w.some(x => x.vig > 0), part = x => split && x.v ? `;background:linear-gradient(var(--level2) ${2 * x.vig / x.v * 100}%,var(--calm) 0)${x === cur ? '' : ';opacity:.62'}` : ''; if (w.length < 2) return ''; const max = Math.max(...w.map(x => x.v), goal || 0) || 1;
      return `<div class="gr" style="--c:var(--calm)"><div class="cap"><span>${L('Minutes intensives par semaine', 'Intensity minutes per week')}</span>${goal ? `<span>${L('objectif', 'goal')} <b>${fmt(goal)}</b></span>` : ''}</div><div class="bars">${goal ? `<u style="--g:${goal / max}"></u>` : ''}${w.map((x, i) => `<div${i === w.length - 1 ? ' class="on"' : ''}><span>${fmt(x.v)}</span><i style="--h:${x.v / max * 100}%${part(x)}"></i><em>${i === w.length - 1 ? L('cette sem.', 'this week') : date(x.d + 'T12:00', {day:'numeric', month:'short'})}</em></div>`).join('')}</div>${split ? `<div class="leg"><span style="--c:var(--calm)">${L('Modérées', 'Moderate')} <b>${fmt(cur.v - 2 * cur.vig)} min</b></span><span style="--c:var(--level2)">${L('Intenses', 'Vigorous')} <b>${fmt(cur.vig)} min</b></span><span class="nb">${L('cette semaine, une minute intense compte double', 'this week, a vigorous minute counts twice')}</span></div>` : ''}</div>`;
    }
    _attr(k) { return this._hass.states[this._form]?.attributes[k]; }
    _normale() {
      const u = this._shown(this._attr('usual')), show = (k, v) => k === 'sleep' ? hm(v) : `${fmt(v)}${USUAL[k][1] ? (FR || !/^%|^par/.test(USUAL[k][1]) ? ' ' : '') + t(USUAL[k][1]) : ''}`;
      const rows = Object.keys(USUAL).filter(k => u[k]).map(k => { const x = u[k], w = (x.high - x.low) || 1, a = x.low - w * .7, z = x.high + w * .7, pc = v => clamp((v - a) / (z - a) * 100, 2, 98), off = x.status !== 'usual';
        return `<div${off ? ' class="off"' : ''}><span>${t(USUAL[k][0])} <b>${show(k, x.value)}</b></span><span class="rg" title="${L(`Plage habituelle : ${show(k, x.low)} à ${show(k, x.high)}`, `Usual range: ${show(k, x.low)} to ${show(k, x.high)}`)}"><i style="left:${pc(x.low)}%;right:${100 - pc(x.high)}%"></i><em style="left:${pc(x.value)}%"></em></span><span class="st">${icon(x.status === 'high' ? 'arrow-up' : x.status === 'low' ? 'arrow-down' : 'check')}${x.status === 'high' ? L('au-dessus', 'above') : x.status === 'low' ? L('en dessous', 'below') : L('habituel', 'usual')}</span></div>`; });
      const n = Object.values(u).filter(x => x.status !== 'usual').length;
      return this._sec('tune-variant', 'Ma normale', rows.length ? `<div class="us">${rows.join('')}</div><span class="s">${L('Comparé à tes 4 dernières semaines. Un écart isolé est courant. Ce n’est pas un diagnostic.', 'Compared with your last 4 weeks. A single unusual value is common. This is not a diagnosis.')}</span>` : '', n ? L(`${n} écart${n > 1 ? 's' : ''}`, `${n} unusual`) : L('tout est habituel', 'all as usual'));
    }
    _nights() {
      const by = Object.fromEntries(this._days.map(x => [x.d, x])), rg = this._attr('regularity') || {}, txt = x => FR && !H12 ? clockAt(x).replace(':', 'h') : clockAt(x).replace(/\s?[AP]M/i, ''), at = x => { const c = clockAt(`2000-01-01T${x}`); return FR && !H12 ? c.replace(':', 'h') : c; };
      const l = [...Array(7)].map((_, i) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - 6 + i); const x = by[this._iso(d)] || {}; return {d, sleep:x.sleep, bed:x.bed, wake:x.wake, a:null, z:null}; });
      // Nights are placed around their own average hour, not from a fixed one: some people sleep across noon.
      const seen = l.filter(x => x.bed && new Date(x.wake) > new Date(x.bed)), mid = x => { const d = new Date((+new Date(x.bed) + +new Date(x.wake)) / 2); return d.getHours() * 60 + d.getMinutes(); }, rad = Math.PI / 720;
      const m0 = Math.atan2(seen.reduce((n, x) => n + Math.sin(mid(x) * rad), 0), seen.reduce((n, x) => n + Math.cos(mid(x) * rad), 0)) / rad;
      for (const x of seen) { const o = ((mid(x) - m0 + 720) % 1440 + 1440) % 1440 - 720, half = (new Date(x.wake) - new Date(x.bed)) / 12e4; x.a = o - half; x.z = o + half; }
      const ok = seen;
      if (ok.length < 4) return ''; const lo = Math.min(...ok.map(x => x.a)), hi = Math.max(...ok.map(x => x.z)), pc = v => (v - lo) / (hi - lo) * 100, short = v => `${Math.floor(Math.round(v) / 60)}h${String(Math.round(v) % 60).padStart(2, '0')}`, sl = l.map(x => x.sleep).filter(x => x != null);
      return `<div class="gr"><div class="cap"><span>${L('7 dernières nuits', 'Last 7 nights')}${sl.length ? `, ${L('moyenne', 'average')} <b>${short(sl.reduce((a, b) => a + b, 0) / sl.length)}</b>` : ''}</span>${rg.bed ? `<span>${L('coucher', 'bedtime')} <b>${at(rg.bed)}</b> ± ${hm(rg.bed_varies_by)}, ${L('lever', 'wake-up')} <b>${at(rg.wake)}</b> ± ${hm(rg.wake_varies_by)}</span>` : ''}</div><div class="nights">${l.map((x, i) => { const has = x.a != null && x.z > x.a; return `<div${i === 6 ? ' class="on"' : ''}><span>${has ? txt(x.bed) : ''}</span><span class="z">${has ? `<i style="top:${pc(x.a)}%;bottom:${100 - pc(x.z)}%">${x.sleep != null ? short(x.sleep) : ''}</i>` : ''}</span><span>${has ? txt(x.wake) : ''}</span><em>${date(x.d, {weekday:'short'}).replace('.', '')}</em></div>`; }).join('')}</div></div>`;
    }
    _room() {
      let all = this._attr('bedroom'); if (all && this._offDays.has('skin')) all = Object.fromEntries(Object.entries(all).map(([n, b]) => [n, {...b, clear:b.clear?.filter(q => q !== 'skin'), ...(b.low && {low:{...b.low, skin:null}, high:{...b.high, skin:null}})}])); if (!all || this._c.show_graphs === false) return '';
      const K = FR ? {temperature:['room', 1, deg(), 'Nuits fraîches', 'Nuits chaudes', 'fraîches', 'chaudes', 'cold', 'heat', 'La température'], humidity:['humid', 0, '%', 'Nuits sèches', 'Nuits humides', 'sèches', 'humides', 'level1', 'wind', 'L’humidité']}
        : {temperature:['room', 1, deg(), 'Cooler nights', 'Warmer nights', 'cooler', 'warmer', 'cold', 'heat', 'temperature'], humidity:['humid', 0, '%', 'Drier nights', 'More humid nights', 'drier', 'more humid', 'level1', 'wind', 'humidity']};
      const val = (v, [f, dec, unit]) => f === 'room' ? `${temp(v, dec)} ${unit}` : pct(fmt(v, dec));
      const last = f => [...this._days].reverse().find(x => x[f] != null)?.[f], now = Object.keys(K).filter(n => all[n] && last(K[n][0]) != null).map(n => `<b>${val(last(K[n][0]), K[n])}</b>`).join(', ');
      const names = Object.keys(K).filter(n => all[n]), skin = names.some(n => all[n].low?.skin != null), sn = this._days.filter(x => x.skin != null && (x.room ?? x.humid) != null).length;
      const row = (x, name, c, k) => `<tr style="--c:var(--${c})"><td>${name}</td><td>${val(x.average, k)}</td><td>${x.sleep != null ? `<b>${hm(x.sleep)}</b>` : ''}</td><td>${x.gain != null ? `<b>${x.gain > 0 ? '+' : ''}${fmt(x.gain)}</b>` : ''}</td>${skin ? `<td>${x.skin != null ? `<b>${x.skin > 0 ? '+' : x.skin < 0 ? '−' : ''}${gap(x.skin)} ${deg()}</b>` : ''}</td>` : ''}</tr>`;
      const rows = names.filter(n => all[n].low).map(n => row(all[n].low, K[n][3], K[n][7], K[n]) + row(all[n].high, K[n][4], K[n][8], K[n])).join('');
      const clear = names.flatMap(n => (all[n].clear || []).map(q => (w => L(`${({sleep:'Tu dors plus longtemps', gain:'Tu récupères mieux', skin:'Ta peau est plus chaude'})[q]} les nuits ${w}.`, `${({sleep:'You sleep longer', gain:'You recover better', skin:'Your skin is warmer'})[q]} on ${w} nights.`))(all[n].low[q] > all[n].high[q] ? K[n][5] : K[n][6])));
      const wait = names.filter(n => !all[n].low).map(n => { const b = all[n]; return b.nights >= 14 ? L(`${K[n][9]} de la chambre varie trop peu pour comparer les nuits.`, `Bedroom ${K[n][9]} varies too little to compare nights.`) : L(`${K[n][9]} : ${fmt(b.nights)} nuit${b.nights > 1 ? 's' : ''} sur 14 pour commencer à comparer.`, `Bedroom ${K[n][9]}: ${fmt(b.nights)} of the 14 nights needed to start comparing.`); });
      const say = [...(rows ? clear.length ? [...clear, L('D’autres causes sont possibles.', 'Other causes are possible.')] : [names.filter(n => all[n].low).every(n => all[n].alike) ? L('Tes nuits se ressemblent trop pour comparer.', 'Your nights are too alike to compare.') : L('Pas de différence nette pour le moment.', 'No clear difference so far.')] : []), ...wait, ...(rows && sn && !skin ? [L(`Température de la peau : ${fmt(sn)} nuit${sn > 1 ? 's' : ''} mesurée${sn > 1 ? 's' : ''}, comparaison à partir d’environ 14.`, `Skin temperature: ${fmt(sn)} ${many(sn, 'night')} measured, compared from about 14.`)] : [])].join(' ');
      return `<div class="gr"><div class="cap"><span>${L('Chambre et sommeil', 'Bedroom and sleep')}</span>${now ? `<span>${L('dernière nuit mesurée', 'last measured night')} ${now}</span>` : ''}</div>${rows ? `<table class="room"><thead><tr><th></th><th>${L('Moyenne', 'Average')}</th><th>${t('Sommeil')}</th><th>Body Battery</th>${skin ? `<th>${L('Peau', 'Skin')}</th>` : ''}</tr></thead><tbody>${rows}</tbody></table>` : ''}<span class="s">${say}</span></div>`;
    }
    _journee() {
      if (this._c.show_graphs === false) return '';
      const end = Date.now(), t0 = end - 864e5, pc = t => clamp((t - t0) / 864e5 * 100, 0, 100), hhmm = clockAt;
      const K = {sleep:['wind','weather-night','Sommeil'], nap:['wind','weather-night','Sieste'], activity:['calm','run','Séance'], recovery:['cold','leaf','Récupération'], stress:['level2','flash','Stress']};
      const ev = (this._hass.states[this._form]?.attributes.events || []).map(e => ({...e, s:+new Date(e.start), k:K[e.type]})).map(e => ({...e, f:e.s + e.minutes * 6e4})).filter(e => e.k && e.f > t0 && e.s < end).sort((a, b) => a.s - b.s).reduce((l, e) => {
        // Sessions of the same sport less than 15 minutes apart are one workout to the reader.
        const p = e.type === 'activity' && l.findLast(x => x.type === 'activity');
        if (p && p.sport === e.sport && e.s - p.f <= 9e5) { p.f = Math.max(p.f, e.f); p.minutes += e.minutes; p.n = (p.n || 1) + 1; if (e.impact) p.impact = (p.impact || 0) + e.impact; } else l.push(e);
        return l; }, []);
      // The value known when the period starts is kept, placed at its left edge.
      // Garmin's own samples where there are some, what Home Assistant recorded elsewhere.
      const hist = this._bb || [], own = (this._hass.states[this._form]?.attributes.battery || []).map(x => ({t:Number(x[0]) * 1000, v:Number(x[1])})).filter(x => Number.isFinite(x.t) && Number.isFinite(x.v) && x.t <= end);
      const all = own.length ? [...hist.filter(x => x.t < own[0].t), ...own, ...hist.filter(x => x.t > own.at(-1).t)] : hist, from = all.findLastIndex(x => x.t <= t0), bb = all.slice(Math.max(from, 0)).map(x => ({...x, t:Math.max(x.t, t0)})); if (!ev.length && bb.length < 3) return '';
      const ic = e => e.type === 'activity' ? (SPORT.find(x => x[0].test(String(e.sport || '').toLowerCase())) || [0, 'run'])[1] : e.k[1];
      let last = -99; const chips = [...ev].filter(e => e.impact || e.type === 'activity').sort((a, b) => a.s - b.s).filter(e => { const x = pc((Math.max(e.s, t0) + Math.min(e.f, end)) / 2); if (e.type !== 'activity' && (x < 6 || x > 94) || x - last < 9) return false; last = e.x = x; return true; });
      let ln = -99; for (const e of chips) { e.wide = e.x - ln < 21; if (!e.wide) ln = e.x; };
      const hours = []; const h = new Date(t0); h.setMinutes(0, 0, 0); for (let i = 1; i <= 24; i++) { const at = +h + i * 36e5, hr = new Date(at).getHours(); if (hr % 6 === 0 && pc(at) > 3 && pc(at) < 90) hours.push(`<span${pc(at) > 74 ? ' class="wd"' : ''} style="left:${pc(at)}%">${hr === 0 ? L('minuit', 'midnight') : hr === 12 ? L('midi', 'noon') : H12 ? (hr < 12 ? `${hr} AM` : `${hr - 12} PM`) : L(`${hr} h`, `${String(hr).padStart(2, '0')}:00`)}</span>`); }
      const used = [...new Set(ev.map(e => e.type))];
      return `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--cold)">${icon('timeline-clock-outline')}</span>${t('Ma journée')}<span class="r">${L('dernières 24 heures', 'last 24 hours')}</span></div><div class="tl">${this._battery(bb, pc, ev.filter(e => e.type === 'sleep'))}${chips.length ? `<div class="chips">${chips.map(e => `<span class="chip${e.wide ? ' wd' : ''}" style="left:${e.type === 'activity' ? `clamp(20px,${e.x}%,calc(100% - 21px))` : `${e.x}%`};--c:var(--${e.k[0]})">${icon(ic(e))}${e.n ? `×${e.n} ` : ''}${e.impact ? `${e.impact > 0 ? '+' : '−'}${Math.abs(e.impact)}` : ''}</span>`).join('')}</div>` : ''}<div class="track">${ev.map(e => { const a = pc(e.s), w = Math.max(pc(e.f) - pc(e.s), 0); return `<i${e.type === 'activity' ? ' class="act1"' : ''} style="left:${e.type === 'activity' ? `min(${a}%,calc(100% - 24px))` : `${a}%`};width:${w}%;--c:var(--${e.k[0]})" title="${e.n ? `${e.n} ${L('séances', 'workouts')}, ${hm(e.minutes)}` : t(e.k[2])}, ${hhmm(e.s)} ${L('à', 'to')} ${hhmm(e.f)}">${w > 5 ? icon(ic(e)) : ''}</i>`; }).join('')}<span class="now"></span></div><div class="hours">${hours.join('')}<span class="end">${L('maintenant', 'now')}</span></div></div><div class="leg">${used.map(k => `<span style="--c:var(--${K[k][0]})">${t(K[k][2])} <b>${hm(k === 'sleep' ? (e => this._days.find(x => x.bed && +new Date(x.bed) === e.s)?.sleep ?? e.minutes)(ev.filter(e => e.type === k).sort((a, b) => a.s - b.s).at(-1)) : ev.filter(e => e.type === k).reduce((n, e) => n + (e.n ? e.minutes : (Math.min(e.f, end) - Math.max(e.s, t0)) / 6e4), 0))}</b></span>`).join('')}${chips.some(e => e.impact) ? `<span class="nb">${L('+ / − : effet sur la Body Battery', '+ / −: effect on Body Battery')}</span>` : ''}</div></div></section>`;
    }
    _battery(bb, pc, nights) {
      if (bb.length < 3) return '';
      const v = bb.map(x => x.v), lo = Math.min(...v), hi = Math.max(...v), level = z => z >= 60 ? 'calm' : z >= 30 ? 'level1' : 'level3', now = v.at(-1);
      const cap = b => `${L('entre', 'between')} ${b(fmt(lo))} ${L('et', 'and')} ${b(fmt(hi))}`, say = (t, z) => `${clockAt(t)}${L(' :', ':')} ${fmt(z)}`;
      const marks = []; for (const i of [bb.length - 1, v.indexOf(hi), v.lastIndexOf(lo)]) if (!marks.some(m => Math.abs(pc(bb[m].t) - pc(bb[i].t)) < 8)) marks.push(i);
      // One level every five minutes, on a straight line between two readings.
      const t0 = bb[0].t, n = Math.max(2, Math.round((bb.at(-1).t - t0) / 3e5)), step = (bb.at(-1).t - t0) / n, g = []; let k = 0;
      for (let i = 0; i <= n; i++) { const t = t0 + i * step; while (k < bb.length - 2 && bb[k + 1].t < t) k++; const a = bb[k], b = bb[k + 1]; g.push({t, v:b.t > a.t ? a.v + (b.v - a.v) * clamp((t - a.t) / (b.t - a.t), 0, 1) : b.v}); }
      const mean = l => l.reduce((a, x) => a + x.v, 0) / l.length;
      let plot, line;
      if (this._c.battery_style === 'bars') {
        const slots = []; for (const x of g) { const i = Math.min(47, Math.floor(pc(x.t) / 100 * 48)); (slots[i] ??= []).push(x); }
        const bars = slots.map((l, i) => ({i, t:l[0].t, v:mean(l)})).filter(Boolean);
        line = bars.map(x => [Math.round((x.i + .5) / 48 * 300), say(x.t, x.v)]);
        plot = bars.map(x => `<i style="left:${(x.i / 48 * 100).toFixed(2)}%;height:${x.v.toFixed(1)}%;background:var(--${level(x.v)})"></i>`).join('');
      } else {
        // Garmin's levels are whole numbers: averaged over an hour, less at both ends, the steps disappear.
        const q = g.map((x, i) => { const w = Math.min(6, i, g.length - 1 - i); return {t:x.t, x:pc(x.t) * 3, v:mean(g.slice(i - w, i + w + 1))}; }).filter((x, i) => i % 3 === 0 || i === g.length - 1);
        const p = q.map(x => `${x.x.toFixed(1)},${(100 - x.v).toFixed(1)}`).join(' '), stops = [[q[0].x, level(q[0].v)]];
        q.slice(1).forEach((x, i) => { const c = level(x.v), o = level(q[i].v); if (c !== o) stops.push([q[i].x, o], [x.x, c]); });
        line = q.map(x => [Math.round(x.x), say(x.t, x.v)]);
        plot = `${nights.map(e => `<i class="nt" style="left:${pc(e.s)}%;width:${pc(e.f) - pc(e.s)}%"></i>`).join('')}<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="bb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="300" y2="0">${stops.map(([x, c]) => `<stop offset="${(x / 3).toFixed(2)}%" stop-color="var(--${c})"/>`).join('')}</linearGradient><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="low" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="100"><rect width="300" height="100" fill="url(#fade)"/></mask></defs><polygon points="${q[0].x.toFixed(1)},100 ${p} 300,100" fill="url(#bb)" mask="url(#low)"/><polyline points="${p}" fill="none" stroke="url(#bb)" stroke-width="6" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>`;
      }
      return `<div class="bb"><div class="gr"><div class="cap"><span>Body Battery</span><span data-cap>${cap(z => `<b>${z}</b>`)}</span></div></div><div class="plot${this._c.battery_style === 'bars' ? ' bars2' : ''}" role="img" aria-label="Body Battery, ${cap(z => z)}, ${L('maintenant', 'now')} ${fmt(now)}" data-line="${esc(JSON.stringify(line))}">${[100, 50].map(z => `<u style="top:${100 - z}%">${z === 100 ? '<span>100</span>' : ''}</u>`).join('')}${plot}${marks.map(i => { const x = pc(bb[i].t); return `<span class="pt${x < 3 ? ' l' : x > 97 ? ' r' : ''}" style="left:${x}%;top:${100 - v[i]}%"><b>${fmt(v[i])}</b></span>`; }).join('')}</div></div>`;
    }
    // The stages one after the other, when Garmin gave them for the night on display.
    _hypnogram() {
      if (this._c.sleep_stages !== 'timeline' || this._c.show_graphs === false) return '';
      const l = (this._hass.states[this._form]?.attributes.stages || []).map(([a, b, k]) => ({s:Number(a) * 1000, f:Number(b) * 1000, k})).filter(x => STAGE[x.k] && x.f > x.s), bed = +new Date(this._s('bedtime')?.state);
      if (!l.length || !(Math.abs(l[0].s - bed) < 18e5)) return '';
      const t0 = l[0].s, end = l.at(-1).f, x = t => (t - t0) / (end - t0) * 100, rows = Object.keys(STAGE), top = k => rows.indexOf(k) * 26, name = L('Phases de la nuit', 'Stages of the night'), hours = b => `${L('de', 'from')} ${b(clockAt(t0))} ${L('à', 'to')} ${b(clockAt(end))}`;
      const line = []; for (const e of l) for (let at = e.s; at < e.f; at += 3e5) line.push([Math.round(x(at) * 3), `${clockAt(at)}${L(' :', ':')} ${t(STAGE[e.k][0])}`]);
      return `<div class="gr"><div class="cap"><span>${name}</span><span data-cap>${hours(z => `<b>${z}</b>`)}</span></div><div class="hy" role="img" aria-label="${name}, ${hours(z => z)}" data-line="${esc(JSON.stringify(line))}">${l.map((e, i) => { const y = top(e.k), o = i ? top(l[i - 1].k) : y; return `${y === o ? '' : `<u style="left:${x(e.s).toFixed(2)}%;top:${Math.min(y, o) + 10}px;height:${Math.abs(y - o)}px"></u>`}<i style="left:${x(e.s).toFixed(2)}%;width:${(x(e.f) - x(e.s)).toFixed(2)}%;top:${y}px;background:var(--${STAGE[e.k][1]})"></i>`; }).join('')}</div></div>`;
    }
    _update() {
      const v = this._attr('version'); if (!v || v === VERSION) return '';
      const n = x => x.split('.').reduce((a, b) => a * 1000 + (parseInt(b) || 0), 0);
      return n(v) > n(VERSION) ? `<div class="upd"><span>${L('Hygie a été mis à jour. Recharge la page pour voir la nouvelle carte.', 'Hygie has been updated. Reload the page to see the new card.')}</span><button class="act" data-reload>${L('Recharger', 'Reload')}</button></div>` : `<div class="upd"><span>${L('Redémarre Home Assistant pour terminer la mise à jour de Hygie.', 'Restart Home Assistant to finish updating Hygie.')}</span></div>`; }
    connectedCallback() { clearInterval(this._tick); this._tick = setInterval(() => { if (this._hass && this._c) this._render(); }, 3e5); }
    disconnectedCallback() { clearInterval(this._tick); }
    _synced() {
      const s = this._hass.states[this._map.last_synced]; if (!s || s.state === 'unavailable') return '';
      const at = new Date(s.state), hh = isNaN(at) ? '' : clockAt(at), ago = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(at).setHours(0, 0, 0, 0)) / 864e5);
      const say = isNaN(at) ? L('rien reçu aujourd’hui', 'nothing received today') : ago <= 0 ? L(`synchronisée à ${hh}`, `synced at ${hh}`) : ago === 1 ? L(`synchronisée hier à ${hh}`, `synced yesterday at ${hh}`) : L('synchronisée le ', 'synced on ') + date(at, {day:'numeric', month:'long'});
      const late = isNaN(at) ? new Date().getHours() >= 3 : Date.now() - at > 3 * 36e5;
      const hint = L('Ouvrir Garmin Connect', 'Open Garmin Connect');
      return `<a class="r sy${late ? ' late' : ''}" href="${garminApp()}" target="_blank" rel="noreferrer" title="${hint}" aria-label="${say}. ${hint}">${icon('watch')}${say}</a>`; }
    // The page of the integration is only open to administrators.
    _settings() { const hint = L('Paramètres de Hygie', 'Hygie settings');
      return this._c.show_settings === false || !this._hass.user?.is_admin ? '' : `<button class="gear" data-config title="${hint}" aria-label="${hint}">${icon('cog-outline')}</button>`; }
    _forme() {
      const bb = this._n('body_battery_most_recent'), rk = this._pick('training_readiness','morning_training_readiness'), rd = this._n(rk), sl = this._n('sleep_score'), hrv = HRV[this._s('hrv_status')?.state], rec = this._min('recovery_time');
      if ([bb, rd, sl].every(x => x == null)) return '';
      const col = v => v >= 60 ? 'calm' : v >= 30 ? 'level1' : 'level3';
      const lv = LEVEL[this._hass.states[this._form]?.state], why = (this._hass.states[this._form]?.attributes.reasons || []).filter(r => !(r === 'low_hrv' && this._offDays.has('hrv'))).map(r => WHY[r]).filter(Boolean).map(t);
      const phrase = lv ? `${t(lv)}.` : '';
      const tag = (k, l, v, c) => `<span class="tag" style="--c:var(--${c})"${this._a(k)}>${t(l)} <b>${v}</b></span>`;
      const st = this._n('total_steps'), go = this._n('daily_step_goal'), lim = v => v >= 80 ? 'calm' : v >= 60 ? 'level1' : 'level3';
      const ring = (k, l, v, max, c, w, sub = '') => v == null ? '' : `<div class="ring" style="--w:${w}px;--c:var(--${c})"${this._a(k)}><svg viewBox="0 0 100 100" aria-hidden="true"><circle class="bg" cx="50" cy="50" r="45"/><circle class="fg" cx="50" cy="50" r="45" pathLength="100" stroke-dasharray="${clamp(v / max * 100, 0.1, 100).toFixed(1)} 200"/></svg><span class="c">${v >= 1000 ? `${fmt(v / 1000, 1)}${L(' k', 'k')}` : fmt(v)}${sub ? `<small>${t(sub)}</small>` : ''}</span><span>${t(l)}</span></div>`;
      if (this._compact) { const rings = [ring('body_battery_most_recent', 'Body Battery', bb, 100, col(bb ?? 0), 66), ring(rk, 'Préparation', rd, 100, col(rd ?? 0), 66), ring('sleep_score', 'Sommeil', sl, 100, lim(sl ?? 0), 66), go ? ring('total_steps', 'Pas', st, go, st >= go ? 'calm' : 'cold', 66) : ''].join('');
        return `<section class="mini"><div class="in"><div class="h"><span class="ic" style="--c:var(--calm)">${icon('heart-pulse')}</span>${this._title}${this._synced()}</div><div class="row0"><p class="phrase">${phrase}</p><div class="rings">${rings}</div></div></div></section>`; }
      const small = [bb != null && ring(rk, 'Préparation', rd, 100, col(rd), 78), ring('sleep_score', 'Sommeil', sl, 100, lim(sl), 78), go ? ring('total_steps', 'Pas', st, go, st >= go ? 'calm' : 'cold', 78) : ''].filter(Boolean).join('');
      const big = bb != null ? ring('body_battery_most_recent', 'Body Battery', bb, 100, col(bb), 156, this._n('body_battery_charged') != null ? `+${fmt(this._n('body_battery_charged'))} / −${fmt(this._n('body_battery_drained'))}` : 'sur 100') : ring(rk, 'Préparation', rd, 100, col(rd ?? 0), 156, 'sur 100');
      return `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--calm)">${icon('heart-pulse')}</span>${this._title}${this._synced()}${this._settings()}</div><div class="hero">${big}<div class="say"><div><p class="phrase">${phrase}</p>${why.length ? `<p class="why">${why.join(', ').replace(/^./, x => x.toUpperCase())}.</p>` : ''}</div><div class="rings">${small}<div class="tags">${hrv ? tag('hrv_status','VFC',t(hrv[0]),hrv[1]) : ''}${rec != null ? tag('recovery_time','Récupération',rec < 60 ? L('terminée', 'complete') : hm(rec),rec > 2160 ? 'level2' : 'cold') : ''}</div></div></div></div></div></section>`; }
    _rapport() {
      if (this._hass.states[this._own.ai]?.state !== 'on') return '';
      const s = this._hass.states[this._own.report], body = s?.attributes.text, at = body && new Date(s.state);
      if (this._err && s?.state !== this._errAt) this._err = '';
      const busy = this._busy || s?.attributes.writing, btn = this._own.generate_report ? `<button class="act" data-gen${busy ? ' disabled' : ''}>${busy ? L('Rédaction…', 'Writing…') : L('Actualiser', 'Refresh')}</button>` : '';
      return this._sec('text-box-outline', KIND[s?.attributes.kind] || 'Rapport IA', `<p class="rap">${this._err ? esc(this._err.replace('Validation error: ', '')) : body ? esc(body) : L('Aucun rapport pour le moment.', 'No report yet.')}</p>${at && !isNaN(at) ? `<span class="s">${L(`Rédigé par IA ${date(at, {weekday:'long'})} à ${clockAt(at)}. Ce n’est pas un avis médical.`, `Written by AI on ${date(at, {weekday:'long'})} at ${clockAt(at)}. This is not medical advice.`)}</span>` : ''}`, btn);
    }
    async _generate() {
      if (this._busy) return; this._busy = true; this._err = ''; this._render();
      try { await this._hass.callService('button', 'press', {entity_id:this._own.generate_report}, undefined, false); }
      catch (e) { this._err = ({already_running:L('Un rapport est déjà en cours de rédaction. Il s’affichera ici.', 'A report is already being written. It will appear here.'), ai_timeout:L('L’IA n’a pas répondu à temps. Réessaie dans quelques minutes.', 'The AI did not answer in time. Try again in a few minutes.'), no_model:L('Choisis d’abord un modèle d’IA dans les réglages de Hygie.', 'First choose an AI model in the Hygie settings.')})[e.translation_key] || L(`Le rapport n’a pas pu être rédigé : ${e.message || 'erreur inconnue'}`, `The report could not be written: ${e.message || 'unknown error'}`); }
      this._errAt = this._hass.states[this._own.report]?.state; this._busy = false; this._render();
    }
    _activite() { const st = this._n('total_steps'), go = this._n('daily_step_goal'), d = this._n('total_distance'), du = this._s('total_distance')?.attributes.unit_of_measurement, im = this._min('total_intensity_minutes'), ig = this._min('intensity_goal');
      return this._sec('walk','Activité',`<div class="g">${this._m('total_steps','Pas',fmt(st),'',go ? L(`objectif ${fmt(go)}`, `goal ${fmt(go)}`) : '',go && st != null ? [st/go*100,'calm'] : null)}${this._m('total_distance','Distance',fmt(d == null ? null : du === 'm' ? d/1000 : du === 'ft' ? d/5280 : d,1),du === 'ft' ? 'mi' : du === 'm' ? 'km' : du || 'km')}${this._m('floors_ascended','Étages montés',fmt(this._n('floors_ascended')))}${this._m('active_calories','Calories actives',fmt(this._n('active_calories')),'kcal')}${this._m('total_intensity_minutes','Minutes intensives',fmt(im),'min',ig ? L(`aujourd’hui, ${fmt(this._weeks().at(-1)?.v ?? im)} sur ${fmt(ig)} cette semaine`, `today, ${fmt(this._weeks().at(-1)?.v ?? im)} of ${fmt(ig)} this week`) : '')}</div>`.replace('<div class="g"></div>','')+this._awake()+this._bars('steps','Pas',v => v >= 1000 ? `${fmt(v/1000,1)}${L(' k', 'k')}` : fmt(v),'calm',go)+this._weekBars(ig),'','activity'); }
    _coeur() { const a7 = this._n('last_7_days_avg_resting_heart_rate'), lo = this._n('min_heart_rate'), hi = this._n('max_heart_rate'), ls = this._n('lowest_spo2'), sk = this._pick('latest_spo2','avg_spo2');
      return this._sec('heart-outline','Cœur et oxygène',`<div class="g">${this._m('resting_heart_rate','Au repos',fmt(this._n('resting_heart_rate')),'bpm',a7 != null ? L(`moyenne 7 jours : ${fmt(a7)}`, `7-day average: ${fmt(a7)}`) : '')}${this._m('latest_heart_rate','Dernière mesure',fmt(this._n('latest_heart_rate')),'bpm',lo != null && hi != null ? L(`de ${fmt(lo)} à ${fmt(hi)} aujourd’hui`, `${fmt(lo)} to ${fmt(hi)} today`) : '')}${this._m(sk,'Oxymètre (SpO₂)',fmt(this._n(sk)),'%',ls != null ? L(`minimum ${fmt(ls)} %`, `lowest ${fmt(ls)}%`) : '')}${this._m('latest_respiration','Respiration',fmt(this._n('latest_respiration')),'par min')}${this._n('diastolic_blood_pressure') != null ? this._m('systolic_blood_pressure','Tension',this._n('systolic_blood_pressure') == null ? null : `${fmt(this._n('systolic_blood_pressure'))}/${fmt(this._n('diastolic_blood_pressure'))}`,'mmHg') : ''}${this._fitness()}${this._m('vascular_age','Âge vasculaire',years(this._n('vascular_age')),'ans','',null,false,this._arrow('vascular_age'))}${this._m('pulse_wave_velocity','Vitesse d’onde de pouls',fmt(this._n('pulse_wave_velocity'),1),'m/s')}</div>`.replace('<div class="g"></div>','')+this._line('rhr','Pouls au repos','bpm','heat'),'','heart'); }
    _sommeil() { const clock = k => { const d = new Date(this._s(k)?.state); return isNaN(d) ? '' : clockAt(d); }, sc = this._n('sleep_score'), q = SLEEPQ[String(this._s('sleep_score')?.attributes.qualifier || '').toLowerCase()], sum = ['deep_sleep','light_sleep','rem_sleep'].reduce((n, k) => n + (this._min(k) || 0), 0), du = this._min('total_sleep_duration') ?? (sum || null), ne = this._min('sleep_need');
      const parts = [['Profond',this._min('deep_sleep'),'var(--wind)'],['Léger',this._min('light_sleep'),'var(--cold)'],['Paradoxal',this._min('rem_sleep'),'var(--calm)'],['Éveillé',this._min('awake_sleep'),'var(--level2)']], hy = this._hypnogram(), w = hy ? hy + this._legend(parts) : this._stack(parts);
      const g = this._m('sleep_score','Score',fmt(sc),'/ 100',q ? t(q[0]) : '') + this._m(this._n('total_sleep_duration') != null ? 'total_sleep_duration' : 'light_sleep','Durée',hm(du),'',[clock('bedtime') && clock('wake_time') && `${clock('bedtime')} ${L('à', 'to')} ${clock('wake_time')}`, ne && `${L('besoin', 'need')} ${hm(ne)}`].filter(Boolean).join(', ')) + this._m('avg_sleep_heart_rate','Pouls moyen',fmt(this._n('avg_sleep_heart_rate')),'bpm') + this._m('sleep_body_battery_change','Body Battery',this._n('sleep_body_battery_change') == null ? null : (this._n('sleep_body_battery_change') > 0 ? '+' : '') + fmt(this._n('sleep_body_battery_change')),'',t('gagné cette nuit')) + this._restless() + this._peak() + this._nap(du) + this._skin();
      return this._sec('weather-night','Sommeil',(g ? `<div class="g">${g}</div>` : '') + w+this._nightStress()+(this._nights()||this._bars('sleep','Sommeil',v => `${Math.floor(Math.round(v)/60)}h${String(Math.round(v)%60).padStart(2,'0')}`,'wind',ne))+this._naps()+this._line('sleep_score','Score de sommeil','sur 100','wind')+this._room(),'','sleep'); }
    _stress() { const q = STRESS[this._s('stress_qualifier')?.state], a = this._n('avg_stress_level');
      return this._sec('head-heart-outline','Stress',this._stack([['Repos',this._min('rest_stress_duration'),'var(--cold)'],['Faible',this._min('low_stress_duration'),'var(--level1)'],['Moyen',this._min('medium_stress_duration'),'var(--level2)'],['Élevé',this._min('high_stress_duration'),'var(--level3)']])+this._line('stress','Stress moyen','sur 100','level2'),[a != null && `${L('moyenne', 'average')} ${fmt(a)}`,q && t(q[0])].filter(Boolean).join(', '),'stress'); }
    _entrainement() { const ld = this._hass.states[this._form]?.attributes.training_load || {}, ts = TRAIN[this._s('training_status')?.state], h = HRV[this._s('hrv_status')?.state], n = this._n('hrv_last_night_avg'), w = this._n('hrv_weekly_avg'), b = this._s('hrv_baseline')?.attributes || {}, vk = this._pick('vo2_max','vo2_max_cycling'), heat = this._n('heat_acclimation'), alt = this._n('altitude_acclimation');
      const base = b.balancedLow && b.balancedUpper ? `, ${L('plage', 'range')} ${b.balancedLow}–${b.balancedUpper}` : '';
      return this._sec('chart-timeline-variant','Entraînement',`<div class="g">${ts && this._s('training_status').state !== 'no_status' ? this._m('training_status','Statut',t(ts[0]),'','',null,true) : ''}${h ? this._m('hrv_status','Statut VFC',t(h[0]),'',[n != null && `${L('nuit', 'night')} ${fmt(n)} ms`,w != null && `${L('7 jours', '7 days')} ${fmt(w)} ms`].filter(Boolean).join(', ') + base,null,true) : n != null ? this._m('hrv_last_night_avg','VFC de la nuit',fmt(n),'ms',t('statut Garmin pas encore disponible')) : ''}${this._m(vk,'VO₂ max',fmt(this._n(vk)))}${this._order?.includes('coeur') ? '' : this._fitness()}${this._m('endurance_score','Score d’endurance',fmt(this._n('endurance_score')))}${this._m('hill_score','Score en côte',fmt(this._n('hill_score')))}${ld.acute != null ? this._m('training_status','Charge aiguë',fmt(ld.acute),'',ld.range_high ? L(`plage conseillée ${fmt(ld.range_low)} à ${fmt(ld.range_high)}`, `optimal range ${fmt(ld.range_low)} to ${fmt(ld.range_high)}`) : '') : ''}${FOCUS[ld.focus] ? this._m('training_status','Équilibre de charge',t(FOCUS[ld.focus]),'','',null,true) : ''}${this._m('lactate_threshold_hr','Seuil lactique',fmt(this._n('lactate_threshold_hr')),'bpm')}${this._m('ftp_cycling','FTP vélo',fmt(this._n('ftp_cycling')),'W')}${heat > 0 ? this._m('heat_acclimation','Habitué à la chaleur',fmt(heat),'%') : ''}${alt > 0 ? this._m('altitude_acclimation','Habitué à l’altitude',fmt(alt),this._s('altitude_acclimation').attributes.unit_of_measurement || 'm') : ''}</div>`.replace('<div class="g"></div>','')+this._line('hrv','VFC nocturne','ms','calm'),'','training'); }
    // Ages move slowly: an arrow over three months, flat under half a year.
    _arrow(k) { const d = this._hist[k], v = this._n(k); if (v == null || !d?.length || Date.now() - d[0].t < 7*864e5) return '';
      const df = v - d[0].v, days = Math.round((Date.now() - d[0].t) / 864e5), [ic, fr, en] = df >= .5 ? ['arrow-top-right', 'en hausse', 'rising'] : df <= -.5 ? ['arrow-bottom-right', 'en baisse', 'falling'] : ['minus', 'stable', 'steady'], hint = L(`${fr} sur ${days} jours`, `${en} over ${days} days`);
      return `<span class="ar" role="img" title="${hint}" aria-label="${hint}">${icon(ic)}</span>`; }
    _fitness() { const v = this._n('fitness_age'), real = this._n('chronological_age'), best = this._n('achievable_fitness_age');
      return this._m('fitness_age','Âge physique',fmt(v,1),'ans',[real != null && `${L('âge réel', 'actual age')} ${fmt(real)}`, v != null && best != null && v - best >= .1 && `${L('atteignable', 'achievable')} ${fmt(best,1)}`].filter(Boolean).join(', '),null,false,this._arrow('fitness_age')); }
    // Change between the first and the last day known, once a week separates them.
    _trend(k) { const d = this._hist[k], at = this._s(k)?.attributes.measurement_time || this._s('weight')?.attributes.measurement_time, days = d?.length > 1 ? Math.round((d.at(-1).t - d[0].t) / 864e5) : 0;
      return {stale: !!at && Date.now() - new Date(at) > 14*864e5, days, long: days >= 7, first: d?.[0]?.t, loaded: !!d}; }
    _change(k, unit) { const x = this._trend(k); if (x.stale || !x.long) return ''; const d = this._hist[k], df = d.at(-1).v - d[0].v, sign = n => n > 0 ? '+' : '−', size = fmt(Math.abs(df),1), pc = Math.abs(df / d[0].v * 100), over = L(`en\u00a0${x.days}\u00a0jours`, `in\u00a0${x.days}\u00a0days`);
      if (Math.abs(df) < .05) return L(`stable sur ${x.days} jours`, `steady over ${x.days} days`);
      // A share of body weight is already a percentage: its change is given in points.
      return unit === '%' ? `${sign(df)}${size} ${L(`point${Math.abs(df) >= 1.95 ? 's' : ''}`, 'pts')} ${over}` : `${sign(df)}${size} ${unit}${Number.isFinite(pc) ? ` (${sign(df)}${fmt(pc,1)}${L('\u00a0', '')}%)` : ''} ${over}`; }
    _corps() { const wk = 'weight', w = this._n(wk); if (w == null && !this._off.has(wk)) return ''; const at = this._s(wk)?.attributes.measurement_time, {stale, days, long, first, loaded} = this._trend(wk), fk = 'fat_ratio', mk = 'muscle_mass', unit = k => this._s(k)?.attributes.unit_of_measurement || 'kg', ready = first && first + 7*864e5;
      const wait = ready > Date.now() ? L(`La courbe et les tendances s’afficheront à partir du ${date(ready, {day:'numeric', month:'long'})}, après 7 jours de mesures.`, `The chart and trends will appear from ${date(ready, {day:'numeric', month:'long'})}, after 7 days of readings.`) : L('La courbe et les tendances s’afficheront après 7 jours de mesures.', 'The chart and trends will appear after 7 days of readings.');
      const g = this._m(fk,'Masse grasse',fmt(this._n(fk),1),'%',this._change(fk,'%')) + this._m(mk,'Masse musculaire',fmt(this._n(mk),1),unit(mk),this._change(mk,unit(mk))) + this._m('bmi','IMC',fmt(this._n('bmi'),1)) + this._m('fat_free_mass','Masse maigre',fmt(this._n('fat_free_mass'),1),unit('fat_free_mass'));
      if (w == null && !g) return '';
      return this._sec('scale-bathroom','Corps',`<div class="body"><div class="g">${this._m(wk,'Poids',fmt(w,1),unit(wk),this._change(wk,unit(wk)))}${g}</div>${w == null || stale || !loaded ? '' : long ? `<div>${this._spark(wk)}<span class="s">${L(`Poids, ${days} derniers jours`, `Weight, last ${days} days`)}</span></div>` : `<p class="s wait">${icon('chart-line')}<span>${esc(wait)}</span></p>`}</div>`,stale ? L('pesée du ', 'weighed on ') + date(at, {day:'numeric', month:'long', year:'numeric'}) : '',w == null ? '' : 'body'); }
    _seances() { const o = k => { const s = this._hass.states[this._own[k]]; const v = s && parseFloat(s.state); return Number.isFinite(v) ? v : null; }, n7 = o('sessions_7d'), ds = o('days_since_session'), wk = n7 ? L(`${fmt(n7)} en 7 jours, ${hm(o('minutes_7d'))}`, `${fmt(n7)} in 7 days, ${hm(o('minutes_7d'))}`) : ds != null ? L(`dernière il y a ${fmt(ds)} jour${ds > 1 ? 's' : ''}`, `last one ${fmt(ds)} ${many(ds, 'day')} ago`) : ''; const l = [...(this._s('last_activities')?.attributes.last_activities || [])].sort((a, b) => String(b.startTime).localeCompare(String(a.startTime))).slice(0, 4);
      return this._sec('dumbbell','Dernières séances',l.map(a => { const ty = String(a.activityType?.typeKey || a.activityType || ''), sp = SPORT.find(x => x[0].test(ty)) || [0,'heart-pulse','Séance'], dt = new Date(String(a.startTime).replace(' ', 'T'));
        return `<div class="row">${icon(sp[1])}<div><b>${esc(a.activityName || t(sp[2]))}</b><span class="s">${isNaN(dt) ? '' : date(dt, {weekday:'long', day:'numeric', month:'long'})}</span></div><div class="e"><b>${hm(((a.distance > 100 ? a.movingDuration || a.duration : a.duration || a.movingDuration) || 0)/60)}</b><span class="s">${[a.distance > 100 && (MI ? `${fmt(a.distance/1609.344,1)} mi` : `${fmt(a.distance/1000,1)} km`),!this._offDays.has('rhr') && Number(a.averageHR) > 0 && `${fmt(Number(a.averageHR))} bpm`].filter(Boolean).join(', ')}</span></div></div>`; }).join(''), wk); }

    get _outing() { return this._hass.states[this._form]?.attributes.outing; }
    // Home Assistant serves the map since 2026.9, with a token that changes every half hour. Before that, OpenStreetMap does.
    async _loadTiles() {
      const now = Date.now(); if (!Array.isArray(this._outing?.route) || this._outing.route.length < 2 || (this._tAt && now - this._tAt < 12e5)) return; this._tAt = now;
      let token = null; try { token = (await this._hass.callWS({type:'map_tiles/access_token'}))?.token; } catch (e) { /* before 2026.9 */ }
      this._tiles = token ? (z, x, y) => `/api/map_tiles/raster/${z}/${x}/${y}.png?token=${encodeURIComponent(token)}` : (z, x, y) => `https://tile.openstreetmap.org/${z}/${x}/${y}.png`; this._render();
    }
    // A still map: the tiles and the route share one frame, sized in percent, so it scales with the card.
    _frame(line, w, h, cls) {
      const world = ([lat, lon]) => { const s = Math.sin(lat * Math.PI / 180); return [(lon + 180) / 360, .5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)]; };
      const p = line.map(world), xs = p.map(q => q[0]), ys = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const size = Math.min(w * .84 / Math.max(x1 - x0, 1e-9), h * .8 / Math.max(y1 - y0, 1e-9), 256 * 2 ** 16.4), z = clamp(Math.round(Math.log2(size / 256)), 1, 17), n = 2 ** z, tile = size / n, left = (x0 + x1) / 2 * size - w / 2, top = (y0 + y1) / 2 * size - h / 2;
      let img = ''; if (this._tiles) for (let y = Math.max(0, Math.floor(top / tile)); y <= Math.min(n - 1, Math.floor((top + h) / tile)); y++) for (let x = Math.floor(left / tile); x <= Math.floor((left + w) / tile); x++)
        img += `<img src="${esc(this._tiles(z, ((x % n) + n) % n, y))}" alt="" loading="lazy" decoding="async" referrerpolicy="strict-origin-when-cross-origin" style="left:${((x * tile - left) / w * 100).toFixed(3)}%;top:${((y * tile - top) / h * 100).toFixed(3)}%;width:${(tile / w * 100 + .05).toFixed(3)}%;height:${(tile / h * 100 + .05).toFixed(3)}%">`;
      const at = p.map(q => [(q[0] * size - left).toFixed(1), (q[1] * size - top).toFixed(1)]), pts = at.map(q => q.join()).join(' ');
      return `<div class="${cls}">${img}<svg viewBox="0 0 ${w} ${h}" aria-hidden="true"><polyline class="b" points="${pts}"/><polyline points="${pts}"/><circle cx="${at[0][0]}" cy="${at[0][1]}" r="7"/></svg></div>`; }
    _sortie() {
      const o = this._outing; if (!o || typeof o !== 'object') return ''; const num = v => v == null || v === '' ? NaN : Number(v), ty = String(o.type || ''), sp = OUT.find(x => x[0].test(ty)) || [0,'map-marker-path','Séance'], dt = new Date(o.start), pulse = !this._offDays.has('rhr');
      const run = /run/.test(ty), km = num(o.km), dist = v => MI ? v / 1.609344 : v, metres = v => MI ? v * 3.28084 : v, mu = MI ? 'ft' : 'm', ku = MI ? 'mi' : 'km';
      // Runners read a pace, everyone else a speed.
      const pace = v => { const s = Math.round(3600 / dist(v)); return Number.isFinite(s) ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` : '–'; }, sName = run ? 'Allure moyenne' : 'Vitesse moyenne', su = run ? `/${ku}` : `${ku}/h`, speed = v => run ? pace(v) : fmt(dist(v), 1);
      const climb = num(o.climb), g = this._m('last_activity','Distance',Number.isFinite(km) ? fmt(dist(km),1) : null,ku) + this._m('last_activity','Durée',Number.isFinite(num(o.minutes)) ? hm(num(o.minutes)) : null) + this._m('last_activity','Dénivelé',Number.isFinite(climb) ? fmt(metres(climb)) : null,mu) + this._m('last_activity',sName,num(o.speed) > 0 ? speed(num(o.speed)) : null,su) + (pulse ? this._m('last_activity','Pouls moyen',num(o.hr) > 0 ? fmt(o.hr) : null,'bpm') : '') + this._m('last_activity','Charge',num(o.load) > 0 ? fmt(o.load) : null);
      const line = (Array.isArray(o.route) ? o.route : []).map(p => Array.isArray(p) ? p.map(Number) : []).filter(p => p.length === 2 && p.every(Number.isFinite) && Math.abs(p[0]) < 85);
      const map = line.length > 1 ? `<div class="map${this._hass.themes?.darkMode ? ' dark' : ''}" role="img" aria-label="${L('Carte du parcours', 'Map of the route')}">${this._frame(line,800,340,'w')}${this._frame(line,400,300,'n')}<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a></div>` : o.route_possible === true ? `<p class="s wait">${icon('map-outline')}<span>${L('La carte du parcours apparaîtra après ta prochaine sortie GPS.', 'The map of the route will appear after your next GPS outing.')}</span></p>` : '';
      const zs = pulse && Array.isArray(o.zones) ? o.zones.map((v, i) => [`Zone ${i + 1}`, num(v), ['var(--cold)','var(--calm)','var(--level1)','var(--level2)','var(--level3)'][i]]).filter(x => x[2] && x[1] >= .5) : [], zones = zs.length ? `<div class="gr"><div class="cap"><span>${L('Temps par zone cardiaque', 'Time in heart rate zones')}</span></div>${this._stack(zs)}</div>` : '';
      const text = this._hass.states[this._own.ai]?.state === 'on' && typeof o.analysis === 'string' ? o.analysis : '';
      return this._sec(sp[1],'Dernière sortie',map + (g ? `<div class="g">${g}</div>` : '') + zones + this._compared(o.comparison, {run, sName, su, speed, pulse, dist, metres, mu, sport:t(sp[2])}) + (text ? `<div class="ana"><span class="t">${icon('text-box-outline')}${L('Analyse de la sortie, par IA', 'Analysis of the outing, by AI')}</span><p>${esc(text)}</p></div>` : ''),`${t(sp[2])}${isNaN(dt) ? '' : `, ${date(dt, {weekday:'long', day:'numeric', month:'long'})}`}`); }
    _compared(c, x) {
      if (!c || typeof c !== 'object') return `<div class="cmp"><p>${L('Pas encore de sortie comparable. Hygie garde celle-ci pour les prochaines.', 'No comparable outing yet. Hygie keeps this one for the next ones.')}</p></div>`;
      const n = Number(c.count) || 0, rows = c.rows || {}, near = c.kind === 'similar';
      const row = (k, name, show, unit, diff) => { const [a, b] = Array.isArray(rows[k]) ? rows[k].map(Number) : []; if (!(a > 0 && b > 0)) return ''; const d = diff(a, b); return `<div><span>${t(name)}</span><b>${show(a)} ${unit}</b><i>${d[0] ? `${icon(d[0] > 0 ? 'arrow-top-right' : 'arrow-bottom-right')}${d[0] > 0 ? '+' : '−'}${d[1]} ${unit}` : `${icon('minus')}${L('stable', 'steady')}`}</i></div>`; };
      const plain = (by, digits) => (a, b) => { const d = Number((by(a) - by(b)).toFixed(digits)); return [d, fmt(Math.abs(d), digits)]; }, same = v => v;
      const secs = (a, b) => { const s = v => Math.round(3600 / x.dist(v)), d = s(a) - s(b), m = Math.abs(d); return [d, `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`]; };
      const body = row('speed', x.sName, x.speed, x.su, x.run ? secs : plain(x.dist, 1)) + (x.pulse ? row('hr', 'Pouls moyen', v => fmt(v), 'bpm', plain(same, 0)) : '') + row('climbing', 'Montée par heure', v => fmt(x.metres(v)), `${x.mu}/h`, plain(x.metres, 0));
      const size = Number(c.size), days = Number(c.longest_in_days), place = near || !(size > 0) ? '' : (size >= 1.3 ? L(`Grande sortie : ${fmt(size, 1)} fois ta distance habituelle`, `Big outing: ${fmt(size, 1)} times your usual distance`) : size <= .75 ? L('Petite sortie, plus courte que d’habitude', 'Small outing, shorter than usual') : L('Distance habituelle', 'Usual distance')) + (days > 0 ? L(`, la plus longue depuis ${fmt(days)} jours`, `, the longest in ${fmt(days)} days`) : '') + '. ';
      const intro = near ? L(`Face à ${n > 1 ? `tes ${fmt(n)} sorties comparables` : 'ta sortie comparable'} (${x.sport}, distance et dénivelé proches)`, `Against your ${n > 1 ? `${fmt(n)} similar outings` : 'similar outing'} (${x.sport}, close distance and climb)`) : place + L(`Aucune sortie proche : de simples repères face à tes ${fmt(n)} précédentes (${x.sport}), pas une mesure de progrès.`, `No similar outing: only a reference against your ${fmt(n)} earlier ones (${x.sport}), not a measure of progress.`);
      return `<div class="cmp"><p>${intro}</p>${body}</div>`; }

    async _loadBattery() {
      const id = this._map.body_battery_most_recent, now = Date.now();
      if (!id || !this._hass.callWS || (this._bAt && now - this._bAt < 3e5 && this._bId === id)) return; this._bAt = now; this._bId = id;
      try { const r = await this._hass.callWS({type:'history/history_during_period', start_time:new Date(now - 864e5).toISOString(), entity_ids:[id], minimal_response:true, no_attributes:true, significant_changes_only:false});
        this._bb = (r[id] || []).map(x => ({t:(x.lc ?? x.lu) * 1000, v:parseFloat(x.s)})).filter(x => Number.isFinite(x.v));
        if (this._bb.length) this._bb.push({t:now, v:this._bb.at(-1).v}); this._render(); } catch (e) { console.warn('hygie-card: chart unavailable', e); }
    }
    async _loadHistory() {
      const days = {weight:30, fat_ratio:30, muscle_mass:30, vascular_age:90, fitness_age:90}, ks = Object.keys(days).filter(k => this._map[k] && !this._off.has(k)), ids = ks.map(k => this._map[k]), key = ids.join(), now = Date.now();
      if (!ids.length || !this._hass.callWS || (this._hAt && now - this._hAt < 3600e3 && this._hId === key)) return; this._hAt = now; this._hId = key;
      try { const r = await this._hass.callWS({type:'recorder/statistics_during_period', start_time:new Date(now - 90*864e5).toISOString(), statistic_ids:ids, period:'day', types:['mean']});
        ks.forEach((k, i) => { this._hist[k] = (r[ids[i]] || []).map(x => ({t:+new Date(x.start), v:x.mean})).filter(x => x.v != null && x.t >= now - days[k] * 864e5); }); this._render(); } catch (e) { console.warn('hygie-card: history unavailable', e); }
    }
    _render() {
      this._drawn = true; const view = VIEWS.find(x => x[0] === this._c.view), order = this._compact ? ['forme'] : view?.[2] || (view || !this._c.sections?.length ? SECTIONS.map(x => x[0]) : this._c.sections);
      const known = order.filter(s => SECTIONS.some(x => x[0] === s)), wide = s => ['forme','journee','rapport'].includes(s), draw = l => l.map(s => this['_' + s]()).join('');
      this._order = known;
      const rest = draw(known.filter(s => !wide(s))), body = draw(known.filter(wide)) + (rest && `<div class="cols">${rest}</div>`);
      const html = `<style>${CSS}</style><ha-card class="${this._c.background_mode === 'theme' ? 'theme' : ''}">${this._update()}${body || `<section><div class="in"><div class="h">${icon('heart-pulse')}${this._title}</div><div class="empty">${this._form ? L('Aucune mesure disponible pour le moment. Vérifiez que Garmin Connect ou Withings est bien connecté.', 'No readings available yet. Check that Garmin Connect or Withings is connected.') : L('Ajoutez d’abord l’intégration Hygie dans Paramètres, Appareils et services.', 'First add the Hygie integration in Settings, Devices & services.')}</div></div></section>`}</ha-card>`;
      if (html !== this._html) { this._html = html; this.shadowRoot.innerHTML = html; }
    }
  }
  if (!customElements.get('hygie-card')) customElements.define('hygie-card', HygieCard);
  speak(document.querySelector?.('home-assistant')?.hass);
  window.customCards = window.customCards || [];
  if (!window.customCards.some(c => c.type === 'hygie-card')) window.customCards.push({type:'hygie-card', name:'Hygie', description:L('Santé et sport du jour', 'Your health and training today'), preview:false});
  console.info(`HYGIE-CARD ${VERSION}`);
})();
