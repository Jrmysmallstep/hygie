// Renders the card without a browser, in French and in English, with every block filled.
import fs from 'node:fs';
import assert from 'node:assert/strict';

const file = process.argv[2] || new URL('../custom_components/hygie/frontend/hygie-card.js', import.meta.url);
globalThis.HTMLElement = class { attachShadow() { return this.shadowRoot = {addEventListener() {}, innerHTML: ''}; } };
globalThis.customElements = {get: () => undefined, define: (_, c) => { globalThis.Card = c; }};
globalThis.window = globalThis;
globalThis.document = {documentElement: {lang: 'fr'}, querySelector: () => null};
console.info = () => {};
(0, eval)(fs.readFileSync(file, 'utf8'));

const NOW = Date.now(), iso = n => new Date(NOW - n * 864e5).toLocaleDateString('sv');
const night = new Date(NOW); night.setDate(night.getDate() - 1); night.setHours(23, 9, 0, 0);
const u = unit => ({unit_of_measurement: unit});
const garmin = {
  sedentary_time: [498, u('min')], active_time: [142, u('min')], highly_active_time: [61, u('min')], achievable_fitness_age: [33.4], fitness_age: [36], chronological_age: [40],
  heat_acclimation: [12, u('%')], altitude_acclimation: [640, u('m')], sleep_restless_moments: [38], hrv_last_night_5min_high: [81], skin_temp_change: [-0.3, u('°C')], nap_time: [25, u('min')],
  bedtime: [night.toISOString()], wake_time: [new Date(+night + 455 * 6e4).toISOString()],
  avg_sleep_stress: [18, {sleep_stress: Array.from({length: 150}, (_, i) => ({time: new Date(+night + i * 18e4).toISOString(), value: 5 + i % 80}))}],
  last_synced: [new Date(NOW - 26 * 36e5).toISOString()], body_battery_most_recent: [58], body_battery_charged: [61], body_battery_drained: [42], training_readiness: [64],
  sleep_score: [58, {qualifier: 'POOR', restlessness_qualifier: 'good'}], hrv_status: ['balanced'], recovery_time: [18, u('h')], total_steps: [8420], daily_step_goal: [9500], total_distance: [6350, u('m')],
  active_calories: [612], total_intensity_minutes: [35], intensity_goal: [150], resting_heart_rate: [52], last_7_days_avg_resting_heart_rate: [53], latest_heart_rate: [68], min_heart_rate: [48], max_heart_rate: [142],
  latest_spo2: [96], lowest_spo2: [91], latest_respiration: [14], systolic_blood_pressure: [121], diastolic_blood_pressure: [78], vascular_age: [38], pulse_wave_velocity: [7.1], total_sleep_duration: [437], sleep_duration: [244], sleep_need: [480],
  avg_sleep_heart_rate: [54], sleep_body_battery_change: [52], deep_sleep: [82], light_sleep: [251], rem_sleep: [104], awake_sleep: [19], avg_stress_level: [31], stress_qualifier: ['very_stressful'],
  rest_stress_duration: [540], low_stress_duration: [265], medium_stress_duration: [120], high_stress_duration: [35], training_status: ['productive'], hrv_last_night_avg: [58], hrv_weekly_avg: [56],
  hrv_baseline: [50, {balancedLow: 50, balancedUpper: 66}], vo2_max: [47], endurance_score: [6120], hill_score: [58], weight: [76.4, {...u('kg'), measurement_time: new Date(NOW - 864e5).toISOString()}], fat_ratio: [18.2], muscle_mass: [59.1, u('kg')],
  bmi: [24.1], fat_free_mass: [62.4, u('kg')], floors_ascended: [9], lactate_threshold_hr: [171], ftp_cycling: [225],
  last_activities: [2, {last_activities: [{activityType: 'strength_training', startTime: `${iso(1)}T18:10:00`, duration: 3120, averageHR: 112}, {activityType: 'gravel_cycling', startTime: `${iso(2)}T10:05:00`, movingDuration: 6540, distance: 28400, averageHR: 138}]}],
};
const REASONS = ['high_readiness', 'medium_readiness', 'low_readiness', 'high_battery', 'medium_battery', 'low_battery', 'high_sleep', 'medium_sleep', 'low_sleep', 'recovery_time', 'hard_session_24h', 'hard_session_48h', 'short_sleep', 'low_hrv', 'overload', 'empty_battery', 'long_break'];
const usual = (value, low, high, status) => ({value, low, high, status});
const form = {
  version: '99.0.0', reasons: REASONS, sources: Object.fromEntries(Object.keys(garmin).map(k => [k, `sensor.g_${k}`])),
  history: Array.from({length: 28}, (_, i) => { const n = 27 - i, bed = new Date(+night - n * 864e5); return {d: iso(n), steps: 5000 + i * 150, rhr: 50 + i % 5, stress: 25 + i % 9, hrv: 52 + i % 8, sleep_score: 70 + i % 12, sleep: 400 + i % 60, intensity: 20 + i, vigorous: i % 6, sedentary_minutes: 480 + i, nap: i > 24 ? 20 : 0, bed: bed.toISOString(), wake: new Date(+bed + 45e4 * 60).toISOString(), room: 19.5, humid: 48, skin: .1}; }),
  events: [['sleep', 12, 300, 40], ['nap', 6, 25, 4], ['activity', 4, 60, -20, 'running'], ['recovery', 3, 40, 3], ['stress', 2, 45, -5]].map(([type, h, minutes, impact, sport]) => ({type, start: new Date(NOW - h * 36e5).toISOString(), minutes, impact, sport})),
  usual: {rhr: usual(57, 49, 55, 'high'), hrv: usual(58, 49, 66, 'usual'), resp: usual(14, 13, 16, 'usual'), spo2: usual(96, 94, 98, 'usual'), sleep: usual(387, 398, 492, 'low'), stress: usual(31, 23, 38, 'usual')},
  regularity: {bed: '23:12', bed_varies_by: 34, wake: '06:48', wake_varies_by: 22},
  bedroom: {temperature: {nights: 31, clear: ['gain', 'sleep', 'skin'], low: {average: 18.3, sleep: 446, gain: 54, skin: -.2}, high: {average: 20.6, sleep: 431, gain: 45, skin: .3}}, humidity: {nights: 9}},
  battery: Array.from({length: 40}, (_, i) => [Math.round((NOW - (40 - i) * 12e5) / 1000), i < 20 ? 20 + i : 85 - i]),
  stages: [['light', 0, 60], ['deep', 60, 120], ['light', 120, 300], ['rem', 300, 400], ['awake', 400, 410], ['light', 410, 455]].map(([k, a, b]) => [(+night + a * 6e4) / 1000, (+night + b * 6e4) / 1000, k]),
  outing: {type: 'mountain_biking', sport: 'mountain_biking', start: `${iso(2)}T10:05:00`, minutes: 90, km: 24.6, climb: 540, hr: 148, load: 186, speed: 16.4, zones: [6, 21, 34, 24, 5], route: [[10.5, -140.5], [10.55, -140.45], [10.5, -140.4]], route_possible: true, analysis: 'OK',
    comparison: {kind: 'similar', count: 4, rows: {speed: [16.4, 15.6], hr: [148, 153], climbing: [360, 335]}}},
  training_load: {acute: 212, range_low: 175, range_high: 329, focus: 'aerobic_low_shortage'},
};
const states = {}, entities = {};
const add = (id, platform, key, state, attributes = {}) => { states[id] = {state: String(state), attributes, last_updated: '1'}; entities[id] = {platform, translation_key: key, device_id: platform}; };
for (const [k, [v, a]] of Object.entries(garmin)) add(`sensor.g_${k}`, 'garmin_connect', k, v, a);
add('sensor.form', 'hygie', 'form', 'light', form);
add('sensor.sessions', 'hygie', 'sessions_7d', 3); add('sensor.minutes', 'hygie', 'minutes_7d', 216);
add('switch.ai', 'hygie', 'ai', 'on'); add('button.report', 'hygie', 'generate_report', 'x'); add('sensor.report', 'hygie', 'report', new Date(NOW).toISOString(), {kind: 'morning', text: 'OK'});
const callWS = async q => q.type.startsWith('history')
  ? {[q.entity_ids[0]]: [24, 41, 63, 76, 70, 58, 41, 47, 40].map((v, i) => ({s: String(v), lu: (NOW - 864e5 + i * 9e6) / 1000}))}
  : weighed(7)(q);
