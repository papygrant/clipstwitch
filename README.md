# ClipsTwitch

Outil local qui transforme un clip Twitch horizontal (16:9) en vidéo verticale 1080×1920 pour
TikTok, Instagram Reels et YouTube Shorts :

- **cam collée en haut**, **bandeau épais de la chaîne** (logo Twitch + `papy_grant`) au milieu,
  **jeu jusqu'en bas** ;
- **cadre autour de la vidéo** (option à cocher) : ton cadre orange papy_grant par défaut, ou ton
  propre visuel en PNG ;
- **détection automatique de la cam** : l'outil trouve ton visage, cadre la cam en se calant sur les
  bords de l'overlay, et **découpe le clip en scènes** quand la cam change de place ;
- **texte d'intro** au début de la vidéo, qui s'efface au bout de quelques secondes, et **écran de
  fin** (« Retrouve-moi en live sur twitch.tv/papy_grant ») : position, taille, durée et couleurs
  au choix ;
- **rognage** du début et de la fin du clip au dixième de seconde ;
- **captures en plus** : un autre endroit de l'image (score, chat…) placé où tu veux ;
- **son soigné** : volume égalisé pour les plateformes, musique de fond qui baisse quand tu parles ;
- **retouches manuelles** : déplacer les cadres de capture (à la souris ou aux flèches du clavier)
  ou les redimensionner librement par un coin ou un côté, les déplacer aussi sur l'aperçu vertical,
  couper ou supprimer une scène, passer une
  scène en « plein cadre », changer le style du bandeau, **annuler / rétablir** (Ctrl+Z / Ctrl+Y) ;
- **aperçu vertical en direct**, avec les zones masquées par l'interface de TikTok, Reels et Shorts ;
- **import par lien** : colle simplement le lien d'un clip Twitch ;
- **dossiers d'enregistrement au choix** pour les clips horizontaux et les vidéos verticales.

Tout tourne sur ton PC : aucune vidéo n'est envoyée sur Internet.

---

## 1. Installation (Windows)

### Le plus simple : l'installateur

1. Télécharge **`ClipsTwitch-Setup.exe`** dans la page
   [Releases](https://github.com/papygrant/clipstwitch/releases) du dépôt.
2. Double-clique dessus. Pas besoin de droits administrateur, ni d'installer Python, Node.js ou
   FFmpeg : tout est dedans.
3. Lance **ClipsTwitch** depuis le menu Démarrer ou le raccourci du Bureau. Une fenêtre noire
   s'ouvre (le serveur), puis ton navigateur sur l'interface. Pour quitter, ferme la fenêtre noire.

Si Windows affiche « Windows a protégé votre ordinateur », clique sur **Informations
complémentaires → Exécuter quand même** : l'installateur n'est pas signé numériquement.

Tes projets, réglages, modèles de mise en page, stickers et sons sont rangés dans `%LOCALAPPDATA%\ClipsTwitch` et restent en place après une
désinstallation ou une mise à jour. Pour mettre à jour, installe simplement la nouvelle version
par-dessus.

### Depuis le code source (pour développer)

#### Prérequis

| Outil | Version | Vérifier dans un terminal |
|---|---|---|
| Python | 3.12 | `py -3.12 --version` |
| Node.js | 20 ou plus (LTS) | `node --version` |
| FFmpeg (build Gyan, « full ») | 6 ou plus | `ffmpeg -version` |
| Pilote NVIDIA | récent | `nvidia-smi` |

Avec winget : `winget install Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg Git.Git`
(puis redémarrer le terminal).

#### Installer l'outil

1. Récupère le code : `git clone https://github.com/papygrant/clipstwitch.git`
2. Double-clique sur **`installer.bat`** (à refaire après chaque mise à jour du code).

L'installation crée un environnement Python dans `backend/.venv` et installe l'interface dans
`frontend/node_modules`. Au premier usage, l'outil télécharge aussi le petit modèle de détection de
visage (MediaPipe) dans `backend/models`.

## 2. Lancer l'outil

Double-clique sur **`lancer.bat`** : deux fenêtres s'ouvrent (le serveur et l'interface), puis le
navigateur sur <http://localhost:5173>. Pour arrêter, ferme les deux fenêtres.

