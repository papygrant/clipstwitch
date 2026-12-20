# ClipsTwitch

Outil local qui transforme un clip Twitch horizontal (16:9) en vidéo verticale 1080×1920 pour
TikTok, Instagram Reels et YouTube Shorts :

- **cam collée en haut**, **bandeau épais de la chaîne** (logo Twitch + `papy_grant`) au milieu,
  **jeu jusqu'en bas** ;
- **cadre autour de la vidéo** (option à cocher) : ton cadre orange papy_grant par défaut, ou ton
  propre visuel en PNG ;
- **détection automatique de la cam** : l'outil trouve ton visage, cadre la cam en se calant sur les
  bords de l'overlay, et **découpe le clip en scènes** quand la cam change de place ;
- **texte d'intro** au début de la vidéo, qui s'efface au bout de quelques secondes (position,
  taille, durée, couleurs du texte et du fond au choix) ;
- **sous-titres automatiques** avec Whisper (sur ta carte NVIDIA), modifiables mot par mot ;
- **retouches manuelles** : déplacer les cadres de capture ou les redimensionner par n'importe lequel
  des 4 coins, couper ou supprimer une scène,
  passer une scène en « plein cadre », changer le style des sous-titres et du bandeau ;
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
   FFmpeg : tout est dedans, y compris les bibliothèques CUDA pour Whisper.
3. Lance **ClipsTwitch** depuis le menu Démarrer ou le raccourci du Bureau. Une fenêtre noire
   s'ouvre (le serveur), puis ton navigateur sur l'interface. Pour quitter, ferme la fenêtre noire.

Si Windows affiche « Windows a protégé votre ordinateur », clique sur **Informations
complémentaires → Exécuter quand même** : l'installateur n'est pas signé numériquement.

L'installateur est gros (environ 1 à 1,5 Go) à cause des bibliothèques CUDA. Tes projets, réglages
et modèles téléchargés sont rangés dans `%LOCALAPPDATA%\ClipsTwitch` et restent en place après une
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

> Pas besoin d'installer CUDA à part : les bibliothèques CUDA utilisées par Whisper
> (`nvidia-cublas-cu12`, `nvidia-cudnn-cu12`) sont installées par `pip` avec le reste, et l'outil les
> trouve tout seul.

#### Installer l'outil

1. Récupère le code : `git clone https://github.com/papygrant/clipstwitch.git`
2. Double-clique sur **`installer.bat`** (à refaire après chaque mise à jour du code).

L'installation crée un environnement Python dans `backend/.venv` et installe l'interface dans
`frontend/node_modules`. Au premier usage, l'outil télécharge aussi le petit modèle de détection de
visage (MediaPipe) et le modèle Whisper (~1,6 Go pour `large-v3-turbo`) dans `backend/models`.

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
2. **Vérifier les scènes** : la détection de la cam se lance toute seule. Sur la vidéo source, le cadre
   violet est la cam et le cadre vert le jeu. Fais glisser un cadre pour le déplacer, et n'importe
   lequel de ses 4 coins pour le redimensionner (les proportions restent bonnes automatiquement).
   - La cam change de place ? Place la vidéo au bon instant et clique **« Couper la scène ici »**
     (raccourci **S**), puis recadre la nouvelle scène.
   - Pas de cam dans une scène, ou cam plein écran ? Choisis **« Plein cadre »**.
3. **Sous-titres** : onglet *Sous-titres* → **« Générer avec Whisper »**, puis corrige les textes et
   les temps. Taille, position, couleurs et majuscules se règlent au même endroit.
4. **Intro** : coche « Texte d'intro », écris ton titre (Entrée pour aller à la ligne), puis règle
   sa durée, sa position (boutons En haut / Au milieu / En bas ou curseurs), sa taille et ses
   couleurs. « Revoir l'intro » remet la vidéo au début pour la prévisualiser.