const WEIGHED = {weight: [77.6, 77.1, 76.9, 76.4], fat_ratio: [19.1, 18.8, 18.5, 18.2], muscle_mass: [59.1, 59.1, 59.1, 59.12], vascular_age: [37, 37, 38, 38], fitness_age: [37.2, 37, 36.4, 36]};
function weighed(step) { return q => Object.fromEntries(q.statistic_ids.map(id => [id, (WEIGHED[id.replace('sensor.g_', '')] || []).map((mean, i) => ({start: NOW - (3 - i) * step * 864e5, mean}))])); }

export async function draw(language, more = {}, change = {}, config = {}) {
  const card = new Card(); card.setConfig({type: 'custom:hygie-card', ...config});
  card.hass = {language, states: {...states, ...change}, entities, callWS, ...more};
  await new Promise(done => setTimeout(done, 1)); card._render();
  return card.shadowRoot.innerHTML.replace(/<style>[^]*?<\/style>/, '');
}
const words = html => html.replace(/ data-line="[^"]*"/g, m => ' ' + m.replace(/&quot;/g, ' ')).replace(/<[^>]*?(title|aria-label|data-cap)="([^"]*)"[^>]*>/g, ' $2 ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');

if (process.argv[3]) { process.stdout.write(await draw(process.argv[3])); process.exit(); }

const fr = words(await draw('fr')), en = words(await draw('en', {config: {unit_system: {length: 'mi', temperature: '°F'}}})), de = words(await draw('de'));
assert.match(fr, /Ma journée/); assert.match(fr, /Reste sur une séance légère/); assert.match(fr, /28,4 km/);
assert.match(en, /My day/); assert.match(en, /Keep it to a light workout/); assert.match(en, /17\.6 mi/); assert.match(en, /64\.9 °F/); assert.match(en, /11:09 PM/);
assert.match(de, /My day/); assert.match(de, /23:09/);
for (const text of [en, de]) {
  const left = text.match(/[a-zàâçéèêëîïôûùœ’]*[àâçéèêëîïôûùœ][a-zàâçéèêëîïôûùœ]*|\b(?:nuits?|jours?|hier|aujourd|moyenne|entre|et|de|du|la|le|les|sur|avec|pour|pas|en|tes|ta|une?|sommeil|pouls|poids)\b/gi) || [];
  assert.deepEqual([...new Set(left)], [], 'French words left in the English card');
}
// The sync time opens Garmin Connect: the app on a phone, the website elsewhere.
const link = async ua => { Object.defineProperty(globalThis, 'navigator', {value: {userAgent: ua, language: 'fr'}, configurable: true}); return (await draw('fr')).match(/<a class="r sy[^>]*href="([^"]*)"/)[1]; };
assert.equal(await link('Mozilla/5.0 (Linux; Android 16; Pixel) Mobile Home Assistant/2026.12.1 (Android 16)'), 'app://com.garmin.android.apps.connectmobile');
assert.equal(await link('Mozilla/5.0 (Linux; Android 16; Pixel) Chrome/140 Mobile'), 'https://connect.garmin.com/');
assert.equal(await link('Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) Home Assistant/2026.12'), 'gcm-ciq://');
assert.equal(await link('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'), 'https://connect.garmin.com/');
assert.ok(!/undefined|NaN|\[object/.test(fr + en + de));

// Ready-made views, compact mode and hidden readings.
const show = async config => words(await draw('fr', {}, {}, config)), blocks = async config => [...(await draw('fr', {}, {}, config)).matchAll(/<span class="ic"[^]*?<\/span>([^<]+)</g)].map(m => m[1]);
const all = await blocks({});
assert.equal(all.length, 12);
assert.deepEqual(await blocks({view: 'full', sections: ['stress']}), all);
assert.deepEqual(await blocks({sections: ['stress', 'corps']}), ['Stress', 'Corps']);
assert.deepEqual(await blocks({view: 'custom', sections: ['stress', 'corps']}), ['Stress', 'Corps']);
assert.deepEqual(await blocks({view: 'essential', sections: ['stress']}), ['Santé', 'Ma journée', 'Sommeil']);
assert.deepEqual(await blocks({view: 'sport'}), ['Santé', 'Ma journée', 'Entraînement', 'Dernière sortie', 'Dernières séances', 'Activité']);
assert.deepEqual(await blocks({view: 'health'}), ['Santé', 'Ma normale', 'Sommeil', 'Cœur et oxygène', 'Stress', 'Corps']);
assert.deepEqual(await blocks({view: 'compact', sections: ['stress']}), ['Santé']);
const compact = await show({view: 'compact'});
assert.match(compact, /Reste sur une séance légère/); assert.match(compact, /58 Body Battery 64 Préparation 58 Sommeil 8,4 k Pas/);
const gone = {weight: /Poids|IMC|Masse maigre|76,4|24,1/, composition: /Masse (grasse|musculaire|maigre)/, blood_pressure: /Tension|121/, vascular_age: /Âge vasculaire|onde de pouls/, fitness_age: /Âge physique|âge réel/, heart_rate: /[Pp]ouls (au repos|moyen)|Au repos|Seuil lactique|bpm/, hrv: /VFC/, oxygen: /[Oo]xygène moyen|SpO₂/, respiration: /Respiration/, skin_temperature: /[Pp]eau/, calories: /Calories/, sedentary: /[Ss]édentaire/};
const complete = await show({});
for (const [name, trace] of Object.entries(gone)) { assert.match(complete, trace, name); const text = await show({hide: [name]}); assert.doesNotMatch(text, trace, name); assert.ok(!/undefined|NaN/.test(text), name); }
assert.match(await show({hide: ['weight']}), /Masse grasse/);
assert.deepEqual(await blocks({hide: Object.keys(gone)}).then(l => l.includes('Corps')), false);
assert.throws(() => new Card().setConfig({hide: 'weight'}));

// Body trends: a change under each value after a week, an explanation before that, and one chart only.
const body = async (language, ws, config = {}) => { const html = await draw(language, {callWS: async q => q.type.startsWith('history') ? callWS(q) : ws(q)}, {}, {sections: ['corps'], ...config}); return [words(html), (html.match(/class="sp"/g) || []).length]; };
let [text, charts] = await body('fr', weighed(7));
assert.match(text, /76,4 kg −1,2 kg \(−1,5 %\) en 21 jours/); assert.match(text, /18,2 % −0,9 point en 21 jours/); assert.match(text, /59,1 kg stable sur 21 jours/); assert.equal(charts, 1); assert.doesNotMatch(text, /7 jours de mesures/);
[text] = await body('en', weighed(7));
assert.match(text, /−1\.2 kg \(−1\.5%\) in 21 days/); assert.match(text, /−0\.9 pts in 21 days/); assert.match(text, /steady over 21 days/);
[text, charts] = await body('fr', weighed(1));
const due = new Date(NOW + 4 * 864e5).toLocaleDateString('fr', {day: 'numeric', month: 'long'});
assert.ok(text.includes(`à partir du ${due}, après 7 jours de mesures`), text); assert.equal(charts, 0); assert.doesNotMatch(text, /en 3 jours|stable/);
[text] = await body('en', weighed(1)); assert.match(text, /will appear from .* after 7 days of readings/);
[text] = await body('fr', () => ({})); assert.match(text, /s’afficheront après 7 jours de mesures/);
[text] = await body('fr', () => { throw new Error('no recorder'); }); assert.doesNotMatch(text, /7 jours/); assert.match(text, /76,4 kg/);
[text, charts] = await body('fr', weighed(7), {hide: ['weight']}); assert.match(text, /−0,9 point/); assert.equal(charts, 0); assert.doesNotMatch(text, /77|76,4/);

// Body Battery: Garmin's samples first, then two styles. Sleep stages: a timeline on request, the totals otherwise.
const day = async (config = {}, change = {}, more = {}) => draw('fr', more, change, {sections: ['journee'], ...config}), withForm = extra => ({'sensor.form': {...states['sensor.form'], attributes: {...form, ...extra}}});
let html = await day();
assert.match(html, /entre <b>20<\/b> et <b>76<\/b>/); assert.match(html, /class="nt"/); assert.match(html, /<polyline/); assert.doesNotMatch(html, /bars2/);
html = await day({battery_style: 'bars'}); assert.match(html, /bars2/); assert.doesNotMatch(html, /<polyline/); assert.ok((html.match(/height:[\d.]+%;background/g) || []).length > 20);
html = await day({}, withForm({battery: []})); assert.match(html, /entre <b>24<\/b> et <b>76<\/b>/); assert.match(html, /<polyline/);
const sleep = async (config = {}, change = {}) => draw('fr', {}, change, {sections: ['sommeil'], ...config}), timeline = {sleep_stages: 'timeline'};
const totals = {}; for (const k of ['deep_sleep', 'light_sleep', 'rem_sleep']) { totals[`sensor.g_${k}`] = {state: '90', attributes: u('min')}; }
const known = {...totals, 'sensor.form': {...states['sensor.form'], attributes: {...form, sources: {...form.sources, deep_sleep: 'sensor.g_deep_sleep', light_sleep: 'sensor.g_light_sleep', rem_sleep: 'sensor.g_rem_sleep'}}}};
assert.doesNotMatch(await sleep({}, known), /class="hy"/); assert.match(await sleep({}, known), /class="bar"/);
html = await sleep(timeline, known); assert.match(html, /class="hy"/); assert.match(html, /Phases de la nuit/); assert.match(html, /Profond <b>1 h 30/); assert.match(html, /23:09<\/b> à <b>06:44/);
const old = known['sensor.form']; for (const stages of [[], form.stages.map(([a, b, k]) => [a - 86400, b - 86400, k])]) { html = await sleep(timeline, {...known, 'sensor.form': {...old, attributes: {...old.attributes, stages}}}); assert.doesNotMatch(html, /class="hy"/); assert.match(html, /class="bar"/); }
// The settings button is for administrators, and leads to the integration.
const gear = async (user, config = {}) => /data-config/.test(await draw('fr', {user}, {}, config));
assert.deepEqual([await gear({is_admin: true}), await gear({is_admin: false}), await gear(undefined), await gear({is_admin: true}, {show_settings: false}), await gear({is_admin: true}, {view: 'compact'})], [true, false, false, false, false]);

// The latest outing: hidden until the integration gives it, compared with similar ones or only put in context.
const trip = async (extra = {}, {lang = 'fr', more = {}, config = {}, change = {}} = {}) => draw(lang, more, {...withForm({outing: extra && {...form.outing, ...extra}}), ...change}, {sections: ['sortie'], ...config});
assert.deepEqual(await blocks({sections: ['sortie']}), ['Dernière sortie']); assert.doesNotMatch(await trip(null), /Dernière sortie/);
html = await trip(); text = words(html);
assert.match(text, /VTT, /); assert.match(text, /24,6 km/); assert.match(text, /540 m/); assert.match(text, /16,4 km\/h/); assert.match(text, /tes 4 sorties comparables/); assert.match(text, /\+0,8 km\/h/); assert.match(text, /−5 bpm/); assert.match(text, /360 m\/h \+25 m\/h/); assert.match(text, /Analyse de la sortie, par IA OK/);
assert.match(html, /tile\.openstreetmap\.org\/\d+\/\d+\/\d+\.png/); assert.match(html, /© OpenStreetMap/); assert.doesNotMatch(html, /class="map dark"/);
html = await trip({}, {more: {themes: {darkMode: true}, callWS: async q => q.type === 'map_tiles/access_token' ? {token: 'a&"b'} : callWS(q)}}); assert.match(html, /\/api\/map_tiles\/raster\/\d+\/\d+\/\d+\.png\?token=a%26%22b"/); assert.match(html, /class="map dark"/); assert.doesNotMatch(html, /tile\.openstreetmap/);
text = words(await trip({route: [], analysis: null, comparison: null})); assert.match(text, /après ta prochaine sortie GPS/); assert.match(text, /Pas encore de sortie comparable/); assert.doesNotMatch(text, /par IA/);
const usualTrip = {km: 48.3, comparison: {kind: 'usual', count: 3, size: 2.2, longest_in_days: 61, rows: {hr: [150, 150], climbing: [377, 340]}}};
text = words(await trip(usualTrip)); assert.match(text, /Grande sortie : 2,2 fois ta distance habituelle, la plus longue depuis 61 jours/); assert.match(text, /pas une mesure de progrès/); assert.match(text, /150 bpm stable/);
text = words(await trip({type: 'trail_running', speed: 10, comparison: {kind: 'similar', count: 1, rows: {speed: [10, 9.5]}}})); assert.match(text, /Trail, /); assert.match(text, /Allure moyenne 6:00 \/km/); assert.match(text, /−0:19 \/km/); assert.match(text, /ta sortie comparable/);
text = words(await trip({}, {lang: 'en', more: {config: {unit_system: {length: 'mi'}}}})); assert.match(text, /15\.3 mi/); assert.match(text, /1,772 ft/); assert.match(text, /10\.2 mi\/h/); assert.match(text, /your 4 similar outings/); assert.doesNotMatch(text, /sortie/);
assert.doesNotMatch(words(await trip({}, {config: {hide: ['heart_rate']}})), /bpm|zone/i);
assert.doesNotMatch(await trip({}, {change: {'switch.ai': {...states['switch.ai'], state: 'off'}}}), /class="ana"/);

// The whole night counts, not only what follows midnight; the AI's sentence goes when a newer night is on display.
const slept = async change => words(await draw('fr', {}, change, {sections: ['sommeil']})), said = at => ({'sensor.report': {state: new Date(at).toISOString(), attributes: {kind: 'evening', text: 'OK', insights: {sleep: 'NUITCOURTE'}}, last_updated: '1'}});
const woke = at => ({'sensor.g_wake_time': {...states['sensor.g_wake_time'], state: at}}), justNow = Date.now(), up = new Date(justNow - 2000).toISOString();
text = await slept({...said(justNow - 1000), ...woke(up)}); assert.match(text, /Durée 7 h 17/); assert.doesNotMatch(text, /4 h 04/); assert.match(text, /NUITCOURTE/);
assert.doesNotMatch(await slept({...said(justNow - 3000), ...woke(up)}), /NUITCOURTE/); assert.doesNotMatch(await slept({...said(justNow - 864e5), ...woke('unknown')}), /NUITCOURTE/);
const noTotal = {...states['sensor.g_total_sleep_duration'], state: 'unknown'}, sumOf = ['deep_sleep', 'light_sleep', 'rem_sleep'].reduce((n, k) => n + garmin[k][0], 0);
assert.match(await slept({'sensor.g_total_sleep_duration': noTotal}), new RegExp(`Durée ${Math.floor(sumOf / 60)} h ${String(sumOf % 60).padStart(2, '0')}`));

// Ages: together in the heart block with an arrow, in the training block when there is no heart block.
const ages = async (sections, step = 7, more = {}) => draw('fr', {callWS: async q => q.type.startsWith('history') ? callWS(q) : weighed(step)(q)}, more, {sections}), arrows = h => [...h.matchAll(/mdi:(arrow-top-right|arrow-bottom-right|minus)"/g)].map(m => m[1]);
html = await ages(['coeur', 'entrainement']); assert.deepEqual(arrows(html), ['arrow-bottom-right', 'arrow-top-right']); assert.equal(html.match(/Âge physique/g).length, 1); assert.ok(html.indexOf('Âge physique') < html.indexOf('Entraînement')); assert.match(html, /en baisse sur 21 jours/);
assert.deepEqual(arrows(await ages(['entrainement'])), ['arrow-bottom-right']); assert.deepEqual(arrows(await ages(['coeur'], 1)), []);
assert.deepEqual(arrows(await ages(['coeur'], 7, {'sensor.g_vascular_age': {state: '37.4', attributes: {}}, 'sensor.g_fitness_age': {state: '37', attributes: {}}})), ['minus', 'minus']);
assert.match(words(await ages(['coeur'], 7, {'sensor.g_vascular_age': {state: '37.4', attributes: {}}})), /Âge vasculaire 37,4 ans/);

// The visual editor: every field has a label, and nothing stays in French elsewhere.
const fields = l => l.flatMap(x => x.schema ? [x, ...fields(x.schema)] : [x]);
for (const [lang, french] of [['fr', true], ['en', false]]) {
  document.querySelector = () => ({hass: {language: lang}});
  const form = Card.getConfigForm(), list = fields(form.schema), text = JSON.stringify(list.map(x => [x.title || form.computeLabel(x), form.computeHelper(x), x.selector?.select?.options.map(o => o.label)]));
  assert.ok(list.every(x => x.title || form.computeLabel(x)));
  assert.equal(/[àâçéèêëîïôûù]|Vide|Poids/.test(text), french, text);
}
document.querySelector = () => null;

// Nothing read from Home Assistant may reach the page as markup: replace every value in turn
// (in a list, the same field of every item at once).
const EVIL = '"><img src=x onerror=alert(1)>', leaks = [];
const leaves = (o, path = []) => o && typeof o === 'object' ? Array.isArray(o) ? [...new Set(o.flatMap(v => leaves(v, [...path, '*']).map(p => p.join('|'))))].map(p => p.split('|')) : Object.entries(o).flatMap(([k, v]) => leaves(v, [...path, k])) : [path];
const swap = (o, [k, ...rest]) => { if (k === '*') return o.map(v => rest.length ? swap(v, rest) : EVIL); const copy = {...o}; copy[k] = rest.length ? swap(copy[k], rest) : EVIL; return copy; };
let tried = 0;
for (const [id, s] of Object.entries(states)) for (const path of [['state'], ['attributes', 'unit_of_measurement'], ...leaves(s.attributes, ['attributes'])]) {
  tried++;
  try { if (/<img src=x|onerror=alert\(1\)>/.test((await draw('en', {}, {[id]: swap(s, path)}, timeline)).replace(/&lt;img src=x onerror=alert\(1\)&gt;/g, ''))) leaks.push(`${id} ${path.join('.')}`); } catch (e) { leaks.push(`${id} ${path.join('.')} stops the card: ${e.message}`); }
}
assert.ok(tried > 200, `${tried} values tried`);
assert.deepEqual(leaks, [], 'Unescaped values in the card');

// Every fixed text of the tables has a translation.
const source = fs.readFileSync(file, 'utf8'), dictionary = source.slice(source.indexOf('const EN = {'), source.indexOf('let FR ='));
for (const table of ['SECTIONS', 'TRAIN', 'HRV', 'STRESS', 'SLEEPQ', 'SPORT', 'OUT', 'LEVEL', 'WHY', 'FOCUS', 'USUAL', 'KIND', 'VIEWS', 'FORM', 'BATTERY', 'NIGHT', 'STAGE']) {
  const line = source.match(new RegExp(`const ${table} = (.*)`))[1];
  for (const [, text] of line.matchAll(/'((?:[A-ZÀ-Üa-zà-ü])[^']*(?:[a-zà-ü’]|\s)[^']*)'/g)) if (/[A-ZÀ-Ü\s]/.test(text)) assert.ok(dictionary.includes(`'${text}':`), `${table}: “${text}” has no translation`);
}
console.log('card: French and English OK');