<details>
<summary>Lancer à la main (sans les .bat)</summary>

```bat
cd backend
.venv\Scripts\python -m uvicorn clipstwitch.main:create_app --factory --port 8000

cd frontend
npm run dev
```
</details>

## 3. Utilisation

1. **Importer** : glisse une vidéo dans la page d'accueil, ou colle le lien d'un clip Twitch.
2. **Vérifier les scènes** : la détection de la cam se lance toute seule (et se relance depuis l'onglet *Scène*). Sur la vidéo source, le cadre
   violet est la cam et le cadre vert le jeu. Fais glisser un cadre pour le déplacer, et un de ses
   coins ou de ses côtés pour le redimensionner, dans la forme que tu veux. L'image n'est jamais
   déformée : si sa forme ne remplit pas sa zone de la vidéo verticale, le reste est noir, et tu
   peux la faire glisser dans sa zone directement sur l'aperçu vertical (les captures en plus
   aussi, n'importe où).
   - La cam change de place ? Place la vidéo au bon instant et clique **« Couper la scène ici »**
     (raccourci **S**), puis recadre la nouvelle scène.
   - Pas de cam dans une scène, ou cam plein écran ? Choisis **« Plein cadre »**.
   - Pour un réglage précis, clique sur un cadre puis utilise les **flèches du clavier** (1 pixel,
     ou 10 avec Maj).
   - **Début et fin du clip** (onglet *Scène*) : tape les temps au dixième de seconde, utilise les
     boutons « au curseur », ou tire les poignées blanches de la timeline. La partie grisée n'est
     pas exportée.
   - **Captures en plus** (onglet *Scène*) : **« Ajouter une capture »**, place le cadre orange sur la
     zone à montrer, puis règle sa taille, sa position et sa bordure.
   - Une erreur ? **Ctrl+Z** annule, **Ctrl+Y** rétablit (ou les flèches à côté du nom du clip).
3. **Textes** : coche « Texte d'intro » et/ou « Texte de fin », écris ton texte (Entrée pour aller
   à la ligne), puis règle sa durée, sa position (boutons En haut / Au milieu / En bas ou curseurs),
   sa taille et ses couleurs. « Revoir l'intro » et « Revoir la fin » rejouent le passage.
4. **Effets** : place le curseur au bon moment, puis choisis un effet dans l'onglet *Effets* :
   zap (changement de chaîne télé), zoom (sur le jeu, la cam ou toute l'image, d'un coup ou
   progressif), tremblement, flash, fondu (ouverture, fermeture ou passage, au noir, au blanc ou
   à la couleur de ton choix), transition de scène (fondu enchaîné ou glissement), filtre couleur
   (noir et blanc, vintage…), texte animé (pop, glisse, fondu), sticker (ton image), son (ton
   bruitage), ralenti / accéléré (le son suit), arrêt sur image (l'image se fige avec un zoom
   lent), moment dramatique (ralenti + noir et blanc + zoom) et instant replay (retour en arrière
   rapide, puis le passage rejoue au ralenti avec « REPLAY »). L'arrêt sur image, le ralenti et
   le replay allongent la vidéo. Chaque effet se règle dans la liste, et se déplace en le faisant
   glisser sur sa piste de la timeline. Les boutons **« Zap d'arrivée »**, **« Ouverture au
   noir »** et **« Fondu au noir »** posent l'effet au tout début ou à la toute fin, et
   **« Transitions entre les scènes »** pose un fondu enchaîné, un glissement, un fondu au noir
   ou au blanc, un flash ou un zap à chaque changement de scène. Tes stickers et sons importés
   restent disponibles pour tous tes clips.
5. **Son** : « Volume égalisé » met toutes tes vidéos au même niveau (−14 LUFS, celui des
   plateformes). Choisis ou importe une **musique de fond** : elle tourne en boucle, à son propre
   volume, et baisse toute seule quand tu parles.