5. **Effets** : place le curseur au bon moment, puis choisis un effet dans l'onglet *Effets* :
   zap (changement de chaîne télé), zoom (sur le jeu, la cam ou toute l'image, d'un coup ou
   progressif), tremblement, flash, fondu, filtre couleur (noir et blanc, vintage…), texte animé
   (pop, glisse, fondu), sticker (ton image), son (ton bruitage) et ralenti / accéléré (le son
   suit). Chaque effet se règle dans la liste, et se déplace en le faisant glisser sur sa piste
   de la timeline. Le bouton **« Zap d'arrivée »** ajoute un zap au tout début, et
   **« Transitions entre les scènes »** pose un fondu, un flash ou un zap à chaque changement de
   scène. Tes stickers et sons importés restent disponibles pour tous tes clips.
6. **Habillage** : nom de la chaîne, logo Twitch et couleurs du bandeau ; cadre autour de la vidéo
   (à cocher), choix du visuel ou import de ton propre PNG (centre transparent : les coins gardent
   leur forme, les bords s'étirent).
7. **Modèles** : une fois un clip bien réglé, onglet *Modèles* → donne un nom (ex. « Cam en haut à
   droite »), coche ce qu'il faut garder (cadres de capture, bandeau, cadre, intro, style des
   sous-titres) puis **« Enregistrer le modèle »**. Sur un autre clip, **« Appliquer à ce clip »**
   reprend tout d'un coup. Les cadres de capture sont pris dans la scène affichée et posés sur
   toutes les scènes du clip ; relancer la détection automatique les remplace.
8. **Export** : **« Exporter la vidéo verticale »**. La vidéo est encodée sur la carte graphique
   (NVENC) et enregistrée dans ton dossier de vidéos verticales.

Dans l'aperçu, les zones hachurées en rouge sont celles que couvre l'interface de la plateforme choisie
(boutons, description). Garde-y le moins possible d'éléments importants.

### Choisir les dossiers d'enregistrement

