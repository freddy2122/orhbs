"""Référentiel territorial officiel : 12 départements, 34 zones sanitaires, structures types."""

from api.models import Structure

# Populations départementales (projections INSAE / PNDS, arrondies)
DEPARTEMENTS = [
    ("alibori", "Alibori", 968_000),
    ("atacora", "Atacora", 969_000),
    ("atlantique", "Atlantique", 1_364_000),
    ("borgou", "Borgou", 1_155_000),
    ("collines", "Collines", 717_000),
    ("couffo", "Couffo", 741_000),
    ("donga", "Donga", 543_000),
    ("littoral", "Littoral", 678_000),
    ("mono", "Mono", 495_000),
    ("oueme", "Ouémé", 1_122_000),
    ("plateau", "Plateau", 624_000),
    ("zou", "Zou", 851_000),
]

# 34 zones sanitaires officielles et leurs communes (77 communes au total).
# Source : Ministère de la Santé, https://sante-gouv.com/Les-Zones-sanitaires.html
# Le nom d'une zone liste ses communes ; la commune de Cotonou est partagée
# entre les 4 zones du Littoral. Les codes des zones déjà existantes sont
# conservés (seul le nom change) pour ne casser aucun rattachement.
# Format : (code, nom, département, communes, nom de l'hôpital de zone ou None)
ZONES_OFFICIELLES = [
    ("zs-banikoara", "ZS Banikoara", "alibori", ("Banikoara",), "HZ Banikoara"),
    ("zs-kandi", "ZS Kandi-Gogounou-Ségbana", "alibori", ("Kandi", "Gogounou", "Ségbana"), "HZ Kandi"),
    ("zs-malanville", "ZS Malanville-Karimama", "alibori", ("Malanville", "Karimama"), "HZ Malanville"),
    ("zs-natitingou", "ZS Natitingou-Boukoumbé-Toucountouna", "atacora",
     ("Natitingou", "Boukoumbé", "Toucountouna"), "HZ Natitingou"),
    ("zs-kouande", "ZS Kouandé-Péhunco-Kérou", "atacora", ("Kouandé", "Péhunco", "Kérou"), "HZ Kouandé"),
    ("zs-tanguieta", "ZS Tanguiéta-Cobly-Matéri", "atacora", ("Tanguiéta", "Cobly", "Matéri"), "HZ Tanguiéta"),
    ("zs-abomey-calavi", "ZS Abomey-Calavi-Sô-Ava", "atlantique", ("Abomey-Calavi", "Sô-Ava"), "HZ Abomey-Calavi"),
    ("zs-allada", "ZS Allada-Toffo-Zè", "atlantique", ("Allada", "Toffo", "Zè"), "HZ Allada"),
    ("zs-ouidah", "ZS Ouidah-Kpomassè-Tori-Bossito", "atlantique",
     ("Ouidah", "Kpomassè", "Tori-Bossito"), "HZ Ouidah"),
    ("zs-parakou", "ZS Parakou-N'Dali", "borgou", ("Parakou", "N'Dali"), "HZ Parakou"),
    ("zs-nikki", "ZS Nikki-Kalalé-Pèrèrè", "borgou", ("Nikki", "Kalalé", "Pèrèrè"), "HZ Nikki"),
    ("zs-tchaourou", "ZS Tchaourou", "borgou", ("Tchaourou",), "HZ Tchaourou"),
    ("zs-bembereke", "ZS Bembèrèkè-Sinendé", "borgou", ("Bembèrèkè", "Sinendé"), "HZ Bembèrèkè"),
    ("zs-dassa", "ZS Dassa-Zoumè-Glazoué", "collines", ("Dassa-Zoumè", "Glazoué"), "HZ Dassa-Zoumè"),
    ("zs-savalou", "ZS Savalou-Bantè", "collines", ("Savalou", "Bantè"), "HZ Savalou"),
    ("zs-save", "ZS Savè-Ouèssè", "collines", ("Savè", "Ouèssè"), "HZ Savè"),
    ("zs-aplahoue", "ZS Aplahoué-Djakotomey-Dogbo", "couffo", ("Aplahoué", "Djakotomey", "Dogbo"), "HZ Aplahoué"),
    ("zs-klouekanme", "ZS Klouékanmè-Toviklin-Lalo", "couffo", ("Klouékanmè", "Toviklin", "Lalo"), None),
    ("zs-djougou", "ZS Djougou-Copargo-Ouaké", "donga", ("Djougou", "Copargo", "Ouaké"), "HZ Djougou"),
    ("zs-bassila", "ZS Bassila", "donga", ("Bassila",), "HZ Bassila"),
    ("zs-cotonou", "ZS Cotonou 1 et 4", "littoral", ("Cotonou",), "HZ Cotonou"),
    ("zs-cotonou-2-3", "ZS Cotonou 2 et 3", "littoral", ("Cotonou",), None),
    ("zs-cotonou-5", "ZS Cotonou 5", "littoral", ("Cotonou",), None),
    ("zs-cotonou-6", "ZS Cotonou 6", "littoral", ("Cotonou",), None),
    ("zs-lokossa", "ZS Lokossa-Athiémé", "mono", ("Lokossa", "Athiémé"), "HZ Lokossa"),
    ("zs-come", "ZS Comè-Bopa-Houéyogbé-Grand-Popo", "mono", ("Comè", "Bopa", "Houéyogbé", "Grand-Popo"), "HZ Comè"),
    ("zs-porto-novo", "ZS Porto-Novo-Aguégués-Sèmè-Kpodji", "oueme",
     ("Porto-Novo", "Aguégués", "Sèmè-Kpodji"), "HZ Porto-Novo"),
    ("zs-adjohoun", "ZS Adjohoun-Bonou-Dangbo", "oueme", ("Adjohoun", "Bonou", "Dangbo"), "HZ Adjohoun"),
    ("zs-avrankou", "ZS Avrankou-Adjarra-Akpro-Missérété", "oueme", ("Avrankou", "Adjarra", "Akpro-Missérété"), None),
    ("zs-pobe", "ZS Pobè-Kétou-Adja-Ouèrè", "plateau", ("Pobè", "Kétou", "Adja-Ouèrè"), "HZ Pobè"),
    ("zs-sakete", "ZS Sakété-Ifangni", "plateau", ("Sakété", "Ifangni"), "HZ Sakété"),
    ("zs-abomey", "ZS Djidja-Abomey-Agbangnizoun", "zou", ("Djidja", "Abomey", "Agbangnizoun"), "HZ Abomey"),
    ("zs-bohicon", "ZS Bohicon-Zakpota-Zogbodomey", "zou", ("Bohicon", "Za-Kpota", "Zogbodomey"), "HZ Bohicon"),
    ("zs-cove", "ZS Covè-Ouinhi-Zagnanado", "zou", ("Covè", "Ouinhi", "Zagnanado"), "HZ Covè"),
]