6. **Habillage** : nom de la chaîne, logo Twitch et couleurs du bandeau ; cadre autour de la vidéo
   (à cocher), choix du visuel ou import de ton propre PNG (centre transparent : les coins gardent
   leur forme, les bords s'étirent).
7. **Modèles** : une fois un clip bien réglé, bouton **Modèles** au-dessus de l'aperçu → donne un
   nom (ex. « Cam en haut à droite »), coche ce qu'il faut garder (cadres de capture et captures en plus,
   bandeau, cadre, intro, texte de fin, son) puis **« Enregistrer le modèle »**. Sur un autre clip, **« Appliquer à ce clip »**
   reprend tout d'un coup. Les cadres de capture sont pris dans la scène affichée et posés sur
   toutes les scènes du clip ; relancer la détection automatique les remplace.
8. **Export** : bouton **Export** au-dessus de l'aperçu → **« Exporter la vidéo verticale »**. Tu
   peux fermer la fenêtre pendant l'export : l'avancement reste affiché sur le bouton. La vidéo est encodée sur la carte graphique
   (NVENC) et enregistrée dans ton dossier de vidéos verticales.

Dans l'aperçu, les zones hachurées en rouge sont celles que couvre l'interface de la plateforme choisie
(boutons, description). Garde-y le moins possible d'éléments importants.

### Choisir les dossiers d'enregistrement

