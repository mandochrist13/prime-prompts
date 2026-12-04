# Storyboard style « magazine » (référence : references/2026-11-28_JEFIE-Paris-jour2.mp4)
# Réunion des membres du Bureau Exécutif de la FEG — vendredi 4 décembre 2026.
# Sources : (fichier dans clips/, début en s[, zoom, cadrage vertical 0..1]) ; zoom > 1.16 permet de descendre le cadrage vers les personnes.

HEADER = "BUREAU EXÉCUTIF · 04.12.2026"
SIDE = "FÉDÉRATION DES ENTREPRISES DU GABON · 04.12.2026"

story = [
    dict(kind="opening", dur=4.2,
         small="RÉUNION DES MEMBRES DU", big=("BUREAU", "EXÉCUTIF"),
         serif="Fédération des Entreprises du Gabon", foot="FEG  ·  VENDREDI 4 DÉCEMBRE 2026"),

    dict(kind="chapter", dur=5.2, src=("WA0021.mp4", 0.5, 1.45, 0.62), pan=(0.25, 0.55),
         num="01", label="LE RENDEZ-VOUS", serif="Ce vendredi 4 décembre,", bold=["RÉUNION DU", "BUREAU EXÉCUTIF"], accent=1),

    dict(kind="chapter", dur=4.6, src=("WA0022.mp4", 12.0, 1.2, 0.55), pan=(0.5, 0.45),
         num="02", label="LES PRÉPARATIFS", serif="Tout est prêt pour accueillir", bold=["LES MEMBRES"]),

    dict(kind="collage", dur=5.0, num="02", label="LES PRÉPARATIFS",
         stills=[("WA0020.mp4", 4.0), ("WA0017.mp4", 2.0), ("WA0020.mp4", 15.5), ("WA0022.mp4", 26.0)],
         serif="Chaque place dressée", bold=["AVEC SOIN"]),

    dict(kind="chapter", dur=6.0, src=("WA0021.mp4", 8.0, 1.25, 0.58), pan=(0.3, 0.55),
         num="03", label="LES MEMBRES", serif="Autour de la table,", bold=["LE BUREAU EXÉCUTIF", "DE LA FEG"], accent=1),

    dict(kind="keywords", num="04", label="LES ÉCHANGES", serif="au cœur des travaux du Bureau",
         words=[("DIALOGUE", ("WA0021.mp4", 16.0, 1.3, 0.6)), ("ENGAGEMENT", ("WA0019.mp4", 15.0, 1.6, 0.74)),
                ("CONCERTATION", ("WA0021.mp4", 22.0, 1.3, 0.6)), ("ENTREPRISES", ("WA0019.mp4", 10.0, 1.6, 0.76))], per=1.7),

    dict(kind="quote", dur=6.0, src=("WA0019.mp4", 3.0),
         lines=["Bâtir ensemble", "une économie forte", "pour garantir la"], bold=["SOUVERAINETÉ", "NATIONALE"]),

    dict(kind="mosaic", dur=3.6, stills=[("WA0019.mp4", 9), ("WA0021.mp4", 2), ("WA0022.mp4", 15), ("WA0021.mp4", 12),
                                         ("WA0017.mp4", 6), ("WA0019.mp4", 17), ("WA0020.mp4", 15.5), ("WA0021.mp4", 19),
                                         ("WA0022.mp4", 21), ("WA0019.mp4", 13), ("WA0021.mp4", 26), ("WA0020.mp4", 5)]),

    dict(kind="merci", dur=4.6, num="05", label="MERCI", src=("WA0021.mp4", 24.0),
         big="Merci", bold="AUX MEMBRES DU BUREAU",
         serif=["pour leur engagement au service", "des entreprises du Gabon"]),

    dict(kind="end", dur=6.5, title="RÉUNION DU BUREAU EXÉCUTIF", serif="Vendredi 4 décembre 2026",
         tags="#FEG   #BureauExécutif   #SecteurPrivé   #Gabon",
         cta=["Pense à t'abonner,", "liker pour ne rien manquer !"]),
]
