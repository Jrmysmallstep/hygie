![Hygie : votre santé et votre sport, réunis dans Home Assistant](docs/images/banniere.png)

# Hygie

**Français** · [English](README.en.md)

[![Version](https://img.shields.io/github/v/release/Jrmysmallstep/hygie?label=version)](https://github.com/Jrmysmallstep/hygie/releases)
[![Tests](https://github.com/Jrmysmallstep/hygie/actions/workflows/validate.yml/badge.svg)](https://github.com/Jrmysmallstep/hygie/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5)](https://github.com/hacs/default)
[![Licence](https://img.shields.io/github/license/Jrmysmallstep/hygie?label=licence)](LICENSE)
[![Offrir un café](https://img.shields.io/badge/Offrir_un_caf%C3%A9-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/jrmysmallstep)

Hygie réunit les mesures de votre montre et de votre balance dans une seule carte, vous dit quel effort est raisonnable aujourd'hui et pourquoi, et peut faire rédiger un rapport par une IA si vous le souhaitez.

**[Installer](#installation)** · **[La carte](#la-carte)** · **[L'analyse IA](#lanalyse-ia-facultative)** · **[Vie privée](#vie-privée)** · **[Questions](#questions-fréquentes)**

> Version **1.4.0**. Projet communautaire, sans lien avec Garmin, Withings, Google ou Home Assistant. Les images montrent des données d'exemple.

## Ce que vous voyez

| Bloc | Contenu |
|---|---|
| **Forme du jour** | Body Battery, préparation, sommeil et pas en anneaux, avec l'effort conseillé et ses raisons |
| **Ma journée** | Frise des dernières 24 heures : sommeil, séances, récupération, stress et leur effet sur la Body Battery, dont la courbe suit la couleur du niveau |
| **Rapport** | Le texte de l'IA, si vous l'activez |
| **Ma normale** | Pouls, VFC, respiration, oxygène, sommeil et stress comparés à vos 4 dernières semaines |
| **Corps** | Poids, masse grasse et musculaire, avec leur évolution sur 30 jours au plus, et la courbe du poids |
| **Activité** | Pas, distance, étages, calories, temps sédentaire et actif, minutes modérées et intenses par semaine |
| **Cœur et oxygène** | Pouls, oxymètre, respiration, tension, âge physique réel et atteignable, âge vasculaire. Une flèche indique l'évolution des deux âges sur 90 jours au plus |
| **Sommeil** | Score, durée, phases en totaux ou en ligne de temps, stress au fil de la nuit, calme de la nuit, pic de VFC, siestes, température de la peau, régularité des horaires et, si vous le voulez, lien avec la température et l'humidité de la chambre |
| **Stress** | Répartition du jour et tendance sur 4 semaines |
| **Entraînement** | Statut, VFC, VO₂ max, acclimatation à la chaleur et à l'altitude, charge et équilibre de charge |
| **Dernière sortie** | Si vous l'activez : carte du parcours, dénivelé, vitesse, zones cardiaques, comparaison avec vos sorties proches et analyse par l'IA |
| **Dernières séances** | Durée, distance et pouls moyen |

Un bloc sans donnée disparaît : la carte s'adapte à votre matériel.

![Frise de la journée](docs/images/journee.png)

<table>
<tr>
<td width="68%"><img src="docs/images/sombre.png" alt="La carte en thème sombre sur ordinateur"></td>
<td width="32%"><img src="docs/images/mobile.png" alt="La carte sur téléphone"></td>
</tr>
</table>

<details>
<summary><b>Voir la carte entière sur ordinateur</b></summary>

![La carte entière](docs/images/ordinateur.png)

</details>

## Matériel et sources

Hygie ne se connecte à aucune marque et ne demande aucun mot de passe. Elle lit les capteurs d'intégrations déjà installées :

| Source | Intégration nécessaire | Fournit |
|---|---|---|
| **Garmin** (suffit seul) | [Garmin Connect](https://github.com/cyberjunky/home-assistant-garmin_connect), depuis le Marketplace | Sommeil, récupération, cœur, stress, activité, séances, et le poids saisi dans l'application Garmin |
| **Withings** (facultatif) | [Withings](https://www.home-assistant.io/integrations/withings/), fournie avec Home Assistant | Poids, composition corporelle, tension, âge vasculaire |

**Un compte Garmin suffit.** Si vous saisissez votre poids dans l'application Garmin Connect, ou si une balance Garmin l'envoie, Hygie le récupère aussi. Une pesée de plus de 14 jours reste affichée avec sa date, mais n'entre plus dans la tendance ni dans les rapports. Les tendances et la courbe apparaissent après 7 jours de mesures dans Home Assistant.

**Avec Garmin Connect 3.3.0 ou plus récent**, Hygie reçoit aussi l'heure de chaque phase du sommeil et tous les relevés Body Battery de la journée. Avec une version plus ancienne, la carte affiche les totaux de la nuit et les valeurs vues à chaque synchronisation.

**Avec les deux comptes**, Garmin est prioritaire pour les pas, le sommeil et le pouls, car une montre se porte en continu. Le poids et la composition corporelle viennent alors de Withings, ou de Garmin tant que Withings n'a aucune mesure.

## Installation

Il faut Home Assistant **2026.3** ou plus récent, et au moins une des deux intégrations ci-dessus.

1. Ouvrez le **Marketplace** de Home Assistant, ou **HACS** avant Home Assistant 2026.11, et cherchez **Hygie**.
2. Installez-la, puis redémarrez Home Assistant.
3. **Paramètres > Appareils et services > Ajouter une intégration > Hygie** : indiquez un prénom et choisissez les comptes. Recommencez pour chaque personne.
4. Sur un tableau de bord, **Ajouter une carte > Hygie**. Il n'y a aucune ressource à déclarer.

<details>
<summary><b>Hygie n'apparaît pas dans la recherche</b></summary>

Ajoutez le dépôt à la main : **Paramètres > Marketplace > menu > Ajouter depuis un lien**, collez `https://github.com/Jrmysmallstep/hygie` et choisissez la catégorie **Intégration**. Avant Home Assistant 2026.11, passez par **HACS > Dépôts personnalisés**.

</details>

À la première installation, Hygie demande à Garmin Connect les 28 derniers jours, un toutes les trois secondes. Les graphiques se remplissent donc en deux minutes environ.

## La carte

Tout se règle dans l'éditeur visuel. En YAML :

```yaml
type: custom:hygie-card
title: Santé
```

| Option | Rôle | Par défaut |
|---|---|---|
| `title` | Titre de la carte | `Santé` (`Health` en anglais) |
| `view` | Modèle tout prêt : `full`, `essential`, `sport`, `health`, `compact`, ou `custom` pour choisir les blocs | Tous les blocs |
| `sections` | Avec `custom` ou sans `view`, blocs à afficher, dans l'ordre : `forme`, `journee`, `rapport`, `normale`, `sommeil`, `coeur`, `stress`, `corps`, `activite`, `entrainement`, `sortie`, `seances` | Tous |
| `hide` | Mesures à masquer : `weight`, `composition`, `blood_pressure`, `vascular_age`, `fitness_age`, `heart_rate`, `hrv`, `oxygen`, `respiration`, `skin_temperature`, `calories`, `sedentary` | Aucune |
| `profile` | Personne à afficher : son capteur « Forme du jour » | La première trouvée |
| `show_graphs` | Affiche la frise et les graphiques | `true` |
| `battery_style` | Courbe Body Battery : `line` (ligne colorée) ou `bars` (une barre par demi-heure) | `line` |
| `sleep_stages` | Phases du sommeil : `stages` (totaux) ou `timeline` (ligne de temps) | `stages` |
| `show_settings` | Affiche la roue dentée qui ouvre Hygie dans les intégrations | `true` |
| `background_mode` | `glass` (translucide) ou `theme` | `glass` |

**Mode compact :** avec `view: compact`, la carte ne garde que les anneaux et la phrase du jour. Pratique sur une page d'accueil.

![La carte en mode compact](docs/images/compact.png)

**Roue dentée :** en haut de la carte, elle ouvre Hygie dans **Appareils et services**, où se règlent l'IA, les rapports, le téléphone et la chambre. Seuls les administrateurs la voient. Elle est absente du mode compact et si le bloc **Forme du jour** n'est pas affiché.

**Masquer une mesure** la retire de toute la carte, courbes comprises. Masquer le poids retire aussi l'IMC et la masse maigre, qui permettraient de le retrouver. C'est un choix d'affichage : les capteurs restent visibles dans Home Assistant, et le rapport de l'IA peut encore en parler.

**Pour une carte large sur ordinateur**, réglez la section du tableau de bord sur plusieurs colonnes. La carte passe à deux colonnes à partir de 900 pixels, puis à trois à partir de 1 400.

Elle reprend les couleurs du thème [Hestia Weather](https://github.com/Niakman13/niak-weather-integration) s'il est installé. Elle s'affiche en français ou en anglais, selon la langue choisie dans Home Assistant, avec l'heure et les unités qui y sont réglées.

## La forme du jour

Quatre niveaux : **repos**, **séance légère**, **modérée** ou **soutenue**. Le calcul se fait chez vous, sans IA.

Il part de la préparation à l'entraînement ou, à défaut, de la Body Battery ou du score de sommeil. Il baisse ensuite le niveau dans ces cas :

- séance intense dans les dernières 24 ou 48 heures ;
- récupération encore longue ;
- mauvaise nuit ou VFC basse ;
- surcharge d'entraînement ;
- reprise après dix jours sans séance.

## Ma normale

Hygie calcule votre plage habituelle sur les quatre dernières semaines (moyenne plus ou moins 1,5 écart type) et y place la dernière mesure. Il faut 14 jours de données. Environ un jour sur sept sort de la plage par simple hasard : c'est un repère personnel, pas une alerte de santé.

## La dernière sortie (facultatif)

Dans **Hygie > Configurer > Dernière sortie**, deux options, éteintes par défaut : le **bloc**, et l'**analyse par l'IA**.

![La dernière sortie](docs/images/sortie.png)

| Cas | Ce qu'affiche Hygie |
|---|---|
| **Des sorties proches existent** : même sport, distance à 15 % près et dénivelé à 20 % près (ou 40 m) | Vitesse, pouls et montée par heure, comparés à la moyenne des 5 dernières au plus |
| **Aucune n'est proche**, mais au moins 3 sorties du même sport sur un an | La taille de la sortie, le pouls et la montée par heure. Jamais la vitesse : rouler moins vite sur une plus grande sortie est normal |
| **Trop peu de sorties** | Les chiffres seuls |

- **Les comparaisons s'enrichissent avec le temps :** Garmin ne donne que vos dix dernières activités. Hygie garde ensuite les chiffres de chaque sortie GPS pendant 400 jours au plus, sans son nom ni son lieu.
- **La carte** vient de la dernière activité seulement. Elle apparaît donc à votre prochaine sortie GPS, puis reste affichée même après une séance en intérieur.
- **Un écart n'est pas une preuve :** le terrain, le vent et la chaleur jouent aussi.
- Si vous avez choisi vos blocs à la main, ajoutez **Dernière sortie** à la liste.

## La chambre (facultatif)

Dans **Hygie > Configurer**, choisissez un capteur de température, un capteur d'humidité, ou les deux. Hygie compare alors vos nuits les plus fraîches aux plus chaudes, et les plus sèches aux plus humides : durée de sommeil, gain de Body Battery et température de la peau. Garmin ne donne cette dernière que pour la nuit passée : la comparaison se construit donc au fil des nuits, et n'est jamais envoyée à l'IA.

- Les nuits passées sont reprises des statistiques de Home Assistant, si les capteurs en ont.
- Il faut 14 nuits, et au moins 1 °C ou 5 points d'humidité d'écart. Si la plupart de vos nuits se ressemblent, elle le dit. Elle ne parle de différence que si elle dépasse le bruit habituel des mesures.
- C'est une comparaison, pas une preuve : la saison, les horaires ou le sport jouent aussi.
- Sans capteur choisi, rien n'apparaît. La donnée est décochée par défaut pour l'IA.

## L'analyse IA (facultative)

**Elle est éteinte par défaut.** Il faut une intégration qui fournit une entité `ai_task` : Google Gemini, OpenAI, Anthropic, ou Ollama pour rester en local.

### Configurer l'IA

Exemple avec Google Gemini, qui propose une clé gratuite :

1. Créez une clé sur [Google AI Studio](https://aistudio.google.com/app/apikey). Gardez-la pour vous.
2. Dans Home Assistant : **Paramètres > Appareils et services > Ajouter une intégration > Google Gemini**, puis collez la clé.
3. Vérifiez que l'intégration contient une ligne **AI Task**. Sinon, ajoutez-la depuis son menu. C'est toujours nécessaire avec Ollama.
4. **Hygie > Configurer > Intelligence artificielle** : choisissez ce modèle et les données transmises.
5. Allumez l'interrupteur **Analyse IA** de Hygie, puis touchez **Rédiger un rapport** pour essayer.

- **Changer d'IA :** choisissez un autre modèle au même endroit, quand vous voulez. Vos données et vos réglages restent en place.
- **Modèle plus ou moins puissant :** il change la qualité du texte, pas les chiffres, qui sont calculés par Hygie.
- **Abonnement Gemini :** il ne s'applique pas à une clé API, que Google gère et facture à part.
- **Clé gratuite de Google :** les demandes sont limitées, et Google peut utiliser les textes pour améliorer ses produits.

Chaque rapport s'accompagne d'une phrase dans chaque bloc de la carte, le tout en un seul appel à l'IA.

### Les rapports

Activez ceux que vous voulez dans **Hygie > Configurer > Rapports** :

| Rapport | Quand | Par défaut |
|---|---|---|
| **Matin** | À heure fixe, ou de 0 à 60 minutes après votre réveil | Activé, à 8 h |
| **Midi** | Entre 11 h et 13 h | Éteint, 12 h |
| **Soir** | Entre 18 h et 22 h | Éteint, 20 h |
| **Après une séance** | Dès que la séance est synchronisée | Activé |
| **Bilan de la semaine** | Le dimanche à 19 h, ou à la place du rapport du soir | Activé |

- **Après le réveil :** l'heure du lever vient de votre montre, ce qui convient aux horaires décalés. Si la montre se synchronise plus tard, le rapport part à ce moment-là.
- **À heure fixe :** l'heure est un minimum. Le rapport attend votre nuit, pendant six heures au plus.
- **Midi et soir :** ils utilisent toujours des données de moins d'une heure. Sinon, ils attendent une synchronisation, une heure à midi et deux heures le soir, puis ils sont abandonnés.
- **Lever tardif :** pas de rapport de midi tant que vous dormez, ni moins de trois heures après celui du matin.

### Le ton et les conseils (facultatif)

Dans **Hygie > Configurer > Ton et conseils** :

| Réglage | Effet |
|---|---|
| **Ton du rapport** | **Neutre** (par défaut) : des constats mesurés. **Coach** : un avis franc et des conseils précis, avec leur raison |
| **Mon objectif** | Rester actif, progresser ou reprendre en douceur |
| **Mes sports** | La liste où l'IA choisit ses suggestions : 42 sports, et ceux que vous tapez vous-même |
| **Météo** | Une entité météo de Home Assistant, pour proposer un meilleur créneau ou un sport d'intérieur |

- **Vos sports sont repérés tout seuls** dans vos dix dernières séances Garmin. Un sport que vous retirez reste retiré ; un sport que vous commencez s'ajoute.
- **Pas de faux records :** « votre plus longue nuit depuis 12 jours » est calculé par Hygie, pas par l'IA. L'intensité de chaque séance aussi.
- **L'effort conseillé reste la limite**, quels que soient le ton et l'objectif. C'est une consigne donnée à l'IA, qui peut se tromper : fiez-vous d'abord à vos sensations.

### Sur votre téléphone (facultatif)

Dans **Hygie > Configurer > Téléphone**, choisissez l'appareil et cochez les rapports à recevoir. Sans téléphone choisi, tout reste sur la carte.

## Synchroniser la montre

Une montre envoie ses données quand elle le décide, souvent toutes les quelques heures. Hygie ne peut pas l'y forcer, mais ouvrir Garmin Connect près de la montre lance une synchronisation, sauf si elle vient d'en faire une.

- **Depuis la carte :** touchez l'heure de synchronisation, en haut. Elle passe en orange après trois heures. L'application Garmin Connect s'ouvre depuis l'application Home Assistant ; sur un ordinateur, c'est le site.
- **Depuis la montre :** gardez le téléphone à proximité, maintenez le bouton **LIGHT**, puis choisissez **Synchroniser**. Si l'option n'apparaît pas, ajoutez-la au menu des commandes. Le bouton peut changer selon le modèle.
- **Quand un rapport attend :** l'option **Demander une synchronisation si un rapport attend** envoie une notification, une fois par rapport de midi ou du soir. Touchez-la pour ouvrir Garmin Connect.
- **Quand la nuit manque :** le **rappel de synchronisation** prévient une fois par jour, à l'heure voulue, si la nuit n'est pas arrivée. Rien n'est envoyé si la montre n'a pas été portée les deux nuits précédentes.

Les liens vers Garmin Connect ne demandent aucune autorisation particulière sur le téléphone. Ils demandent l'application Home Assistant ; les autres services de notification reçoivent seulement le texte.

## Vie privée

- Rien n'est envoyé à une IA tant que l'interrupteur est éteint.
- Vous choisissez les catégories transmises. **Le poids, la tension et l'air de la chambre sont décochés par défaut.**
- Votre nom, le nom de vos séances, les lieux et les tracés GPS ne sont jamais envoyés.
- Le tracé de la dernière sortie n'est enregistré que si vous activez ce bloc. Il montre souvent où vous habitez, et les autres utilisateurs de votre Home Assistant peuvent le voir. Le fond de carte est demandé à OpenStreetMap, qui reçoit donc la zone affichée.
- Si vous choisissez une entité météo, l'IA reçoit les prévisions et l'heure de la nuit à la demi-heure près, sans le nom du lieu.
- Avec un service en ligne, les données cochées quittent votre domicile et suivent les conditions de ce fournisseur.
- Les autres utilisateurs de votre Home Assistant peuvent voir ces capteurs, même si la carte leur est masquée.

## Questions fréquentes

<details>
<summary><b>Certaines courbes sont vides</b></summary>

Garmin ne fournit pas le score de sommeil ni la VFC des jours passés : ces deux courbes apparaissent après quatre jours. La courbe de Body Battery de la frise dépend de l'historique de Home Assistant et se remplit au fil des heures.

</details>

<details>
<summary><b>La carte n'apparaît pas ou reste ancienne après une mise à jour</b></summary>

Redémarrez Home Assistant, puis rechargez la page. Dans l'application mobile : **Paramètres > Application compagnon > Dépannage > Réinitialiser le cache**.

</details>

<details>
<summary><b>Je n'ai pas de balance connectée</b></summary>

Saisissez votre poids dans l'application Garmin Connect : il apparaît dans le bloc **Corps** après la synchronisation.

</details>

<details>
<summary><b>Je veux ajouter une balance plus tard</b></summary>

Dans le menu de l'entrée Hygie, choisissez **Reconfigurer**.

</details>

<details>
<summary><b>Ma montre n'est pas une Garmin</b></summary>

Pas encore. Chaque marque demande un petit adaptateur dans [`sources.py`](custom_components/hygie/sources.py). Ouvrez une [demande](https://github.com/Jrmysmallstep/hygie/issues) en indiquant l'intégration que vous utilisez, sans y joindre vos données de santé.

</details>

## Avertissement

Hygie n'est pas un dispositif médical. Les mesures d'une montre et les textes d'une IA peuvent être faux. En cas de doute ou de symptôme, consultez un professionnel de santé.

## Soutenir le projet

Hygie est gratuit. Si la carte vous est utile, vous pouvez [m'offrir un café](https://buymeacoffee.com/jrmysmallstep). C'est facultatif et n'ouvre droit à aucune fonction en plus. Une étoile sur le dépôt ou un retour d'expérience aident tout autant.

## Licence

Copyright © 2026-2027 Jrmysmallstep. À partir de la version 1.4.0, Hygie est distribuée sous licence [GNU GPL 3.0](LICENSE) ou ultérieure, sans aucune garantie. Vous pouvez l'utiliser, la modifier et la partager. Si vous distribuez une version modifiée, gardez la mention de l'auteur, signalez vos changements et publiez votre code sous la même licence. Les versions jusqu'à la 1.3.1 restent sous licence MIT.

**Nom et logo :** la licence porte sur le code. Merci de donner un autre nom et un autre logo à une version modifiée, et de ne pas la présenter comme Hygie.
