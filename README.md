# Hygie

**Votre santé et votre sport en un coup d'œil dans Home Assistant.** Hygie réunit les mesures de votre montre et de votre balance, propose un niveau d'effort pour la journée et peut faire rédiger un rapport par une IA, si vous le souhaitez.

Version **0.3.0**, première version de test. Projet communautaire, sans lien avec Garmin, Withings ou Home Assistant.

## Sources

Hygie ne se connecte à aucune marque et ne demande aucun mot de passe. Elle lit les capteurs d'intégrations déjà installées :

| Source | Intégration nécessaire |
|---|---|
| Montre Garmin | [Garmin Connect](https://github.com/cyberjunky/home-assistant-garmin_connect), depuis le Marketplace |
| Balance Withings | [Withings](https://www.home-assistant.io/integrations/withings/), fournie avec Home Assistant |

Une seule des deux suffit. En cas de doublon, **Garmin est prioritaire** (pas, sommeil, pouls), car une montre se porte en continu. Withings fournit le poids, la composition corporelle, la tension, l'âge vasculaire et la vitesse d'onde de pouls.

 Pour ajouter une marque, il suffit d'écrire un adaptateur dans `sources.py`.

## Installation

1. **Paramètres > Marketplace > menu > Ajouter depuis un lien** : `https://github.com/Jrmysmallstep/hygie`, catégorie **Intégration**.
   Avec HACS (avant Home Assistant 2026.11) : **Dépôts personnalisés**.
2. Installer Hygie, puis redémarrer Home Assistant.
3. **Paramètres > Appareils et services > Ajouter une intégration > Hygie** : indiquer un prénom et choisir les comptes. Recommencer pour chaque personne.
4. Sur un tableau de bord : **Ajouter une carte > Hygie**. La carte est installée avec l'intégration, sans ressource à déclarer.

Pour ajouter une balance plus tard : menu de l'entrée Hygie, puis **Reconfigurer**.

## La carte

```yaml
type: custom:hygie-card
title: Santé
# profile: sensor.hygie_prenom_forme_du_jour   # si plusieurs personnes
# background_mode: theme                       # glass (défaut) ou theme
# show_graphs: false                          # masque la frise et les graphiques
# sections: [forme, journee, rapport, activite, coeur, sommeil, stress, entrainement, corps, seances]
```

Elle masque les mesures que votre montre ne fournit pas et reprend les couleurs du thème Hestia Weather s'il est installé. Son texte est en français pour le moment.

## Frise et graphiques

**Ma journée** montre les dernières 24 heures : sommeil, séances, récupération et stress repérés par Garmin, avec leur effet sur la Body Battery. Les blocs affichent les 7 derniers jours (pas, sommeil), les 4 dernières semaines (pouls, stress) et les minutes intensives par semaine.

À la première installation, Hygie demande à Garmin Connect les 28 derniers jours, un toutes les trois secondes. Le score de sommeil et la VFC ne sont pas fournis pour le passé : leurs courbes se remplissent jour après jour. La courbe de Body Battery dépend de l'historique de Home Assistant.

## Forme du jour

Quatre niveaux : repos, séance légère, modérée ou soutenue. Le calcul est local et sans IA. Il part de la préparation à l'entraînement (à défaut, de la Body Battery ou du score de sommeil), puis baisse le niveau en cas de séance intense récente, de récupération en cours, de mauvaise nuit, de VFC basse, de surcharge ou de reprise après dix jours sans séance. Les raisons sont affichées.

Les totaux sur 7 jours portent sur les dix dernières séances que fournit Garmin Connect.

## Analyse IA (facultative)

**Désactivée par défaut.** Rien n'est envoyé tant que l'interrupteur **Analyse IA** est éteint.

Il faut une intégration IA qui fournit une entité `ai_task` : Google, OpenAI, Anthropic, Ollama en local, etc. Dans **Configurer**, choisissez :

- le modèle ;
- les données transmises (le poids est décoché par défaut) ;
- une phrase par bloc de la carte, rédigée dans le même appel que le rapport ;
- les rapports : le matin, après une séance, le dimanche soir ;
- l'appareil qui reçoit le rapport.

Avec un service en ligne, les données cochées quittent votre domicile et suivent les conditions de ce fournisseur. Votre nom, le nom des séances, les lieux et les tracés GPS ne sont jamais envoyés.

## Avertissement

Hygie n'est pas un dispositif médical. Les mesures d'une montre et les textes d'une IA peuvent être faux. En cas de doute ou de symptôme, consultez un professionnel de santé.

## Licence

MIT