Page **Réglages** (en haut à droite) : colle le chemin complet de chaque dossier (dans l'Explorateur :
clic droit sur le dossier → « Copier en tant que chemin d'accès »). Par défaut :
`Vidéos\ClipsTwitch\Horizontaux` et `Vidéos\ClipsTwitch\Verticaux`. Supprimer un projet dans l'outil
ne supprime jamais tes vidéos.

### Options avancées

Crée un fichier `backend/.env` (version code source) ou `%LOCALAPPDATA%\ClipsTwitch\settings.env`
(version installée) pour changer les réglages techniques :

```ini
CLIPSTWITCH_WHISPER_MODEL=large-v3-turbo   # tiny, base, small, medium, large-v3...
CLIPSTWITCH_WHISPER_DEVICE=auto            # cuda, cpu ou auto
CLIPSTWITCH_WHISPER_LANGUAGE=fr
CLIPSTWITCH_VIDEO_ENCODER=h264_nvenc       # libx264 pour encoder sur le processeur
CLIPSTWITCH_WORKSPACE_DIR=D:\ClipsTwitch\projets
```

## 4. Dépannage

| Problème | Solution |
|---|---|
| « Serveur injoignable » | La fenêtre du serveur (noire) doit être ouverte ; lis l'erreur qu'elle affiche. |
| `ffmpeg` introuvable | Réinstalle FFmpeg (`winget install Gyan.FFmpeg`) puis ouvre un nouveau terminal. |
| Whisper lent | Il tourne sur le processeur : vérifie `nvidia-smi` et relance `installer.bat`. |
| Encodeur GPU indisponible | L'outil repasse tout seul sur le processeur (plus lent, même qualité). |
| La cam est mal cadrée | Corrige le cadre à la main : la détection n'est qu'un premier jet. |
| Lien de clip refusé | Mets yt-dlp à jour : `backend\.venv\Scripts\pip install -U yt-dlp`. |

---

## 5. Architecture (pour faire évoluer l'outil)

```
backend/                       Serveur Python (FastAPI)
  clipstwitch/
    domain/                    Le métier, sans aucune dépendance technique
      project.py               Projet, scènes, sous-titres, styles (modèles validés par Pydantic)
      layout.py                Géométrie de la vidéo verticale + zones des plateformes
      geometry.py              Rectangles normalisés (0..1), ajustement des proportions
      scene_timeline.py        Règles de la timeline (tri, pas de trou, durée minimale)
      frames.py                Cadres décoratifs (étirement « 9-slice »)
      preferences.py           Dossiers d'enregistrement
      templates.py             Modèles réutilisables : enregistrer et appliquer des réglages
      effects.py               Effets placés sur la timeline (un type par effet), ralenti/accéléré
      media.py                 Stickers et sons importés
    analysis/                  Détection automatique : visages, changements de scène, cadrage cam
    transcription/             Whisper → mots horodatés → sous-titres courts
    rendering/                 Export : graphe FFmpeg, sous-titres ASS, bandeau + cadre (overlay), encodeurs
      effects/                 Un module par famille d'effets (image, écran, texte/sticker, son, vitesse)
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
    views/                     Pages : projets, éditeur, réglages

packaging/windows/             Fabrication de l'installateur ClipsTwitch-Setup.exe
```

### Les règles qui gardent le code stable

1. **Les dépendances vont vers le domaine.** `domain/` n'importe rien d'autre ; `api/` n'appelle que
   `services/` ; seul `container.py` assemble les implémentations concrètes.
2. **Chaque outil externe est derrière une interface** (`FaceDetector`, `Transcriber`,
   `ClipDownloader`, encodeurs vidéo). On en change sans toucher au reste.
3. **Les coordonnées de recadrage sont normalisées (0..1)** : un projet fonctionne quelle que soit la
   résolution de la vidéo.
4. **L'aperçu et l'export partagent les mêmes règles** (`geometry.py` ↔ `geometry.ts`,
   `layout.py` fourni à l'interface par l'API). Si tu modifies l'une, modifie l'autre.
5. **Les types du front (`frontend/src/domain/types.ts`) reflètent les modèles du back**
   (`backend/clipstwitch/domain/`). Un champ ajouté d'un côté s'ajoute de l'autre.
6. **Toute logique a son test.** Les tests doivent passer avant chaque modification.

### Où ajouter une fonctionnalité

| Je veux… | Je modifie… |
|---|---|
| Une nouvelle mise en page (ex. cam à gauche) | Déclarer un `VerticalLayout` dans `domain/layout.py` et l'ajouter à `LAYOUT_PRESETS` |
| Un nouveau cadre fourni avec l'outil | Le PNG dans `assets/frames` + une entrée dans `BUILTIN_FRAMES` (`domain/frames.py`) |
| Ajuster les zones TikTok/Reels/Shorts | `PLATFORM_SAFE_ZONES` dans `domain/layout.py` |
| Un autre détecteur de cam | Une classe avec `detect()` dans `analysis/face_detection.py`, branchée dans `create_face_detector` |
| Un autre moteur de sous-titres | Une classe qui respecte `Transcriber`, branchée dans `container.py` |
| Un réglage de style (ex. couleur de surlignage) | Le champ dans `domain/project.py` + `types.ts`, l'utiliser dans `rendering/` et `preview/`, le contrôle dans `components/editor/` |
| Un nouvel effet | Sa classe dans `domain/effects.py` (ajoutée à `Effect`), son filtre FFmpeg dans le module de sa famille sous `rendering/effects/`, son type dans `types.ts`, sa description dans `EFFECT_CATALOG` (`domain/effects.ts`), son aperçu dans `preview/effects/` et ses réglages dans `components/editor/effects/` |
| Un réglage de plus dans les modèles | Le champ dans `LayoutTemplate` et `TemplatePart` (`domain/templates.py`), son libellé dans `TemplatePanel.vue` |
| Une nouvelle tâche longue (ex. publication sur TikTok) | Un module dédié (ex. `publishing/`) derrière une interface, une méthode `start_…` dans un service, une route dans `api/`, un `JobKind` |
| Un autre élément affiché quelques secondes (ex. texte de fin) | Un renderer d'image dans `rendering/` (comme `intro_text_renderer.py`), ajouté aux `OverlayImage` dans `render_pipeline.py` avec ses horaires |
| Un nouvel onglet dans l'éditeur | Un composant dans `components/editor/` ajouté aux `Tabs` de `views/EditorView.vue` |

### Fabriquer l'installateur Windows

Tout est dans `packaging/windows/` :

| Fichier | Rôle |
|---|---|
| `build.ps1` | Enchaîne tout : interface (`npm run build`), environnement Python, FFmpeg, PyInstaller, Inno Setup. |
| `clipstwitch.spec` | Recette PyInstaller : ce qui part dans l'application (interface, polices, cadres, FFmpeg, CUDA). |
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