ZONES_SANITAIRES = [(code, nom, dept) for code, nom, dept, _, _ in ZONES_OFFICIELLES]

# Zones de l'ancien référentiel qui n'existent pas : chacune est une commune
# d'une zone officielle, dans laquelle ses structures sont reversées.
ZONES_FUSIONNEES = {
    "zs-toffo": "zs-allada",
    "zs-dogbo": "zs-aplahoue",
    "zs-seme-kpodji": "zs-porto-novo",
    "zs-ketou": "zs-pobe",
    "zs-zogbodomey": "zs-bohicon",
}


def commune_code(nom: str) -> str:
    from django.utils.text import slugify

    return slugify(nom.replace("'", "-"))


def communes_officielles():
    """[(code, nom, département, [codes des zones])] : 77 communes."""
    communes = {}
    for zone_code, _, dept_code, noms, _ in ZONES_OFFICIELLES:
        for nom in noms:
            code = commune_code(nom)
            entry = communes.setdefault(code, [code, nom, dept_code, []])
            entry[3].append(zone_code)
    return [tuple(entry) for entry in communes.values()]


STRUCTURES_NATIONALES = [
    ("cnhu-hkm", "CNHU Hubert Koutoukou Maga", Structure.TypeStructure.CNHU, "littoral", "zs-cotonou"),
    # CHU de la Mère et de l'Enfant Lagune : hôpital national de référence (niveau central)
    ("chu-mel", "CHU-MEL Cotonou", Structure.TypeStructure.CNHU, "littoral", "zs-cotonou"),
    ("chu-parakou", "CHUD Borgou-Alibori", Structure.TypeStructure.CHU, "borgou", "zs-parakou"),
    ("chu-porto-novo", "CHUD Ouémé-Plateau", Structure.TypeStructure.CHU, "oueme", "zs-porto-novo"),
    ("chu-natitingou", "CHUD Atacora-Donga", Structure.TypeStructure.CHU, "atacora", "zs-natitingou"),
    ("chu-abomey", "CHUD Zou-Collines", Structure.TypeStructure.CHU, "zou", "zs-abomey"),
]

def structures_operationnelles():
    """1 hôpital de zone par ZS officielle, 1 DDS par département.

    Les CS, CSCOM et établissements privés sont saisis par l'administrateur.
    """
    rows = []
    for zone_code, _, dept_code, _, hz_nom in ZONES_OFFICIELLES:
        if not hz_nom:  # hôpital de zone non référencé : saisi par l'administrateur
            continue
        slug = zone_code.replace("zs-", "")
        rows.append((f"hz-{slug}", hz_nom, Structure.TypeStructure.HZ, dept_code, zone_code))
    for dept_code, dept_nom, _ in DEPARTEMENTS:
        rows.append(
            (
                f"dds-{dept_code}",
                f"DDS {dept_nom}",
                Structure.TypeStructure.DIRECTION,
                dept_code,
                None,
            )
        )
    return rows
