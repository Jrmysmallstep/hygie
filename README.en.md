![Hygie: your health and training, together in Home Assistant](docs/images/en/banniere.png)

# Hygie

[Français](README.md) · **English**

[![Version](https://img.shields.io/github/v/release/Jrmysmallstep/hygie?label=version)](https://github.com/Jrmysmallstep/hygie/releases)
[![Tests](https://github.com/Jrmysmallstep/hygie/actions/workflows/validate.yml/badge.svg)](https://github.com/Jrmysmallstep/hygie/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5)](https://github.com/hacs/default)
[![License](https://img.shields.io/github/license/Jrmysmallstep/hygie?label=license)](LICENSE)
[![Buy me a coffee](https://img.shields.io/badge/Buy_me_a_coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/jrmysmallstep)

Hygie brings the readings from your watch and scale into a single card, tells you how hard you can reasonably train today and why, and can have an AI write a report if you want one.

**[Install](#installation)** · **[The card](#the-card)** · **[AI analysis](#ai-analysis-optional)** · **[Privacy](#privacy)** · **[Questions](#frequently-asked-questions)**

> Version **1.4.0**. Community project, not affiliated with Garmin, Withings, Google or Home Assistant. The pictures show sample data.

## What you see

| Block | Content |
|---|---|
| **Today's form** | Body Battery, readiness, sleep and steps as rings, with the suggested effort and the reasons for it |
| **My day** | Timeline of the last 24 hours: sleep, workouts, recovery, stress and their effect on Body Battery, whose curve takes the colour of the level |
| **Report** | The AI's text, if you turn it on |
| **My normal** | Heart rate, HRV, breathing, oxygen, sleep and stress compared with your last 4 weeks |
| **Body** | Weight, body fat and muscle mass, with their change over up to 30 days, and the weight chart |
| **Activity** | Steps, distance, floors, calories, sedentary and active time, moderate and vigorous minutes per week |
| **Heart and oxygen** | Heart rate, pulse oximeter, breathing, blood pressure, actual and achievable fitness age, vascular age. An arrow shows how both ages have moved over up to 90 days |
| **Sleep** | Score, duration, stages as totals or as a timeline, stress through the night, restlessness, peak HRV, naps, skin temperature, regularity of your hours and, if you want it, the link with bedroom temperature and humidity |
| **Stress** | Breakdown of the day and 4-week trend |
| **Training** | Status, HRV, VO₂ max, heat and altitude acclimation, load and load focus |
| **Latest outing** | If you turn it on: map of the route, climb, speed, heart rate zones, comparison with similar outings and an AI analysis |
| **Recent workouts** | Duration, distance and average heart rate |

A block with no data disappears: the card adapts to your devices.

![Timeline of the day](docs/images/en/journee.png)

<table>
<tr>
<td width="68%"><img src="docs/images/en/sombre.png" alt="The card in a dark theme on a computer"></td>
<td width="32%"><img src="docs/images/en/mobile.png" alt="The card on a phone"></td>
</tr>
</table>

<details>
<summary><b>See the whole card on a computer</b></summary>

![The whole card](docs/images/en/ordinateur.png)

</details>

## Devices and sources

Hygie does not connect to any brand and asks for no password. It reads the sensors of integrations you already have:

| Source | Integration needed | Provides |
|---|---|---|
| **Garmin** (enough on its own) | [Garmin Connect](https://github.com/cyberjunky/home-assistant-garmin_connect), from the Marketplace | Sleep, recovery, heart, stress, activity, workouts, and the weight entered in the Garmin app |
| **Withings** (optional) | [Withings](https://www.home-assistant.io/integrations/withings/), included with Home Assistant | Weight, body composition, blood pressure, vascular age |

**A Garmin account is enough.** If you enter your weight in the Garmin Connect app, or if a Garmin scale sends it, Hygie picks it up too. A weigh-in older than 14 days is still shown with its date, but no longer counts in the trend or the reports. Trends and the chart appear after 7 days of readings in Home Assistant.

**With Garmin Connect 3.3.0 or newer**, Hygie also receives the time of each sleep stage and every Body Battery sample of the day. With an older version, the card shows the totals of the night and the levels seen at each sync.

**With both accounts**, Garmin comes first for steps, sleep and heart rate, because a watch is worn all day. Weight and body composition then come from Withings, or from Garmin as long as Withings has no reading.

## Installation

You need Home Assistant **2026.3** or later, and at least one of the two integrations above.

1. Open the **Marketplace** in Home Assistant, or **HACS** before Home Assistant 2026.11, and search for **Hygie**.
2. Install it, then restart Home Assistant.
3. **Settings > Devices & services > Add integration > Hygie**: enter a first name and choose the accounts. Repeat for each person.
4. On a dashboard, **Add card > Hygie**. There is no resource to declare.

<details>
<summary><b>Hygie does not show up in the search</b></summary>

Add the repository by hand: in the **Marketplace** settings, open the menu, choose to add a repository from a link, paste `https://github.com/Jrmysmallstep/hygie` and pick the **Integration** category. Before Home Assistant 2026.11, use **HACS > Custom repositories**.

</details>

On first install, Hygie asks Garmin Connect for the last 28 days, one every three seconds, so the charts fill in within about two minutes.

## The card

Everything can be set in the visual editor. In YAML:

```yaml
type: custom:hygie-card
title: Health
```

| Option | Purpose | Default |
|---|---|---|
| `title` | Card title | `Health` |
| `view` | Ready-made choice: `full`, `essential`, `sport`, `health`, `compact`, or `custom` to pick the blocks | Every block |
| `sections` | With `custom` or without `view`, blocks to show, in order: `forme` (today's form), `journee` (my day), `rapport` (report), `normale` (my normal), `sommeil` (sleep), `coeur` (heart), `stress`, `corps` (body), `activite` (activity), `entrainement` (training), `sortie` (latest outing), `seances` (workouts) | All |
| `hide` | Readings to hide: `weight`, `composition`, `blood_pressure`, `vascular_age`, `fitness_age`, `heart_rate`, `hrv`, `oxygen`, `respiration`, `skin_temperature`, `calories`, `sedentary` | None |
| `profile` | Person to show: their "Today's form" sensor | The first one found |
| `show_graphs` | Shows the timeline and the charts | `true` |
| `battery_style` | Body Battery chart: `line` (coloured line) or `bars` (one bar per half hour) | `line` |
| `sleep_stages` | Sleep stages: `stages` (totals) or `timeline` | `stages` |
| `show_settings` | Shows the gear that opens Hygie in the integrations | `true` |
| `background_mode` | `glass` (translucent) or `theme` | `glass` |

**Compact mode:** with `view: compact`, the card keeps only the rings and the sentence of the day. Handy on a home page.

![The card in compact mode](docs/images/en/compact.png)

**Gear:** at the top of the card, it opens Hygie in **Devices & services**, where you set up the AI, the reports, the phone and the bedroom. Only administrators see it. It is absent from compact mode, and when the **Today's form** block is not shown.

**Hiding a reading** removes it from the whole card, charts included. Hiding weight also removes BMI and fat-free mass, which would give it away. This only affects the display: the sensors remain visible in Home Assistant, and the AI report may still mention them.

**For a wide card on a computer**, make the dashboard section span several columns. The card switches to two columns from 900 pixels, then three from 1,400.

The card is shown in French or English, following the language set in Home Assistant; every other language gets English. It also follows your 12 or 24-hour clock, and miles or kilometres. It uses the colours of the [Hestia Weather](https://github.com/Niakman13/niak-weather-integration) theme if it is installed.

## Today's form

Four levels: **rest**, **light**, **moderate** or **hard workout**. It is worked out on your own system, without AI.

It starts from training readiness or, failing that, from Body Battery or the sleep score. It then lowers the level in these cases:

- a hard workout in the last 24 or 48 hours;
- a long recovery time remaining;
- a poor night or low HRV;
- training overload;
- a return after ten days without a workout.

## My normal

Hygie works out your usual range over the last four weeks (average plus or minus 1.5 standard deviations) and places the latest reading in it. It needs 14 days of data. About one day in seven falls outside the range by pure chance: it is a personal reference, not a health alert.

## The latest outing (optional)

In **Hygie > Configure > Latest outing**, two options, both off by default: the **block**, and the **AI analysis**.

![The latest outing](docs/images/en/sortie.png)

| Case | What Hygie shows |
|---|---|
| **Similar outings exist**: same sport, distance within 15% and climb within 20% (or 40 m) | Speed, heart rate and climb per hour, compared with the average of the latest 5 at most |
| **None is similar**, but there are at least 3 outings of the same sport within a year | The size of the outing, heart rate and climb per hour. Never the speed: riding slower on a bigger outing is normal |
| **Too few outings** | The figures only |

- **Comparisons improve with time:** Garmin only gives your last ten activities. Hygie then keeps the figures of each GPS outing for up to 400 days, without its name or place.
- **The map** comes from the very latest activity only. It therefore appears with your next GPS outing, then stays even after an indoor session.
- **A difference proves nothing:** ground, wind and heat matter too.
- If you picked your blocks by hand, add **Latest outing** to the list.

## The bedroom (optional)

In **Hygie > Configure**, choose a temperature sensor, a humidity sensor, or both. Hygie then compares your coolest nights with your warmest, and your driest with your most humid: sleep duration, Body Battery gained and skin temperature. Garmin only gives skin temperature for the last night, so that comparison builds up night after night. It is never sent to the AI.

- Past nights are taken from Home Assistant's statistics, if the sensors have any.
- It needs 14 nights, and a gap of at least 1 °C or 5 points of humidity. If most of your nights are alike, it says so. It only mentions a difference that exceeds the usual noise of the readings.
- It is a comparison, not proof: season, schedule and training matter too.
- With no sensor chosen, nothing appears. This data is unticked by default for the AI.

## AI analysis (optional)

**It is off by default.** You need an integration that provides an `ai_task` entity: Google Gemini, OpenAI, Anthropic, or Ollama to stay local.

### Setting up the AI

Example with Google Gemini, which offers a free key:

1. Create a key in [Google AI Studio](https://aistudio.google.com/app/apikey). Keep it to yourself.
2. In Home Assistant: **Settings > Devices & services > Add integration > Google Gemini**, then paste the key.
3. Check that the integration contains an **AI Task** line. If not, add one from its menu. Ollama always needs this.
4. **Hygie > Configure > Artificial intelligence**: choose this model and the data to send.
5. Turn on Hygie's **AI analysis** switch, then press **Write a report** to try it.

- **Changing the AI:** choose another model in the same place, whenever you like. Your data and settings stay.
- **More or less powerful model:** it changes the quality of the text, not the figures, which Hygie works out.
- **Gemini subscription:** it does not apply to an API key, which Google manages and bills separately.
- **Google's free key:** requests are limited, and Google may use the texts to improve its products.

Each report comes with one sentence in each block of the card, all in a single AI call. It is written in French or English, like the card.

### Reports

Turn on the ones you want in **Hygie > Configure > Reports**:

| Report | When | Default |
|---|---|---|
| **Morning** | At a fixed time, or 0 to 60 minutes after you wake up | On, 8:00 |
| **Midday** | Between 11:00 and 13:00 | Off, 12:00 |
| **Evening** | Between 18:00 and 22:00 | Off, 20:00 |
| **After a workout** | As soon as the workout has synced | On |
| **Weekly review** | Sunday at 19:00, or in place of the evening report | On |

- **After waking up:** your watch gives the time you got up, which suits shift work. If the watch syncs later, the report is sent at that moment.
- **At a fixed time:** the time is a minimum. The report waits for your night, for six hours at most.
- **Midday and evening:** they always use readings less than an hour old. Otherwise they wait for a sync, one hour at midday and two in the evening, then they are dropped.
- **Sleeping in:** no midday report while you are asleep, nor less than three hours after the morning one.

### Tone and advice (optional)

In **Hygie > Configure > Tone and advice**:

| Setting | Effect |
|---|---|
| **Tone of the report** | **Neutral** (default): measured observations. **Coach**: a frank opinion and specific tips, with their reason |
| **My goal** | Stay active, improve, or ease back into sport |
| **My sports** | The list the AI picks its suggestions from: 42 sports, plus any you type |
| **Weather** | A Home Assistant weather entity, to suggest a better slot or an indoor sport |

- **Your sports are found automatically** in your ten latest Garmin sessions. A sport you remove stays removed; a sport you start is added.
- **No made-up records:** "your longest night in 12 days" is worked out by Hygie, not by the AI. So is the intensity of each session.
- **The suggested effort stays the limit**, whatever the tone and the goal. This is an instruction to the AI, which can be wrong: trust how you feel first.

### On your phone (optional)

In **Hygie > Configure > Phone**, choose the device and tick the reports to receive. With no phone chosen, everything stays on the card.

## Syncing the watch

A watch sends its data when it decides to, often every few hours. Hygie cannot force it, but opening Garmin Connect near the watch starts a sync, unless one has just finished.

- **From the card:** tap the sync time at the top. It turns orange after three hours. The Garmin Connect app opens from the Home Assistant app; on a computer, the website does.
- **From the watch:** keep the phone nearby, hold the **LIGHT** button, then choose **Sync**. If the option is missing, add it to the controls menu. The button may differ between models.
- **When a report is waiting:** the **Ask for a sync when a report is waiting** option sends a notification, once per midday or evening report. Tap it to open Garmin Connect.
- **When the night is missing:** the **sync reminder** tells you once a day, at the time you set, that the night has not arrived. Nothing is sent if the watch was not worn on the two previous nights.

The links to Garmin Connect need no special permission on the phone. They do need the Home Assistant app; other notification services only receive the text.

## Privacy

- Nothing is sent to an AI while the switch is off.
- You choose which categories are sent. **Weight, blood pressure and bedroom air are unticked by default.**
- Your name, the names of your workouts, places and GPS tracks are never sent.
- The route of the latest outing is only saved if you turn this block on. It often shows where you live, and the other users of your Home Assistant can see it. The map background is requested from OpenStreetMap, which therefore receives the area shown.
- If you choose a weather entity, the AI receives the forecast and the time of nightfall to the nearest half hour, without the name of the place.
- With an online service, the ticked data leaves your home and is subject to that provider's terms.
- Other users of your Home Assistant can see these sensors, even if the card is hidden from them.

## Frequently asked questions

<details>
<summary><b>Some charts are empty</b></summary>

Garmin does not provide the sleep score or HRV of past days: these two charts appear after four days. The Body Battery curve in the timeline relies on Home Assistant's history and fills in over the hours.

</details>

<details>
<summary><b>The card does not appear, or stays old after an update</b></summary>

Restart Home Assistant, then reload the page. In the mobile app: **Settings > Companion app > Troubleshooting > Reset frontend cache**.

</details>

<details>
<summary><b>I do not have a connected scale</b></summary>

Enter your weight in the Garmin Connect app: it appears in the **Body** block after the next sync.

</details>

<details>
<summary><b>I want to add a scale later</b></summary>

In the menu of the Hygie entry, choose **Reconfigure**.

</details>

<details>
<summary><b>My watch is not a Garmin</b></summary>

Not yet. Each brand needs a small adapter in [`sources.py`](custom_components/hygie/sources.py). Open an [issue](https://github.com/Jrmysmallstep/hygie/issues) naming the integration you use, without attaching your health data.

</details>

## Disclaimer

Hygie is not a medical device. A watch's readings and an AI's texts can be wrong. If in doubt, or if you have symptoms, see a health professional.

## Support the project

Hygie is free. If the card is useful to you, you can [buy me a coffee](https://buymeacoffee.com/jrmysmallstep). It is optional and unlocks no extra feature. A star on the repository or some feedback helps just as much.

## License

Copyright © 2026-2027 Jrmysmallstep. From version 1.4.0, Hygie is distributed under the [GNU GPL 3.0](LICENSE) or later, without any warranty. You may use, change and share it. If you distribute a modified version, keep the author's notice, state your changes and publish your code under the same licence. Versions up to 1.3.1 remain under the MIT licence.

**Name and logo:** the licence covers the code. Please give a modified version another name and another logo, and do not present it as Hygie.
