# Storyboard style « épique » (engine/epique.py) — Réunion du Bureau Exécutif de la FEG, vendredi 4 décembre 2026.
# src = (fichier dans clips/, début en s[, zoom >= 1, cadrage vertical 0..1, cadrage horizontal 0..1])
# TON : "sobre" (réunion : fondus doux, piano, souffle discret aux transitions) ou "epique" (impacts, éclairs, reflets).
# Les durées sont arrondies à la grille musicale (90 BPM : 1 temps = 0,667 s).

TON = "sobre"

story = [
    dict(kind="ouverture", dur=5.33, haut="RÉUNION DES MEMBRES DU", titre=("BUREAU", "EXÉCUTIF"),
         sous="Fédération des Entreprises du Gabon", date="VENDREDI 4 DÉCEMBRE 2026"),

    dict(kind="plan", dur=5.33, src=("WA0021.mp4", 0.5, 1.2, 0.62, 0.4),
         amorce="CE VENDREDI 4 DÉCEMBRE", titre=["RÉUNION DU", "BUREAU EXÉCUTIF"], **{"or": [1]}),

    dict(kind="plan", dur=4.0, src=("WA0022.mp4", 12.0, 1.1, 0.55),
         amorce="LES PRÉPARATIFS", titre=["TOUT EST PRÊT", "POUR LES MEMBRES"], **{"or": [1]}),

    dict(kind="triptyque", dur=5.33, images=[("WA0020.mp4", 4.0), ("WA0022.mp4", 26.0), ("WA0020.mp4", 15.5)],
         amorce="CHAQUE PLACE DRESSÉE", titre=["AVEC SOIN"], **{"or": [0]}),

    dict(kind="plan", dur=5.33, src=("WA0021.mp4", 8.0, 1.15, 0.6, 0.45),
         amorce="AUTOUR DE LA TABLE", titre=["LE BUREAU EXÉCUTIF", "DE LA FEG"], **{"or": [1]}),

    dict(kind="mots", per=2.67, legende="AU CŒUR DES TRAVAUX DU BUREAU",
         mots=[("DIALOGUE", ("WA0021.mp4", 16.0, 1.15, 0.6)), ("ENGAGEMENT", ("WA0019.mp4", 15.0, 1.35, 0.72)),
               ("CONCERTATION", ("WA0021.mp4", 22.0, 1.15, 0.6)), ("ENTREPRISES", ("WA0019.mp4", 10.0, 1.35, 0.74))]),

    dict(kind="rafale", dur=5.33, images=[("WA0019.mp4", 9), ("WA0021.mp4", 2), ("WA0022.mp4", 15), ("WA0021.mp4", 12),
                                         ("WA0019.mp4", 17), ("WA0021.mp4", 19)]),

    dict(kind="citation", dur=6.67, impact=2.67, lignes=["Bâtir ensemble", "une économie forte", "pour garantir la"],
         fort=["SOUVERAINETÉ", "NATIONALE"]),

    dict(kind="merci", dur=4.67, src=("WA0021.mp4", 24.0, 1.1, 0.55),
         grand="MERCI", fort="AUX MEMBRES DU BUREAU",
         phrase=["pour leur engagement au service", "des entreprises du Gabon"]),

    dict(kind="fin", dur=4.67, titre="RÉUNION DU BUREAU EXÉCUTIF", date="VENDREDI 4 DÉCEMBRE 2026",
         tags="#FEG   #BureauExécutif   #SecteurPrivé   #Gabon"),
]