Page **Dossiers import/export** (en haut à droite) : colle le chemin complet de chaque dossier (dans l'Explorateur :
clic droit sur le dossier → « Copier en tant que chemin d'accès »). Par défaut :
`Vidéos\ClipsTwitch\Horizontaux` et `Vidéos\ClipsTwitch\Verticaux`. Supprimer un projet dans l'outil
ne supprime jamais tes vidéos.

### Options avancées

Crée un fichier `backend/.env` (version code source) ou `%LOCALAPPDATA%\ClipsTwitch\settings.env`
(version installée) pour changer les réglages techniques :

```ini
CLIPSTWITCH_VIDEO_ENCODER=h264_nvenc       # libx264 pour encoder sur le processeur
CLIPSTWITCH_WORKSPACE_DIR=D:\ClipsTwitch\projets
```

## 4. Dépannage

| Problème | Solution |
|---|---|
| « Serveur injoignable » | La fenêtre du serveur (noire) doit être ouverte ; lis l'erreur qu'elle affiche. |
| `ffmpeg` introuvable | Réinstalle FFmpeg (`winget install Gyan.FFmpeg`) puis ouvre un nouveau terminal. |
| Encodeur GPU indisponible | L'outil repasse tout seul sur le processeur (plus lent, même qualité). |
| La cam est mal cadrée | Corrige le cadre à la main : la détection n'est qu'un premier jet. |
| Lien de clip refusé | Mets yt-dlp à jour : `backend\.venv\Scripts\pip install -U yt-dlp`. |

---

## 5. Architecture (pour faire évoluer l'outil)

```
backend/                       Serveur Python (FastAPI)
  clipstwitch/
    domain/                    Le métier, sans aucune dépendance technique
      project.py               Projet, scènes, captures en plus, textes, rognage, son (Pydantic)
      trim.py                  Rognage : scènes et effets coupés et décalés pour l'export
      scene_transitions.py     Sur quel changement de scène tombe chaque transition, et sa durée
      playback_timeline.py     Ordre de lecture final : ralentis, arrêts sur image, replays
      extra_captures.py        Placement d'une capture en plus sur la vidéo verticale
      layout.py                Géométrie de la vidéo verticale + zones des plateformes
      geometry.py              Rectangles normalisés (0..1), ajustement des proportions
      scene_timeline.py        Règles de la timeline (tri, pas de trou, durée minimale)
      frames.py                Cadres décoratifs (étirement « 9-slice »)
      preferences.py           Dossiers d'enregistrement
      templates.py             Modèles réutilisables : enregistrer et appliquer des réglages
      effects.py               Effets placés sur la timeline (un type par effet), effets composés
      media.py                 Stickers et sons importés
    analysis/                  Détection automatique : visages, changements de scène, cadrage cam
    rendering/                 Export : graphe FFmpeg, bandeau + cadre (overlay), encodeurs
      effects/                 Un module par famille d'effets (image, écran, transitions de scène,
                               texte/sticker, son, déroulé du temps)
    media/                     Lecture vidéo (ffprobe, OpenCV), téléchargement par lien, noms de fichiers
    storage/                   Sauvegarde des projets, des réglages et des cadres importés
    jobs/                      Tâches longues en arrière-plan avec progression
    services/                  Cas d'usage : ce que l'interface peut demander
    api/                       Routes HTTP : traduisent le HTTP en appels de services, rien de plus
    container.py               Le seul endroit où l'on choisit les implémentations concrètes
    runtime.py                 Où sont les fichiers : code source ou application installée
    desktop.py                 Point d'entrée de ClipsTwitch.exe (serveur + ouverture du navigateur)
  tests/                       Tests automatisés (pytest)

frontend/                      Interface (Vue 3 + TypeScript + PrimeVue)
  src/
    domain/                    Types (miroir du backend) et logique pure : géométrie, timeline
    api/                       Appels HTTP, un fichier par ressource
    stores/                    État partagé (Pinia) : projet édité, lecture vidéo, mises en page
    composables/               Logique réutilisable : suivi des tâches, glisser-déposer
    preview/                   Dessin de l'aperçu vertical (mêmes calculs que l'export)
    components/                Composants d'affichage, regroupés par écran
    views/                     Pages : projets, éditeur, dossiers import/export

packaging/windows/             Fabrication de l'installateur ClipsTwitch-Setup.exe
```

### Les règles qui gardent le code stable

1. **Les dépendances vont vers le domaine.** `domain/` n'importe rien d'autre ; `api/` n'appelle que
   `services/` ; seul `container.py` assemble les implémentations concrètes.
2. **Chaque outil externe est derrière une interface** (`FaceDetector`,
   `ClipDownloader`, encodeurs vidéo). On en change sans toucher au reste.
3. **Les coordonnées de recadrage sont normalisées (0..1)** : un projet fonctionne quelle que soit la
   résolution de la vidéo.
4. **L'aperçu et l'export partagent les mêmes règles** (`geometry.py` ↔ `geometry.ts`,
   `extra_captures.py` ↔ `extraCaptures.ts`, `ClipTrim.bounds` ↔ `trim.ts`, horaires des textes
   ↔ `textCards.ts`, courbes des effets ↔ `effectCurves.ts`, `scene_transitions.py` ↔
   `sceneTransitions.ts`, `playback_timeline.py` ↔ `timeEffects.ts`, `expand_effects` ↔
   `expandEffects`, `layout.py` fourni à l'interface par l'API). Si tu modifies l'une, modifie
   l'autre.
5. **L'export ne connaît que la partie gardée.** `domain/trim.py` coupe et décale scènes et effets ;
   FFmpeg lit la source à partir du début du rognage (`-ss`). Le graphe de filtres travaille donc
   toujours sur une vidéo qui commence à 0.
6. **Toute modification du projet passe par une action du store** (`stores/editorStore.ts`) :
   c'est ce qui la sauvegarde et la rend annulable (`stores/useEditHistory.ts`).
7. **Les types du front (`frontend/src/domain/types.ts`) reflètent les modèles du back**
   (`backend/clipstwitch/domain/`). Un champ ajouté d'un côté s'ajoute de l'autre.
8. **Toute logique a son test.** Les tests doivent passer avant chaque modification.

### Où ajouter une fonctionnalité

| Je veux… | Je modifie… |
|---|---|
| Une nouvelle mise en page (ex. cam à gauche) | Déclarer un `VerticalLayout` dans `domain/layout.py` et l'ajouter à `LAYOUT_PRESETS` |
| Un nouveau cadre fourni avec l'outil | Le PNG dans `assets/frames` + une entrée dans `BUILTIN_FRAMES` (`domain/frames.py`) |
| Ajuster les zones TikTok/Reels/Shorts | `PLATFORM_SAFE_ZONES` dans `domain/layout.py` |
| Un autre détecteur de cam | Une classe avec `detect()` dans `analysis/face_detection.py`, branchée dans `create_face_detector` |
| Un réglage de style (ex. contour du bandeau) | Le champ dans `domain/project.py` + `types.ts`, l'utiliser dans `rendering/` et `preview/`, le contrôle dans `components/editor/` |
| Un nouvel effet | Sa classe dans `domain/effects.py` (ajoutée à `Effect`), son filtre FFmpeg dans le module de sa famille sous `rendering/effects/`, son type dans `types.ts`, sa description dans `EFFECT_CATALOG` (`domain/effects.ts`), son aperçu dans `preview/effects/` et ses réglages dans `components/editor/effects/` (enregistrés dans `SETTINGS_BY_KIND` d'`EffectEditor.vue`) |
| Un effet fait d'autres effets (comme le moment dramatique) | Sa classe dans `domain/effects.py`, puis ses effets de base dans `expand_effects` et `expandEffects` : le reste de l'export et de l'aperçu n'a rien à savoir |
| Un effet qui change le déroulé du temps (comme le replay) | Son segment dans `domain/playback_timeline.py`, ses filtres dans `rendering/effects/playback_timeline.py`, et sa lecture dans l'aperçu dans `composables/useTimeEffectsPlayback.ts` |
| Un nouveau style de transition de scène | Une valeur de `TransitionStyle` (Python et `types.ts`), son nom `xfade` dans `XFADE_TRANSITIONS` et son dessin dans `drawSceneTransition` (`preview/verticalFrameRenderer.ts`) |
| Un réglage de plus dans les modèles | Le champ dans `LayoutTemplate` et `TemplatePart` (`domain/templates.py`), son libellé dans `TemplatePanel.vue` |
| Une nouvelle tâche longue (ex. publication sur TikTok) | Un module dédié (ex. `publishing/`) derrière une interface, une méthode `start_…` dans un service, une route dans `api/`, un `JobKind` |
| Un autre texte affiché quelques secondes | Une classe qui hérite de `TextCard` (`domain/project.py`), dessinée par `TextCardRenderer`, ajoutée aux `OverlayImage` dans `render_pipeline.py` avec ses horaires, et son horaire d'aperçu dans `domain/textCards.ts` |
| Un nouveau réglage du son | Le champ dans `AudioSettings` (`domain/project.py`) et `types.ts`, son filtre dans `rendering/effects/audio_effects.py`, le contrôle dans `AudioPanel.vue` |
| Un nouvel onglet dans l'éditeur | Un composant dans `components/editor/` ajouté aux `Tabs` de `views/EditorView.vue` |
| Un nouveau bouton d'action de l'éditeur (comme Modèles ou Export) | Un `Button` dans `editor-header` de `views/EditorView.vue`, qui ouvre son panneau dans une `Dialog` |

### Fabriquer l'installateur Windows

Tout est dans `packaging/windows/` :

| Fichier | Rôle |
|---|---|
| `build.ps1` | Enchaîne tout : interface (`npm run build`), environnement Python, FFmpeg, PyInstaller, Inno Setup. |
| `clipstwitch.spec` | Recette PyInstaller : ce qui part dans l'application (interface, polices, cadres, FFmpeg). |
| `installer.iss` | Recette Inno Setup : raccourcis, dossier d'installation, désinstallation. |

GitHub le construit sur une machine Windows (`.github/workflows/windows-installer.yml`) :
pousser un tag `v0.2.0` publie `ClipsTwitch-Setup.exe` dans les Releases ; une PR qui touche
l'empaquetage le garde comme artefact téléchargeable.

En mode application, `ClipsTwitch.exe` lance `clipstwitch/desktop.py` : le serveur sert aussi
l'interface déjà construite (`api/frontend.py`), puis le navigateur s'ouvre. Les chemins (dossier de
l'application ou code source) sont décidés à un seul endroit : `clipstwitch/runtime.py`.

### Lancer les tests

```bat
cd backend
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m pytest

cd frontend
npm test
npm run typecheck
```

## Licences

- Police [Inter](https://github.com/rsms/inter) (SIL Open Font License, voir
  `backend/assets/fonts/Inter-OFL.txt`), proche de la police de l'interface Twitch. La police de
  marque de Twitch (Roobert) n'est pas libre.
- Twitch et son logo sont des marques de Twitch Interactive, Inc. : le logo sert ici uniquement à
  signaler ta propre chaîne.
- FFmpeg (build [BtbN](https://github.com/BtbN/FFmpeg-Builds), licence GPL) est livré tel quel
  dans l'installateur, avec sa licence.
- PrimeVue est utilisé en version 4 (licence MIT). La version 5 demande une clé de licence.
