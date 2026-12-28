/* Carte Hygie 0.8.0 */
(() => {
  const VERSION = '0.8.0';
  const SECTIONS = [['forme','Forme du jour'],['journee','Ma journée'],['rapport','Rapport IA'],['normale','Ma normale'],['sommeil','Sommeil'],['coeur','Cœur et oxygène'],['stress','Stress'],['corps','Corps'],['activite','Activité'],['entrainement','Entraînement'],['seances','Dernières séances']];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
  const icon = n => `<ha-icon icon="mdi:${n}"></ha-icon>`;
  const fmt = (v, d = 0) => v == null ? '–' : v.toLocaleString('fr-FR', {minimumFractionDigits: d, maximumFractionDigits: d});
  const hm = m => m == null ? '–' : m < 60 ? `${Math.round(m)} min` : `${Math.floor(Math.round(m) / 60)} h ${String(Math.round(m) % 60).padStart(2, '0')}`;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  const TRAIN = {peaking:['Pic de forme','calm'],productive:['Productif','calm'],maintaining:['Maintien','calm'],recovery:['Récupération','cold'],unproductive:['Non productif','level2'],detraining:['Désentraînement','level1'],overreaching:['Surcharge','level3'],strained:['Sous tension','level2'],paused:['En pause','cold'],no_status:['Pas encore de statut','none']};
  const HRV = {balanced:['Équilibré','calm'],unbalanced:['Déséquilibré','level2'],low:['Bas','level3'],poor:['Faible','level3']};
  const STRESS = {calm:['Calme','calm'],balanced:['Équilibré','calm'],stressful:['Stressant','level2'],very_stressful:['Très stressant','level3']};
  const SLEEPQ = {excellent:['Excellent','calm'],good:['Bon','calm'],fair:['Correct','level1'],poor:['Faible','level3']};
  const SPORT = [[/mountain|mtb|gravel|cycl|bik/, 'bike', 'Vélo'], [/strength|fitness_equipment/, 'dumbbell', 'Musculation'], [/hik/, 'hiking', 'Randonnée'], [/walk/, 'walk', 'Marche'], [/run/, 'run', 'Course'], [/ski|snowboard/, 'ski', 'Ski'], [/swim/, 'swim', 'Natation'], [/yoga|pilates|breath/, 'yoga', 'Yoga']];

  const LEVEL = {rest:'Priorité au repos aujourd’hui',light:'Reste sur une séance légère',moderate:'Une séance modérée convient bien',sustained:'Une séance soutenue est envisageable'};
  const WHY = {high_readiness:'bonne préparation',medium_readiness:'préparation moyenne',low_readiness:'préparation basse',high_battery:'bonnes réserves',medium_battery:'réserves moyennes',low_battery:'réserves basses',high_sleep:'bonne nuit',medium_sleep:'nuit moyenne',low_sleep:'mauvaise nuit',recovery_time:'récupération encore en cours',hard_session_24h:'séance intense il y a moins de 24 heures',hard_session_48h:'séance intense il y a moins de deux jours',short_sleep:'sommeil insuffisant',low_hrv:'VFC sous ta plage habituelle',overload:'charge d’entraînement élevée',empty_battery:'Body Battery presque vide',long_break:'reprise progressive après une longue pause'};
  const FOCUS = {aerobic_low_shortage:'Manque d’endurance douce',aerobic_high_shortage:'Manque d’intensité aérobie',anaerobic_shortage:'Manque d’anaérobie',aerobic_low_focus:'Axé endurance douce',aerobic_high_focus:'Axé intensité aérobie',anaerobic_focus:'Axé anaérobie',balanced:'Équilibré',above_targets:'Au-dessus des cibles',below_targets:'Sous les cibles'};
  const TINT = {walk:'calm','heart-outline':'heat','weather-night':'wind','head-heart-outline':'level2','chart-timeline-variant':'cold','scale-bathroom':'level1',dumbbell:'calm','text-box-outline':'wind','tune-variant':'level1'};
  const USUAL = {rhr:['Pouls au repos','bpm'],hrv:['VFC de la nuit','ms'],resp:['Respiration, hier','par min'],spo2:['Oxygène moyen, hier','%'],sleep:['Sommeil',''],stress:['Stress moyen, hier','']};
  const KIND = {morning:'Rapport du matin',activity:'Après la séance',weekly:'Bilan de la semaine',manual:'Rapport'};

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
  .m .v small{font-size:13px;font-weight:500;color:var(--fg2)}
  .m .v.txt{font-size:18px;line-height:1.5}
  .m .bar{height:5px;margin-top:4px}
  .tl{position:relative;margin-top:2px}
  .tl .curve{height:64px;width:100%;display:block;margin-bottom:4px;overflow:visible}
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
  .bars s{text-decoration:none;color:var(--fg2);text-align:center;align-self:end}.s{font-size:12px;color:var(--fg2)}.h .r.sy{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:500;color:var(--fg2);cursor:pointer;--mdc-icon-size:15px}.h .r.sy.late{color:var(--fg);font-weight:600;background:color-mix(in srgb,var(--level2) 55%,transparent);border-radius:999px;padding:4px 10px}.upd{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:13px;padding:10px 20px;background:color-mix(in srgb,var(--level1) 30%,transparent)}
  .leg{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--fg2)}.leg b{color:var(--fg);font-weight:700}
  .leg span.nb::before{display:none}.leg span::before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;background:var(--c);margin-right:7px}
  .row{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:12px;align-items:center;font-size:14px}
  .row ha-icon{--mdc-icon-size:21px;color:var(--fg2)}.row b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:650}
  .row .e{text-align:right;font-variant-numeric:tabular-nums}
  .rap{margin:0;font-size:15px;line-height:1.6;max-width:72ch;white-space:pre-line}
  svg.sp{width:100%;height:62px;display:block;overflow:visible}
  .body{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:24px;align-items:center}
  .body .g{grid-template-columns:repeat(2,minmax(0,1fr))}
  .empty{font-size:14px;line-height:1.55;color:var(--fg2)}
  [data-e]:focus-visible{outline:2px solid var(--primary-color,#03a9f4);outline-offset:3px;border-radius:6px}
  @container card (min-width:900px){.cols{columns:2;column-gap:0;column-rule:1px solid var(--line);border-top:1px solid var(--line)}.cols section{border-top:0}.rap{columns:auto;max-width:90ch}}
  @container card (min-width:1400px){.cols{columns:3}}
  @container(max-width:560px){section>.in{padding:16px}.us>div{grid-template-columns:minmax(0,164px) minmax(0,1fr) 88px;gap:8px}.hero{grid-template-columns:1fr;gap:18px}.hero>.ring{justify-self:center}.say{text-align:center}.rings,.tags{justify-content:center}.g{grid-template-columns:repeat(2,minmax(0,1fr))}.body{grid-template-columns:1fr;gap:16px}.phrase{font-size:19px}.wd{display:none!important}}`;

  class HygieCard extends HTMLElement {
    constructor() { super(); this.attachShadow({mode:'open'}); this._hist = {}; this._sig = '';
      const open = ev => { if (ev.target.closest?.('[data-reload]')) { if (ev.type === 'click') location.reload(); return; } if (ev.target.closest?.('[data-gen]')) { if (ev.type === 'click') this._generate(); return; } const el = ev.target.closest?.('[data-e]'); if (el?.dataset.e) this.dispatchEvent(new CustomEvent('hass-more-info', {bubbles:true, composed:true, detail:{entityId:el.dataset.e}})); };
      this.shadowRoot.addEventListener('pointermove', e => this._read(e));
      this.shadowRoot.addEventListener('pointerdown', e => this._read(e));
      this.shadowRoot.addEventListener('pointerout', e => { const c = e.target.closest?.('[data-line]')?.parentNode.querySelector('[data-cap]'); if (c?.dataset.html && e.pointerType === 'mouse') c.innerHTML = c.dataset.html; });
      this.shadowRoot.addEventListener('click', open);
      this.shadowRoot.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { if (e.target.closest?.('[data-e]')) e.preventDefault(); open(e); } }); }
    _read(ev) { const g = ev.target.closest?.('[data-line]'); if (!g) return; const cap = g.parentNode.querySelector('[data-cap]'); cap.dataset.html ??= cap.innerHTML; const b = g.getBoundingClientRect(), x = (ev.clientX - b.left) / b.width * 300; cap.innerHTML = `<b>${esc(JSON.parse(g.dataset.line).reduce((a, p) => Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a)[1])}</b>`; }
    static getStubConfig() { return {title:'Santé'}; }
    static getConfigForm() { return {schema:[{name:'title',selector:{text:{}}},{name:'sections',selector:{select:{multiple:true,options:SECTIONS.map(([value,label])=>({value,label}))}}},{name:'profile',selector:{entity:{integration:'hygie',domain:'sensor',device_class:'enum'}}},{name:'show_graphs',default:true,selector:{boolean:{}}},{name:'background_mode',selector:{select:{options:[{value:'glass',label:'Verre'},{value:'theme',label:'Fond du thème'}]}}}],
      computeLabel:s=>({title:'Titre',sections:'Sections affichées',profile:'Personne (capteur Forme du jour)',show_graphs:'Graphiques et frise',background_mode:'Fond'}[s.name]||s.name)}; }
    setConfig(c) { if (c.sections && !Array.isArray(c.sections)) throw new Error('« sections » doit être une liste'); this._c = {title:'Santé', background_mode:'glass', entities:{}, ...c}; this._sig = ''; this._map = null; if (this._hass) this.hass = this._hass; }
    getCardSize() { return 14; }
    getGridOptions() { return {columns:12, min_columns:6}; }
    set hass(h) {
      this._hass = h; if (!this._c) return;
      if (this._reg !== h.entities || !this._map) { this._reg = h.entities; this._discover(); }
      this._map = this._sources();
      const ids = [...new Set([...Object.values(this._map), ...Object.values(this._own)])];
      const sig = ids.map(i => h.states[i]?.last_updated).join('|');
      if (sig === this._sig && this._drawn) return;
      this._sig = sig; this._render(); this._loadHistory(); this._loadBattery();
    }
    _discover() {
      const c = this._c, list = Object.entries(this._hass.entities || {}).filter(([, e]) => e.platform === 'hygie');
      const form = c.profile || list.find(([, e]) => e.translation_key === 'form')?.[0];
      const dev = this._hass.entities?.[form]?.device_id;
      this._form = form; this._own = {};
      for (const [id, e] of list) if (e.device_id === dev) this._own[e.translation_key] = id;
    }
    _sources() { return {...(this._hass.states[this._form]?.attributes.sources || {}), ...this._c.entities}; }
    _s(k) { const id = this._map[k], s = id && this._hass.states[id]; return s && !['unknown','unavailable',''].includes(s.state) ? s : null; }
    _n(k) { const s = this._s(k); if (!s) return null; const v = parseFloat(s.state); return Number.isFinite(v) ? v : null; }
    _min(k) { const v = this._n(k); if (v == null) return null; const u = this._s(k).attributes.unit_of_measurement; return u === 'h' ? v * 60 : u === 's' ? v / 60 : v; }
    _pick(...ks) { return ks.find(k => this._n(k) != null) || ks[0]; }
    _a(k) { const id = this._map[k]; return id ? ` data-e="${esc(id)}" tabindex="0" role="button"` : ''; }
    _m(k, label, val, unit = '', sub = '', bar = null, txt = false) {
      return val == null || val === '–' ? '' : `<div class="m"${this._a(k)}><span class="t">${label}</span><span class="v${txt ? ' txt' : ''}">${val}${unit ? ` <small>${unit}</small>` : ''}</span>${sub ? `<span class="s">${sub}</span>` : ''}${bar ? `<span class="bar" style="--c:var(--${bar[1]})"><i style="width:${clamp(bar[0],0,100)}%"></i></span>` : ''}</div>`; }
    _sec(ic, title, body, right = '', topic = '') { const t = topic && this._insight(topic); return body.trim() ? `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--${TINT[ic] || 'wind'})">${icon(ic)}</span>${title}${right ? `<span class="r">${right}</span>` : ''}</div>${t ? `<p class="ins">${icon('creation')}<span>${esc(t)}</span></p>` : ''}${body}</div></section>` : ''; }
    _insight(k) { const s = this._hass.states[this._own.report]; return this._hass.states[this._own.ai]?.state === 'on' && Date.now() - new Date(s?.state) < 18 * 36e5 ? s.attributes.insights?.[k] || '' : ''; }
    _stack(parts) { const p = parts.filter(x => x[1] > 0), tot = p.reduce((a, x) => a + x[1], 0); return tot ? `<div class="bar">${p.map(x => `<i style="--c:${x[2]};width:${x[1] / tot * 100}%"></i>`).join('')}</div><div class="leg">${p.map(x => `<span style="--c:${x[2]}">${x[0]} <b>${hm(x[1])}</b></span>`).join('')}</div>` : ''; }
    _spark(k) { const d = this._hist[k]; if (!d || d.length < 2) return ''; const v = d.map(x => x.v), lo = Math.min(...v), hi = Math.max(...v), r = hi - lo || 1, t0 = d[0].t, dt = d.at(-1).t - t0 || 1;
      const p = d.map(x => `${((x.t - t0) / dt * 300).toFixed(1)},${(54 - (x.v - lo) / r * 46).toFixed(1)}`);
      return `<svg class="sp" viewBox="0 0 300 62" preserveAspectRatio="none" role="img" aria-label="Évolution sur 30 jours, de ${fmt(v[0],1)} à ${fmt(v.at(-1),1)}"><polyline points="${p.join(' ')}" fill="none" stroke="var(--wind)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>`; }

    get _days() { return this._c.show_graphs === false ? [] : this._hass.states[this._form]?.attributes.history || []; }
    _iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
    _bars(k, label, show, color, goal = null) {
      const by = Object.fromEntries(this._days.map(x => [x.d, x])), l = [];
      for (let i = 6; i >= 0; i--) { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - i); l.push({d, v: by[this._iso(d)]?.[k]}); }
      const v = l.map(x => x.v).filter(x => x != null); if (v.length < 2) return '';
      const max = Math.max(...v, (goal || 0) * 1.08) || 1, past = l.slice(0, k === 'sleep' ? 7 : 6).map(x => x.v).filter(x => x != null), avg = past.reduce((a, b) => a + b, 0) / (past.length || 1);
      return `<div class="gr" style="--c:var(--${color})"><div class="cap"><span>${label}, 7 derniers jours</span><span>moyenne <b>${show(avg)}</b></span></div><div class="bars" role="img" aria-label="${label} : ${l.map(x => `${x.d.toLocaleDateString('fr-FR', {weekday:'long'})} ${x.v == null ? 'pas de donnée' : show(x.v)}`).join(', ')}">${goal ? `<u style="--g:${goal / max}"></u>` : ''}${l.map((x, i) => `<div${i === 6 ? ' class="on"' : ''}><span>${x.v == null ? '' : show(x.v)}</span>${x.v == null ? '<s>–</s>' : `<i style="--h:${clamp(x.v / max * 100, 0, 100)}%"></i>`}<em>${x.d.toLocaleDateString('fr-FR', {weekday:'short'}).replace('.', '')}</em></div>`).join('')}</div></div>`;
    }
    _line(k, label, unit, color) {
      const d = this._days.filter(x => x[k] != null && !(k === 'stress' && x.d === this._iso(new Date()))); if (d.length < 4) return '';
      const v = d.map(x => x[k]), lo = Math.min(...v), hi = Math.max(...v), t = d.map(x => +new Date(x.d + 'T12:00')), x = i => (t[i] - t[0]) / (t.at(-1) - t[0]) * 300, y = z => 50 - (z - lo) / (hi - lo || 1) * 42;
      const parts = []; v.forEach((z, i) => { if (!i || t[i] - t[i - 1] > 2.5 * 864e5) parts.push([]); parts.at(-1).push([x(i).toFixed(1), y(z).toFixed(1)]); });
      const day = s => new Date(s + 'T12:00').toLocaleDateString('fr-FR', {day:'numeric', month:'short'});
      return `<div class="gr line" style="--c:var(--${color})"><div class="cap"><span>${label}, ${d.length > 21 ? '4 semaines' : `${d.length} jours`}</span><span data-cap="entre ${fmt(lo)} et ${fmt(hi)} ${unit}">entre <b>${fmt(lo)}</b> et <b>${fmt(hi)}</b> ${unit}</span></div><svg viewBox="0 0 300 58" preserveAspectRatio="none" role="img" aria-label="${label} : de ${fmt(v[0])} à ${fmt(v.at(-1))} ${unit}, entre ${fmt(lo)} et ${fmt(hi)}" data-line="${esc(JSON.stringify(d.map((z, i) => [Math.round(x(i)), `${day(z.d)} : ${fmt(z[k])} ${unit}`])))}">${parts.map(p => `<polygon points="${p[0][0]},58 ${p.join(' ')} ${p.at(-1)[0]},58" fill="var(--c)" opacity=".2"/><polyline points="${(p.length > 1 ? p : [p[0], p[0]]).join(' ')}" fill="none" stroke="var(--c)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>`).join('')}</svg><div class="cap"><span>${day(d[0].d)}</span><span>${day(d.at(-1).d)}</span></div></div>`;
    }
    _restless() {
      const q = SLEEPQ[String(this._s('sleep_score')?.attributes.restlessness_qualifier || '').toLowerCase()], n = this._n('sleep_restless_moments');
      return q ? this._m('sleep_restless_moments', 'Calme de la nuit', q[0], '', n != null ? `${fmt(n)} moment${n > 1 ? 's' : ''} agité${n > 1 ? 's' : ''}` : 'note de Garmin', null, true) : ''; }
    _peak() {
      const a = this._n('hrv_last_night_avg');
      return this._m('hrv_last_night_5min_high', 'Pic de VFC', fmt(this._n('hrv_last_night_5min_high')), 'ms', a != null ? `moyenne de la nuit ${fmt(a)} ms` : ''); }
    _nap(night) {
      const n = this._days.find(x => x.d === this._iso(new Date()))?.nap ?? this._min('nap_time');
      return n > 0 ? this._m('nap_time', 'Sieste', hm(n), '', night ? `${hm(night + n)} avec la nuit` : '') : ''; }
    _skin() {
      const v = this._n('skin_temp_change'); if (v == null) return ''; const z = Math.abs(v) < .05;
      return this._m('skin_temp_change', 'Peau, la nuit', `${z ? '' : v > 0 ? '+' : '−'}${fmt(Math.abs(v), 1)}`, this._s('skin_temp_change').attributes.unit_of_measurement || '°C', 'écart avec ton habitude'); }
    _naps() {
      const d = new Date(); d.setDate(d.getDate() - 6); const l = this._days.filter(x => x.nap > 0 && x.d >= this._iso(d));
      return l.length ? `<span class="s">Sieste ${l.length === 1 ? '1 jour' : `${l.length} jours`} sur 7, ${hm(l.reduce((n, x) => n + x.nap, 0))} au total.</span>` : ''; }
    _nightStress() {
      if (this._c.show_graphs === false) return '';
      const at = k => +new Date(this._s(k)?.state), bed = at('bedtime') || 0, wake = at('wake_time') || Infinity;
      const d = (this._s('avg_sleep_stress')?.attributes.sleep_stress || []).map(x => ({t:+new Date(x.time), v:Number(x.value)})).filter(x => x.t >= bed && x.t <= wake && x.v >= 0).sort((a, b) => a.t - b.t);
      if (d.length < 20) return '';
      const t0 = d[0].t, step = 18e4, span = d.at(-1).t + step - t0, x = t => (t - t0) / span * 300, w = step / span * 300, top = Math.max(60, ...d.map(z => z.v)), hh = t => new Date(t).toLocaleTimeString('fr-FR', {hour:'2-digit', minute:'2-digit'});
      const lv = v => v <= 25 ? ['cold', 'repos'] : v <= 50 ? ['level1', 'faible'] : v <= 75 ? ['level2', 'moyen'] : ['level3', 'élevé'], calm = `${fmt(d.filter(z => z.v <= 25).length / d.length * 100)} %`;
      return `<div class="gr line"><div class="cap"><span>Stress pendant la nuit</span><span data-cap="au repos ${calm} du temps">au repos <b>${calm}</b> du temps</span></div><svg viewBox="0 0 300 58" preserveAspectRatio="none" role="img" aria-label="Stress pendant la nuit, au repos ${calm} du temps" data-line="${esc(JSON.stringify(d.map(z => [Math.round(x(z.t) + w / 2), `${hh(z.t)} : ${fmt(z.v)}, ${lv(z.v)[1]}`])))}"><rect width="300" height="58" fill="transparent"/>${d.map(z => { const h = Math.max(3, z.v / top * 56); return `<rect x="${x(z.t).toFixed(2)}" y="${(58 - h).toFixed(1)}" width="${(w * .82).toFixed(2)}" height="${h.toFixed(1)}" fill="var(--${lv(z.v)[0]})"/>`; }).join('')}</svg><div class="cap"><span>${hh(bed || t0)}</span><span>${hh(wake < Infinity ? wake : t0 + span)}</span></div></div>`;
    }
    _awake() {
      const sit = this._min('sedentary_time'); if (sit == null) return '';
      const d = new Date(); d.setDate(d.getDate() - 7); const past = this._days.filter(x => x.sedentary_minutes > 0 && x.d >= this._iso(d) && x.d < this._iso(new Date())), avg = past.length >= 3 ? past.reduce((n, x) => n + x.sedentary_minutes, 0) / past.length : null;
      const bar = this._stack([['Sédentaire', sit, 'var(--level1)'], ['Actif', this._min('active_time'), 'var(--cold)'], ['Très actif', this._min('highly_active_time'), 'var(--calm)']]);
      return bar ? `<div class="gr"><div class="cap"><span>Éveillé aujourd’hui</span>${avg ? `<span>sédentaire, moyenne <b>${hm(avg)}</b></span>` : ''}</div>${bar}</div>` : ''; }
    _weeks(goal) {
      const w = {}; for (const x of this._days) if (x.intensity != null) { const d = new Date(x.d + 'T12:00'); d.setDate(d.getDate() - (d.getDay() + 6) % 7); const k = this._iso(d), e = w[k] ??= {v:0, vig:0}; e.v += x.intensity; e.vig += x.vigorous || 0; }
      return Object.entries(w).sort().slice(-4).map(([d, e]) => ({d, ...e}));
    }
    _weekBars(goal) {
      const w = this._weeks(), t = w.at(-1), split = w.some(x => x.vig > 0), part = x => split && x.v ? `;background:linear-gradient(var(--level2) ${2 * x.vig / x.v * 100}%,var(--calm) 0)${x === t ? '' : ';opacity:.62'}` : ''; if (w.length < 2) return ''; const max = Math.max(...w.map(x => x.v), goal || 0) || 1;
      return `<div class="gr" style="--c:var(--calm)"><div class="cap"><span>Minutes intensives par semaine</span>${goal ? `<span>objectif <b>${fmt(goal)}</b></span>` : ''}</div><div class="bars">${goal ? `<u style="--g:${goal / max}"></u>` : ''}${w.map((x, i) => `<div${i === w.length - 1 ? ' class="on"' : ''}><span>${fmt(x.v)}</span><i style="--h:${x.v / max * 100}%${part(x)}"></i><em>${i === w.length - 1 ? 'cette sem.' : new Date(x.d + 'T12:00').toLocaleDateString('fr-FR', {day:'numeric', month:'short'})}</em></div>`).join('')}</div>${split ? `<div class="leg"><span style="--c:var(--calm)">Modérées <b>${fmt(t.v - 2 * t.vig)} min</b></span><span style="--c:var(--level2)">Intenses <b>${fmt(t.vig)} min</b></span><span class="nb">cette semaine, une minute intense compte double</span></div>` : ''}</div>`;
    }
    _attr(k) { return this._hass.states[this._form]?.attributes[k]; }
    _normale() {
      const u = this._attr('usual') || {}, show = (k, v) => k === 'sleep' ? hm(v) : `${fmt(v)}${USUAL[k][1] ? ` ${USUAL[k][1]}` : ''}`;
      const rows = Object.keys(USUAL).filter(k => u[k]).map(k => { const x = u[k], w = (x.high - x.low) || 1, a = x.low - w * .7, z = x.high + w * .7, pc = v => clamp((v - a) / (z - a) * 100, 2, 98), off = x.status !== 'usual';
        return `<div${off ? ' class="off"' : ''}><span>${USUAL[k][0]} <b>${show(k, x.value)}</b></span><span class="rg" title="Plage habituelle : ${show(k, x.low)} à ${show(k, x.high)}"><i style="left:${pc(x.low)}%;right:${100 - pc(x.high)}%"></i><em style="left:${pc(x.value)}%"></em></span><span class="st">${icon(x.status === 'high' ? 'arrow-up' : x.status === 'low' ? 'arrow-down' : 'check')}${x.status === 'high' ? 'au-dessus' : x.status === 'low' ? 'en dessous' : 'habituel'}</span></div>`; });
      const n = Object.values(u).filter(x => x.status !== 'usual').length;
      return this._sec('tune-variant', 'Ma normale', rows.length ? `<div class="us">${rows.join('')}</div><span class="s">Comparé à tes 4 dernières semaines. Un écart isolé est courant. Ce n’est pas un diagnostic.</span>` : '', n ? `${n} écart${n > 1 ? 's' : ''}` : 'tout est habituel');
    }
    _nights() {
      const by = Object.fromEntries(this._days.map(x => [x.d, x])), rg = this._attr('regularity') || {}, txt = t => new Date(t).toLocaleTimeString('fr-FR', {hour:'2-digit', minute:'2-digit'}).replace(':', 'h');
      const l = [...Array(7)].map((_, i) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - 6 + i); const x = by[this._iso(d)] || {}; return {d, sleep:x.sleep, bed:x.bed, wake:x.wake, a:null, z:null}; });
      // Nights are placed around their own average hour, not from a fixed one: some people sleep across noon.
      const seen = l.filter(x => x.bed && new Date(x.wake) > new Date(x.bed)), mid = x => { const d = new Date((+new Date(x.bed) + +new Date(x.wake)) / 2); return d.getHours() * 60 + d.getMinutes(); }, rad = Math.PI / 720;
      const m0 = Math.atan2(seen.reduce((n, x) => n + Math.sin(mid(x) * rad), 0), seen.reduce((n, x) => n + Math.cos(mid(x) * rad), 0)) / rad;
      for (const x of seen) { const o = ((mid(x) - m0 + 720) % 1440 + 1440) % 1440 - 720, half = (new Date(x.wake) - new Date(x.bed)) / 12e4; x.a = o - half; x.z = o + half; }
      const ok = seen;
      if (ok.length < 4) return ''; const lo = Math.min(...ok.map(x => x.a)), hi = Math.max(...ok.map(x => x.z)), pc = v => (v - lo) / (hi - lo) * 100, short = v => `${Math.floor(Math.round(v) / 60)}h${String(Math.round(v) % 60).padStart(2, '0')}`, sl = l.map(x => x.sleep).filter(x => x != null);
      return `<div class="gr"><div class="cap"><span>7 dernières nuits${sl.length ? `, moyenne <b>${short(sl.reduce((a, b) => a + b, 0) / sl.length)}</b>` : ''}</span>${rg.bed ? `<span>coucher <b>${rg.bed.replace(':', 'h')}</b> ± ${hm(rg.bed_varies_by)}, lever <b>${rg.wake.replace(':', 'h')}</b> ± ${hm(rg.wake_varies_by)}</span>` : ''}</div><div class="nights">${l.map((x, i) => { const has = x.a != null && x.z > x.a; return `<div${i === 6 ? ' class="on"' : ''}><span>${has ? txt(x.bed) : ''}</span><span class="z">${has ? `<i style="top:${pc(x.a)}%;bottom:${100 - pc(x.z)}%">${x.sleep != null ? short(x.sleep) : ''}</i>` : ''}</span><span>${has ? txt(x.wake) : ''}</span><em>${x.d.toLocaleDateString('fr-FR', {weekday:'short'}).replace('.', '')}</em></div>`; }).join('')}</div></div>`;
    }
    _room() {
      const all = this._attr('bedroom'); if (!all || this._c.show_graphs === false) return '';
      const K = {temperature:['room', 1, '°C', 'Nuits fraîches', 'Nuits chaudes', 'fraîches', 'chaudes', 'cold', 'heat', 'La température'], humidity:['humid', 0, '%', 'Nuits sèches', 'Nuits humides', 'sèches', 'humides', 'level1', 'wind', 'L’humidité']};
      const last = f => [...this._days].reverse().find(x => x[f] != null)?.[f], now = Object.keys(K).filter(n => all[n] && last(K[n][0]) != null).map(n => `<b>${fmt(last(K[n][0]), K[n][1])} ${K[n][2]}</b>`).join(', ');
      const names = Object.keys(K).filter(n => all[n]), skin = names.some(n => all[n].low?.skin != null), sn = this._days.filter(x => x.skin != null && (x.room ?? x.humid) != null).length;
      const row = (x, t, c, [, dec, unit]) => `<tr style="--c:var(--${c})"><td>${t}</td><td>${fmt(x.average, dec)} ${unit}</td><td>${x.sleep != null ? `<b>${hm(x.sleep)}</b>` : ''}</td><td>${x.gain != null ? `<b>${x.gain > 0 ? '+' : ''}${fmt(x.gain)}</b>` : ''}</td>${skin ? `<td>${x.skin != null ? `<b>${x.skin > 0 ? '+' : x.skin < 0 ? '−' : ''}${fmt(Math.abs(x.skin), 1)} °C</b>` : ''}</td>` : ''}</tr>`;
      const rows = names.filter(n => all[n].low).map(n => row(all[n].low, K[n][3], K[n][7], K[n]) + row(all[n].high, K[n][4], K[n][8], K[n])).join('');
      const clear = names.flatMap(n => (all[n].clear || []).map(q => `${({sleep:'Tu dors plus longtemps', gain:'Tu récupères mieux', skin:'Ta peau est plus chaude'})[q]} les nuits ${all[n].low[q] > all[n].high[q] ? K[n][5] : K[n][6]}.`));
      const wait = names.filter(n => !all[n].low).map(n => { const b = all[n]; return b.nights >= 14 ? `${K[n][9]} de la chambre varie trop peu pour comparer les nuits.` : `${K[n][9]} : ${fmt(b.nights)} nuit${b.nights > 1 ? 's' : ''} sur 14 pour commencer à comparer.`; });
      const say = [...(rows ? clear.length ? [...clear, 'D’autres causes sont possibles.'] : [names.filter(n => all[n].low).every(n => all[n].alike) ? 'Tes nuits se ressemblent trop pour comparer.' : 'Pas de différence nette pour le moment.'] : []), ...wait, ...(rows && sn && !skin ? [`Température de la peau : ${fmt(sn)} nuit${sn > 1 ? 's' : ''} mesurée${sn > 1 ? 's' : ''}, comparaison à partir d’environ 14.`] : [])].join(' ');
      return `<div class="gr"><div class="cap"><span>Chambre et sommeil</span>${now ? `<span>dernière nuit mesurée ${now}</span>` : ''}</div>${rows ? `<table class="room"><thead><tr><th></th><th>Moyenne</th><th>Sommeil</th><th>Body Battery</th>${skin ? '<th>Peau</th>' : ''}</tr></thead><tbody>${rows}</tbody></table>` : ''}<span class="s">${say}</span></div>`;
    }
    _journee() {
      if (this._c.show_graphs === false) return '';
      const end = Date.now(), t0 = end - 864e5, pc = t => clamp((t - t0) / 864e5 * 100, 0, 100), hhmm = t => new Date(t).toLocaleTimeString('fr-FR', {hour:'2-digit', minute:'2-digit'});
      const K = {sleep:['wind','weather-night','Sommeil'], nap:['wind','weather-night','Sieste'], activity:['calm','run','Séance'], recovery:['cold','leaf','Récupération'], stress:['level2','flash','Stress']};
      const ev = (this._hass.states[this._form]?.attributes.events || []).map(e => ({...e, s:+new Date(e.start), k:K[e.type]})).map(e => ({...e, f:e.s + e.minutes * 6e4})).filter(e => e.k && e.f > t0 && e.s < end).sort((a, b) => a.s - b.s).reduce((l, e) => {
        // Sessions of the same sport less than 15 minutes apart are one workout to the reader.
        const p = e.type === 'activity' && l.findLast(x => x.type === 'activity');
        if (p && p.sport === e.sport && e.s - p.f <= 9e5) { p.f = Math.max(p.f, e.f); p.minutes += e.minutes; p.n = (p.n || 1) + 1; if (e.impact) p.impact = (p.impact || 0) + e.impact; } else l.push(e);
        return l; }, []);
      const bb = (this._bb || []).filter(x => x.t >= t0); if (!ev.length && bb.length < 3) return '';
      const ic = e => e.type === 'activity' ? (SPORT.find(x => x[0].test(String(e.sport || '').toLowerCase())) || [0, 'run'])[1] : e.k[1];
      let last = -99; const chips = [...ev].filter(e => e.impact || e.type === 'activity').sort((a, b) => a.s - b.s).filter(e => { const x = pc((Math.max(e.s, t0) + Math.min(e.f, end)) / 2); if (e.type !== 'activity' && (x < 6 || x > 94) || x - last < 9) return false; last = e.x = x; return true; });
      let ln = -99; for (const e of chips) { e.wide = e.x - ln < 21; if (!e.wide) ln = e.x; };
      const hours = []; const h = new Date(t0); h.setMinutes(0, 0, 0); for (let i = 1; i <= 24; i++) { const t = +h + i * 36e5, hr = new Date(t).getHours(); if (hr % 6 === 0 && pc(t) > 3 && pc(t) < 90) hours.push(`<span${pc(t) > 74 ? ' class="wd"' : ''} style="left:${pc(t)}%">${hr === 0 ? 'minuit' : hr === 12 ? 'midi' : `${hr} h`}</span>`); }
      const y = v => 60 - v / 100 * 54, p = bb.map(x => `${(pc(x.t) * 3).toFixed(1)},${y(x.v).toFixed(1)}`), used = [...new Set(ev.map(e => e.type))];
      return `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--cold)">${icon('timeline-clock-outline')}</span>Ma journée<span class="r">dernières 24 heures</span></div><div class="tl">${bb.length > 2 ? `<div class="gr"><div class="cap"><span>Body Battery</span><span>entre <b>${fmt(Math.min(...bb.map(x => x.v)))}</b> et <b>${fmt(Math.max(...bb.map(x => x.v)))}</b></span></div></div><svg class="curve" viewBox="0 0 300 64" preserveAspectRatio="none" role="img" aria-label="Body Battery, de ${fmt(bb[0].v)} à ${fmt(bb.at(-1).v)}"><polygon points="${p[0].split(',')[0]},64 ${p.join(' ')} 300,64" fill="var(--fg2)" opacity=".16"/><polyline points="${p.join(' ')}" fill="none" stroke="var(--fg2)" stroke-width="2.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>` : ''}${chips.length ? `<div class="chips">${chips.map(e => `<span class="chip${e.wide ? ' wd' : ''}" style="left:${e.type === 'activity' ? `clamp(20px,${e.x}%,calc(100% - 21px))` : `${e.x}%`};--c:var(--${e.k[0]})">${icon(ic(e))}${e.n ? `×${e.n} ` : ''}${e.impact ? `${e.impact > 0 ? '+' : '−'}${Math.abs(e.impact)}` : ''}</span>`).join('')}</div>` : ''}<div class="track">${ev.map(e => { const a = pc(e.s), w = Math.max(pc(e.f) - pc(e.s), 0); return `<i${e.type === 'activity' ? ' class="act1"' : ''} style="left:${e.type === 'activity' ? `min(${a}%,calc(100% - 24px))` : `${a}%`};width:${w}%;--c:var(--${e.k[0]})" title="${e.n ? `${e.n} séances, ${hm(e.minutes)}` : e.k[2]}, ${hhmm(e.s)} à ${hhmm(e.f)}">${w > 5 ? icon(ic(e)) : ''}</i>`; }).join('')}<span class="now"></span></div><div class="hours">${hours.join('')}<span class="end">maintenant</span></div></div><div class="leg">${used.map(k => `<span style="--c:var(--${K[k][0]})">${K[k][2]} <b>${hm(k === 'sleep' ? ev.filter(e => e.type === k).sort((a, b) => a.s - b.s).at(-1).minutes : ev.filter(e => e.type === k).reduce((n, e) => n + (e.n ? e.minutes : (Math.min(e.f, end) - Math.max(e.s, t0)) / 6e4), 0))}</b></span>`).join('')}${chips.some(e => e.impact) ? '<span class="nb">+ / − : effet sur la Body Battery</span>' : ''}</div></div></section>`;
    }
    _update() {
      const v = this._attr('version'); if (!v || v === VERSION) return '';
      const n = x => x.split('.').reduce((a, b) => a * 1000 + (parseInt(b) || 0), 0);
      return n(v) > n(VERSION) ? '<div class="upd"><span>Hygie a été mis à jour. Recharge la page pour voir la nouvelle carte.</span><button class="act" data-reload>Recharger</button></div>' : '<div class="upd"><span>Redémarre Home Assistant pour terminer la mise à jour de Hygie.</span></div>'; }
    connectedCallback() { clearInterval(this._tick); this._tick = setInterval(() => { if (this._hass && this._c) this._render(); }, 3e5); }
    disconnectedCallback() { clearInterval(this._tick); }
    _synced() {
      const s = this._hass.states[this._map.last_synced]; if (!s || s.state === 'unavailable') return '';
      const t = new Date(s.state), hh = t.toLocaleTimeString('fr-FR', {hour:'2-digit', minute:'2-digit'}), ago = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(t).setHours(0, 0, 0, 0)) / 864e5);
      const say = isNaN(t) ? 'rien reçu aujourd’hui' : ago <= 0 ? `synchronisée à ${hh}` : ago === 1 ? `synchronisée hier à ${hh}` : `synchronisée le ${t.toLocaleDateString('fr-FR', {day:'numeric', month:'long'})}`;
      const late = isNaN(t) ? new Date().getHours() >= 3 : Date.now() - t > 3 * 36e5;
      return `<span class="r sy${late ? ' late' : ''}"${this._a('last_synced')}>${icon('watch')}${say}</span>`; }
    _forme() {
      const bb = this._n('body_battery_most_recent'), rk = this._pick('training_readiness','morning_training_readiness'), rd = this._n(rk), sl = this._n('sleep_score'), hrv = HRV[this._s('hrv_status')?.state], rec = this._min('recovery_time');
      if ([bb, rd, sl].every(x => x == null)) return '';
      const col = v => v >= 60 ? 'calm' : v >= 30 ? 'level1' : 'level3';
      const lv = LEVEL[this._hass.states[this._form]?.state], why = (this._hass.states[this._form]?.attributes.reasons || []).map(r => WHY[r]).filter(Boolean);
      const phrase = lv ? `${lv}.` : '';
      const tag = (k, l, v, c) => `<span class="tag" style="--c:var(--${c})"${this._a(k)}>${l} <b>${v}</b></span>`;
      const st = this._n('total_steps'), go = this._n('daily_step_goal'), lim = v => v >= 80 ? 'calm' : v >= 60 ? 'level1' : 'level3';
      const ring = (k, l, v, max, c, w, sub = '') => v == null ? '' : `<div class="ring" style="--w:${w}px;--c:var(--${c})"${this._a(k)}><svg viewBox="0 0 100 100" aria-hidden="true"><circle class="bg" cx="50" cy="50" r="45"/><circle class="fg" cx="50" cy="50" r="45" pathLength="100" stroke-dasharray="${clamp(v / max * 100, 0.1, 100).toFixed(1)} 200"/></svg><span class="c">${v >= 1000 ? `${fmt(v / 1000, 1)} k` : fmt(v)}${sub ? `<small>${sub}</small>` : ''}</span><span>${l}</span></div>`;
      const small = [bb != null && ring(rk, 'Préparation', rd, 100, col(rd), 78), ring('sleep_score', 'Sommeil', sl, 100, lim(sl), 78), go ? ring('total_steps', 'Pas', st, go, st >= go ? 'calm' : 'cold', 78) : ''].filter(Boolean).join('');
      const big = bb != null ? ring('body_battery_most_recent', 'Body Battery', bb, 100, col(bb), 156, this._n('body_battery_charged') != null ? `+${fmt(this._n('body_battery_charged'))} / −${fmt(this._n('body_battery_drained'))}` : 'sur 100') : ring(rk, 'Préparation', rd, 100, col(rd ?? 0), 156, 'sur 100');
      return `<section><div class="in"><div class="h"><span class="ic" style="--c:var(--calm)">${icon('heart-pulse')}</span>${esc(this._c.title)}${this._synced()}</div><div class="hero">${big}<div class="say"><div><p class="phrase">${phrase}</p>${why.length ? `<p class="why">${why.join(', ').replace(/^./, x => x.toUpperCase())}.</p>` : ''}</div><div class="rings">${small}<div class="tags">${hrv ? tag('hrv_status','VFC',hrv[0],hrv[1]) : ''}${rec != null ? tag('recovery_time','Récupération',rec < 60 ? 'terminée' : hm(rec),rec > 2160 ? 'level2' : 'cold') : ''}</div></div></div></div></div></section>`; }
    _rapport() {
      if (this._hass.states[this._own.ai]?.state !== 'on') return '';
      const s = this._hass.states[this._own.report], t = s?.attributes.text, at = t && new Date(s.state);
      if (this._err && s?.state !== this._errAt) this._err = '';
      const busy = this._busy || s?.attributes.writing, btn = this._own.generate_report ? `<button class="act" data-gen${busy ? ' disabled' : ''}>${busy ? 'Rédaction…' : 'Actualiser'}</button>` : '';
      return this._sec('text-box-outline', KIND[s?.attributes.kind] || 'Rapport IA', `<p class="rap">${this._err ? esc(this._err.replace('Validation error: ', '')) : t ? esc(t) : 'Aucun rapport pour le moment.'}</p>${at && !isNaN(at) ? `<span class="s">Rédigé par IA ${at.toLocaleString('fr-FR',{weekday:'long',hour:'2-digit',minute:'2-digit'})}. Ce n’est pas un avis médical.</span>` : ''}`, btn);
    }
    async _generate() {
      if (this._busy) return; this._busy = true; this._err = ''; this._render();
      try { await this._hass.callService('button', 'press', {entity_id:this._own.generate_report}, undefined, false); }
      catch (e) { this._err = ({already_running:'Un rapport est déjà en cours de rédaction. Il s’affichera ici.', ai_timeout:'L’IA n’a pas répondu à temps. Réessaie dans quelques minutes.', no_model:'Choisis d’abord un modèle d’IA dans les réglages de Hygie.'})[e.translation_key] || `Le rapport n’a pas pu être rédigé : ${e.message || 'erreur inconnue'}`; }
      this._errAt = this._hass.states[this._own.report]?.state; this._busy = false; this._render();
    }
    _activite() { const st = this._n('total_steps'), go = this._n('daily_step_goal'), d = this._n('total_distance'), du = this._s('total_distance')?.attributes.unit_of_measurement, im = this._min('total_intensity_minutes'), ig = this._min('intensity_goal');
      return this._sec('walk','Activité',`<div class="g">${this._m('total_steps','Pas',fmt(st),'',go ? `objectif ${fmt(go)}` : '',go && st != null ? [st/go*100,'calm'] : null)}${this._m('total_distance','Distance',fmt(d == null ? null : du === 'm' ? d/1000 : d,1),'km')}${this._m('floors_ascended','Étages montés',fmt(this._n('floors_ascended')))}${this._m('active_calories','Calories actives',fmt(this._n('active_calories')),'kcal')}${this._m('total_intensity_minutes','Minutes intensives',fmt(im),'min',ig ? `aujourd’hui, ${fmt(this._weeks().at(-1)?.v ?? im)} sur ${fmt(ig)} cette semaine` : '')}</div>`.replace('<div class="g"></div>','')+this._awake()+this._bars('steps','Pas',v => v >= 1000 ? `${fmt(v/1000,1)} k` : fmt(v),'calm',go)+this._weekBars(ig),'','activity'); }
    _coeur() { const a7 = this._n('last_7_days_avg_resting_heart_rate'), lo = this._n('min_heart_rate'), hi = this._n('max_heart_rate'), ls = this._n('lowest_spo2'), sk = this._pick('latest_spo2','avg_spo2');
      return this._sec('heart-outline','Cœur et oxygène',`<div class="g">${this._m('resting_heart_rate','Au repos',fmt(this._n('resting_heart_rate')),'bpm',a7 != null ? `moyenne 7 jours : ${fmt(a7)}` : '')}${this._m('latest_heart_rate','Dernière mesure',fmt(this._n('latest_heart_rate')),'bpm',lo != null && hi != null ? `de ${fmt(lo)} à ${fmt(hi)} aujourd’hui` : '')}${this._m(sk,'Oxymètre (SpO₂)',fmt(this._n(sk)),'%',ls != null ? `minimum ${fmt(ls)} %` : '')}${this._m('latest_respiration','Respiration',fmt(this._n('latest_respiration')),'par min')}${this._n('diastolic_blood_pressure') != null ? this._m('systolic_blood_pressure','Tension',this._n('systolic_blood_pressure') == null ? null : `${fmt(this._n('systolic_blood_pressure'))}/${fmt(this._n('diastolic_blood_pressure'))}`,'mmHg') : ''}${this._m('vascular_age','Âge vasculaire',fmt(this._n('vascular_age')),'ans')}${this._m('pulse_wave_velocity','Vitesse d’onde de pouls',fmt(this._n('pulse_wave_velocity'),1),'m/s')}</div>`.replace('<div class="g"></div>','')+this._line('rhr','Pouls au repos','bpm','heat'),'','heart'); }
    _sommeil() { const clock = k => { const d = new Date(this._s(k)?.state); return isNaN(d) ? '' : d.toLocaleTimeString('fr-FR',{hour:'2-digit',minute:'2-digit'}); }, sc = this._n('sleep_score'), q = SLEEPQ[String(this._s('sleep_score')?.attributes.qualifier || '').toLowerCase()], du = this._min(this._pick('sleep_duration','sleeping_time')), ne = this._min('sleep_need');
      const w = this._stack([['Profond',this._min('deep_sleep'),'var(--wind)'],['Léger',this._min('light_sleep'),'var(--cold)'],['Paradoxal',this._min('rem_sleep'),'var(--calm)'],['Éveillé',this._min('awake_sleep'),'var(--level2)']]);
      const g = this._m('sleep_score','Score',fmt(sc),'/ 100',q ? q[0] : '') + this._m(this._pick('sleep_duration','sleeping_time'),'Durée',hm(du),'',[clock('bedtime') && clock('wake_time') && `${clock('bedtime')} à ${clock('wake_time')}`, ne && `besoin ${hm(ne)}`].filter(Boolean).join(', ')) + this._m('avg_sleep_heart_rate','Pouls moyen',fmt(this._n('avg_sleep_heart_rate')),'bpm') + this._m('sleep_body_battery_change','Body Battery',this._n('sleep_body_battery_change') == null ? null : (this._n('sleep_body_battery_change') > 0 ? '+' : '') + fmt(this._n('sleep_body_battery_change')),'','gagné cette nuit') + this._restless() + this._peak() + this._nap(du) + this._skin();
      return this._sec('weather-night','Sommeil',(g ? `<div class="g">${g}</div>` : '') + w+this._nightStress()+(this._nights()||this._bars('sleep','Sommeil',v => `${Math.floor(Math.round(v)/60)}h${String(Math.round(v)%60).padStart(2,'0')}`,'wind',ne))+this._naps()+this._line('sleep_score','Score de sommeil','sur 100','wind')+this._room(),'','sleep'); }
    _stress() { const q = STRESS[this._s('stress_qualifier')?.state], a = this._n('avg_stress_level');
      return this._sec('head-heart-outline','Stress',this._stack([['Repos',this._min('rest_stress_duration'),'var(--cold)'],['Faible',this._min('low_stress_duration'),'var(--level1)'],['Moyen',this._min('medium_stress_duration'),'var(--level2)'],['Élevé',this._min('high_stress_duration'),'var(--level3)']])+this._line('stress','Stress moyen','sur 100','level2'),[a != null && `moyenne ${fmt(a)}`,q?.[0]].filter(Boolean).join(', '),'stress'); }
    _entrainement() { const ld = this._hass.states[this._form]?.attributes.training_load || {}, t = TRAIN[this._s('training_status')?.state], h = HRV[this._s('hrv_status')?.state], n = this._n('hrv_last_night_avg'), w = this._n('hrv_weekly_avg'), b = this._s('hrv_baseline')?.attributes || {}, vk = this._pick('vo2_max','vo2_max_cycling'), fa = this._n('fitness_age'), ca = this._n('chronological_age'), ga = this._n('achievable_fitness_age'), heat = this._n('heat_acclimation'), alt = this._n('altitude_acclimation');
      const base = b.balancedLow && b.balancedUpper ? `, plage ${b.balancedLow}–${b.balancedUpper}` : '';
      return this._sec('chart-timeline-variant','Entraînement',`<div class="g">${t && this._s('training_status').state !== 'no_status' ? this._m('training_status','Statut',t[0],'','',null,true) : ''}${h ? this._m('hrv_status','Statut VFC',h[0],'',[n != null && `nuit ${fmt(n)} ms`,w != null && `7 jours ${fmt(w)} ms`].filter(Boolean).join(', ') + base,null,true) : n != null ? this._m('hrv_last_night_avg','VFC de la nuit',fmt(n),'ms','statut Garmin pas encore disponible') : ''}${this._m(vk,'VO₂ max',fmt(this._n(vk)))}${this._m('fitness_age','Âge physique',fmt(fa,1),'ans',[ca != null && `âge réel ${fmt(ca)}`, fa != null && ga != null && fa - ga >= .1 && `atteignable ${fmt(ga,1)}`].filter(Boolean).join(', '))}${this._m('endurance_score','Score d’endurance',fmt(this._n('endurance_score')))}${this._m('hill_score','Score en côte',fmt(this._n('hill_score')))}${ld.acute != null ? this._m('training_status','Charge aiguë',fmt(ld.acute),'',ld.range_high ? `plage conseillée ${fmt(ld.range_low)} à ${fmt(ld.range_high)}` : '') : ''}${FOCUS[ld.focus] ? this._m('training_status','Équilibre de charge',FOCUS[ld.focus],'','',null,true) : ''}${this._m('lactate_threshold_hr','Seuil lactique',fmt(this._n('lactate_threshold_hr')),'bpm')}${this._m('ftp_cycling','FTP vélo',fmt(this._n('ftp_cycling')),'W')}${heat > 0 ? this._m('heat_acclimation','Habitué à la chaleur',fmt(heat),'%') : ''}${alt > 0 ? this._m('altitude_acclimation','Habitué à l’altitude',fmt(alt),this._s('altitude_acclimation').attributes.unit_of_measurement || 'm') : ''}</div>`.replace('<div class="g"></div>','')+this._line('hrv','VFC nocturne','ms','calm'),'','training'); }
    _corps() { const wk = 'weight', w = this._n(wk), d = this._hist[wk]; if (w == null) return ''; const at = this._s(wk).attributes.measurement_time, stale = at && Date.now() - new Date(at) > 14*864e5, long = d?.length > 1 && d.at(-1).t - d[0].t >= 7*864e5, df = !stale && long ? d.at(-1).v - d[0].v : null, fk = 'fat_ratio', mk = 'muscle_mass';
      const g = this._m(fk,'Masse grasse',fmt(this._n(fk),1),'%') + this._m(mk,'Masse musculaire',fmt(this._n(mk),1),'kg') + this._m('bmi','IMC',fmt(this._n('bmi'),1)) + this._m('fat_free_mass','Masse maigre',fmt(this._n('fat_free_mass'),1),'kg');
      return this._sec('scale-bathroom','Corps',`<div class="body"><div class="g">${this._m(wk,'Poids',fmt(w,1),'kg',df != null ? `${df > 0 ? '+' : df < 0 ? '−' : ''}${fmt(Math.abs(df),1)} kg sur la période` : '')}${g}</div>${!stale && long ? `<div>${this._spark(wk)}<span class="s">${Math.round((d.at(-1).t - d[0].t) / 864e5)} derniers jours</span></div>` : ''}</div>`,stale ? `pesée du ${new Date(at).toLocaleDateString('fr-FR',{day:'numeric',month:'long',year:'numeric'})}` : '','body'); }
    _seances() { const o = k => { const s = this._hass.states[this._own[k]]; const v = s && parseFloat(s.state); return Number.isFinite(v) ? v : null; }, n7 = o('sessions_7d'), ds = o('days_since_session'), wk = n7 ? `${fmt(n7)} en 7 jours, ${hm(o('minutes_7d'))}` : ds != null ? `dernière il y a ${fmt(ds)} jour${ds > 1 ? 's' : ''}` : ''; const l = [...(this._s('last_activities')?.attributes.last_activities || [])].sort((a, b) => String(b.startTime).localeCompare(String(a.startTime))).slice(0, 4);
      return this._sec('dumbbell','Dernières séances',l.map(a => { const ty = String(a.activityType?.typeKey || a.activityType || ''), sp = SPORT.find(x => x[0].test(ty)) || [0,'heart-pulse','Séance'], dt = new Date(String(a.startTime).replace(' ', 'T'));
        return `<div class="row">${icon(sp[1])}<div><b>${esc(a.activityName || sp[2])}</b><span class="s">${isNaN(dt) ? '' : dt.toLocaleDateString('fr-FR',{weekday:'long',day:'numeric',month:'long'})}</span></div><div class="e"><b>${hm(((a.distance > 100 ? a.movingDuration || a.duration : a.duration || a.movingDuration) || 0)/60)}</b><span class="s">${[a.distance > 100 && `${fmt(a.distance/1000,1)} km`,a.averageHR && `${fmt(a.averageHR)} bpm`].filter(Boolean).join(', ')}</span></div></div>`; }).join(''), wk); }

    async _loadBattery() {
      const id = this._map.body_battery_most_recent, now = Date.now();
      if (!id || !this._hass.callWS || (this._bAt && now - this._bAt < 3e5 && this._bId === id)) return; this._bAt = now; this._bId = id;
      try { const r = await this._hass.callWS({type:'history/history_during_period', start_time:new Date(now - 864e5).toISOString(), entity_ids:[id], minimal_response:true, no_attributes:true, significant_changes_only:false});
        this._bb = (r[id] || []).map(x => ({t:(x.lc ?? x.lu) * 1000, v:parseFloat(x.s)})).filter(x => Number.isFinite(x.v));
        if (this._bb.length) this._bb.push({t:now, v:this._bb.at(-1).v}); this._render(); } catch (e) { console.warn('hygie-card : courbe indisponible', e); }
    }
    async _loadHistory() {
      const k = 'weight', id = this._map[k], now = Date.now();
      if (!id || !this._hass.callWS || (this._hAt && now - this._hAt < 3600e3 && this._hId === id)) return; this._hAt = now; this._hId = id;
      try { const r = await this._hass.callWS({type:'recorder/statistics_during_period', start_time:new Date(now - 30*864e5).toISOString(), statistic_ids:[id], period:'day', types:['mean']});
        this._hist[k] = (r[id] || []).filter(x => x.mean != null).map(x => ({t:+new Date(x.start), v:x.mean})); this._render(); } catch (e) { console.warn('hygie-card : historique indisponible', e); }
    }
    _render() {
      this._drawn = true; const order = this._c.sections?.length ? this._c.sections : SECTIONS.map(x => x[0]);
      const known = order.filter(s => SECTIONS.some(x => x[0] === s)), wide = s => ['forme','journee','rapport'].includes(s), draw = l => l.map(s => this['_' + s]()).join('');
      const rest = draw(known.filter(s => !wide(s))), body = draw(known.filter(wide)) + (rest && `<div class="cols">${rest}</div>`);
      const html = `<style>${CSS}</style><ha-card class="${this._c.background_mode === 'theme' ? 'theme' : ''}">${this._update()}${body || `<section><div class="in"><div class="h">${icon('heart-pulse')}${esc(this._c.title)}</div><div class="empty">${this._form ? 'Aucune mesure disponible pour le moment. Vérifiez que Garmin Connect ou Withings est bien connecté.' : 'Ajoutez d’abord l’intégration Hygie dans Paramètres, Appareils et services.'}</div></div></section>`}</ha-card>`;
      if (html !== this._html) { this._html = html; this.shadowRoot.innerHTML = html; }
    }
  }
  if (!customElements.get('hygie-card')) customElements.define('hygie-card', HygieCard);
  window.customCards = window.customCards || [];
  if (!window.customCards.some(c => c.type === 'hygie-card')) window.customCards.push({type:'hygie-card', name:'Hygie', description:'Santé et sport du jour', preview:false});
  console.info(`HYGIE-CARD ${VERSION}`);
})();
