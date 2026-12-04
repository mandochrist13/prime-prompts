# Instructions pour Claude — fabrique de vidéos FEG

L'utilisateur (Fédération des Entreprises du Gabon) dépose dans `videos/<dossier>/` un `texte.md` (texte de publication) et des photos, parfois un enregistrement de sa voix. Ton travail : produire la vidéo verticale complète et la lui envoyer. Réponds en français.

## Mise en place (une fois par session)

```bash
cd feg-videos
pip install -r requirements.txt     # kokoro-onnx, librosa, soundfile, pillow, numpy
```
- `ffmpeg` doit être présent. Les modèles Kokoro (voix de référence pour l'alignement, ~350 Mo) se téléchargent tout seuls depuis GitHub au premier lancement dans `~/.cache/feg-videos`.
- Clé Gemini : injectée par le proxy de l'environnement (secret réseau pour `generativelanguage.googleapis.com`) ou variable `GEMINI_API_KEY`. Si l'API répond 403 sans clé, demande à l'utilisateur de l'ajouter dans les réglages de l'environnement (ne jamais la demander dans le chat).

## Étapes pour une nouvelle vidéo

1. **Préparer le dossier** : photos dans `videos/<dossier>/photos/` (renomme-les `1.jpg`, `2.jpg`… si besoin). Regarde chaque photo pour choisir les cadrages.
2. **Écrire `videos/<dossier>/story.py`** en partant de `videos/_modele/story.py` et de l'exemple `videos/2026-11-05_rencontre-FEG-AFD/story.py`. Règles :
   - Reprendre **tout** le texte de la publication, dans l'ordre, sans rien inventer.
   - Alterner plans photo (`kind="photo"`) et cartons typographiques (`kind="card"`) ; 1 titre au début, l'écran de fin standard à la fin (ne pas modifier sa phrase).
   - Sous-titres photo : fragments de 3 à 8 mots ; `(affiché, prononcé)` : dans le prononcé, **nombres et dates en toutes lettres**, « FEG » s'écrit **« Fègue »**, sigles épelés autrement selon l'usage (ex. AFD → « A F D » si on ne dit pas le nom complet).
   - Cartons : 2 à 6 lignes, mots-clés en `"script"` (rendus en Anton majuscules) avec `BRONZE` sur fond foncé, `BRONZE_FONCE` ou `VERT_LOGO` sur fond `CREME`.
   - Varier les fonds de cartons (`VERT`, `VERT_VIF`, `FORET`, `NOIR_VERT`, `CREME`) et les photos/cadrages (`pan`, `cy`) ; réutiliser une même photo avec un cadrage différent est normal.
   - Visé : 50 à 70 s.
3. **Aperçu rapide** (sans voix Gemini, avec la voix de référence) si tu veux vérifier la mise en page : générer une narration puis `--apercu`, et regarder `build/preview_<tag>.jpg`.
4. **Fabriquer** (une commande par voix) :
   ```bash
   python3 engine/make_video.py videos/<dossier> --voix Achird --tag masculine      # voix masculine validée
   python3 engine/make_video.py videos/<dossier> --voix Sulafat --tag feminine      # voix féminine validée
   python3 engine/make_video.py videos/<dossier> --enregistrement videos/<dossier>/voix.m4a --tag ma-voix
   python3 engine/make_video.py videos/<dossier> --sans-voix --tag sans-voix           # musique seule, textes au rythme de lecture
   ```
   Par défaut : modèle `gemini-3.8-flash-tts`, accent gabonais (`--accent gabon`). Si quota épuisé (429), essayer `--modele gemini-3.8-flash-lite-tts` puis `gemini-3.1-flash-tts-preview`. `gemini-2.5-pro-preview-tts` n'a pas de quota gratuit.
5. **Contrôle obligatoire** : le script imprime une transcription (`build/transcription_<tag>.txt`). La comparer au texte : les modèles TTS **inventent parfois une phrase** (déjà vu : « Et surtout, n'oubliez pas de vous abonner ! » au milieu). Si c'est le cas :
   ```python
   import sys; sys.path.insert(0, "engine"); import voice
   voice.cut("videos/<d>/build/narration_<tag>.wav", debut_s, fin_s, "videos/<d>/build/narration_<tag>_ok.wav")
   ```
   (couper dans les silences qui encadrent la phrase), puis relancer avec `--narration .../narration_<tag>_ok.wav`.
   Vérifier aussi le rapport d'alignement : une ligne `<-- À VÉRIFIER` signale un fragment anormalement long ou court.
6. **Vérifier visuellement** : extraire quelques images (`ffmpeg -ss T -i sortie/x.mp4 -frames:v 1 f.jpg`) ou une planche, puis envoyer la/les vidéo(s) de `videos/<dossier>/sortie/` à l'utilisateur. Ne pas versionner `build/` ni `sortie/`.
7. Proposer de committer `story.py` (et les photos/texte si ajoutés localement) sur la branche de travail.

## Vidéos de référence
Le dossier `references/` contient des vidéos modèles fournies par l'utilisateur, avec une fiche d'analyse détaillée (`references/README.md`) et des planches d'images. **La lire avant toute nouvelle vidéo** et quand l'utilisateur cite une référence :
- `references/2026-11-28_JEFIE-Paris-jour2.mp4` : style « magazine éditorial » (blanc/crème, vert, bronze ; en-tête logo + barre de progression segmentée ; chapitres numérotés ; serif italique + gras majuscules ; collage polaroïd ; mots-clés géants ; citation ; mosaïque ; « Merci » ; carte de fin avec hashtags). Musique seule, sans voix.

## Style « épique / sobre » (implémenté : `engine/epique.py`) — style par défaut pour les événements / réunions
Demandé par l'utilisateur pour remplacer le style magazine : couleurs FEG, **aucune « signature IA »**, original, musique épique, qui donne envie de regarder et informe.
```bash
python3 engine/epique.py videos/<dossier> --apercu   # planche build/preview_epique.jpg
python3 engine/epique.py videos/<dossier>            # vidéo sortie/<dossier>_epique.mp4 (musique seule)
```
Storyboard : `videos/<dossier>/story_epique.py` (exemple : `videos/2026-12-04_bureau-executif/`). Scènes : `ouverture`, `plan` (clip + amorce + titre), `triptyque` (3 images qui glissent), `mots` (mots géants, un par impact), `rafale` (images fixes sur le temps), `citation` (slogan, chute en or sur un impact), `portrait` (plan large où l'on voit tout le monde, puis resserrage qui **suit** une personne avec une lumière douce : `piste=[(t, x, y)...]` relevée image par image), `merci`, `fin` (logo, titre, date, hashtags ; pas d'appel « abonne-toi »).
- Interdits (demande de l'utilisateur) : barres de progression, longs traits/filets, tirets décoratifs « 01 — », orange/bronze, duo Playfair italique + Montserrat, machine à écrire avec curseur.
- Couleurs relevées dans le logo : vert profond `(10,58,33)` / nuit `(5,22,14)` et or olive `(214,210,150)`. Titres **Cinzel** (capitales qui se resserrent + reflet lumineux), infos **Barlow Condensed**. Logo blanc en haut à gauche.
- Clips horizontaux : bandeau net 720×540 sur fond du même plan flouté et teinté vert ; `src=(fichier, début, zoom, cy, cx)`, zoom 1.0–1.35. Jamais d'image étirée.
- **Ton** (`TON` dans `story_epique.py`) : `"sobre"` par défaut — **à utiliser pour les réunions** (l'utilisateur a trouvé la version épique trop forte pour « une simple réunion » et n'a pas aimé le son d'impact aux transitions) : fondus doux, pas d'éclair ni de reflet ni de particules, musique `engine/music_sobre.py` (piano en arpèges, nappe, basse ronde, pulsation légère, **souffle discret** aux coupes). `"epique"` seulement pour un grand événement et si l'utilisateur le demande : `engine/music_epique.py` (taikos, cordes, cuivres, impacts + éclair doré).
- **Musique** (`MUSIQUE` dans `story_epique.py`) : `"dynamique"` par défaut (`engine/music_dynamique.py`, sol majeur, 112 BPM, basse pulsée, cordes staccato, batterie, toms modérés sur le slogan : « active, épique mais pas trop », validée après que le piano `"sobre"` a été jugé trop endormant/triste). Transitions : souffle discret, jamais d'impact.
- Les durées sont arrondies aux temps du tempo pour que les coupes tombent en mesure.
- Ordre type d'une réunion : ouverture, plans, triptyque, mots, rafale, **portrait du Président, puis slogan**, fin.

## Style « magazine » (implémenté : `engine/magazine.py`, ancien style, remplacé par « épique »)
Pour les comptes rendus d'événements / réunions, quand l'utilisateur demande « comme la vidéo JEFIE » ou « style magazine ». Fonctionne avec des **clips vidéo** (`clips/`) et/ou des photos.
```bash
python3 engine/magazine.py videos/<dossier> --apercu   # planche build/preview_magazine.jpg
python3 engine/magazine.py videos/<dossier>            # vidéo sortie/<dossier>_magazine.mp4 (musique seule)
```
Storyboard : `videos/<dossier>/story_magazine.py` (exemple complet : `videos/2026-12-04_bureau-executif/`). Scènes : `opening`, `chapter`, `collage`, `keywords`, `quote`, `mosaic`, `merci`, `end` (carte de fin sobre : logo, titre, date, hashtags — **pas** d'appel « abonne-toi » ni d'icônes dans ce style, retiré à la demande de l'utilisateur).
- **Format** : ne jamais étirer une image. Les clips horizontaux sont montrés automatiquement en **bandeau 720×720** sous l'en-tête (texte sur crème en dessous ; pour `keywords`, fond vert très sombre et mot géant sous le bandeau) ; les clips verticaux restent plein cadre. `src=(fichier, début, zoom, cy)` : zoom 1.3–1.6 et cy 0.6–0.76 pour descendre sur les personnes (60 % du zoom est appliqué en bandeau). Vérifier l'aperçu.
- **Le Président de la FEG doit toujours être bien vu et mis en avant** quand il est présent (scène `portrait`), sans cacher les autres participants, **subtilement, sans le nommer ni l'annoncer par un texte** : seulement par le cadrage (plan large puis zoom qui le suit, image plus grande). Pas de scène « Merci » pour les réunions (retirée à la demande de l'utilisateur).
- Ne rien inventer : sans ordre du jour fourni, rester sur des formulations neutres et proposer à l'utilisateur de préciser les points abordés et les noms des intervenants.
- Slogan FEG utilisable pour la citation : « Bâtir ensemble une économie forte pour garantir la souveraineté nationale » (visible sur les kakémonos FEG).

## Choix validés par l'utilisateur (à respecter)
- Couleurs FEG : celles du logo, vert profond + or olive (pas d'orange, pas de bleu, pas de rouge). Pas de « signature IA » (barres, longs traits, tirets décoratifs, typographies convenues). Logo **toujours en haut à gauche**.
- Montage dynamique (transitions rapides, zooms, musique 126 BPM), pas « endormant ».
- Voix naturelles qui respirent, ton conversationnel, **accent d'Afrique centrale (gabonais)**. Voix retenues : Achird (masculine), Sulafat (féminine).
- « FEG » se prononce « Fègue ».
- Fin : « La Fègue, le secteur privé en action. Pense à t'abonner et à liker, pour ne rien manquer ! » — icône cloche dès « Pense à », puis cœur sur « liker », une seule icône à la fois (pas de bandeau défilant).
- Toujours livrer deux versions (voix masculine et féminine) sauf demande contraire.
