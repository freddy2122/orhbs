"""Référentiel officiel : 34 zones sanitaires du Ministère de la Santé et 77 communes.

Source : https://sante-gouv.com/Les-Zones-sanitaires.html
Copie figée du référentiel (api/referentiel_benin.py) au moment de la migration.

- Zones existantes : le code est conservé, seul le nom devient le nom officiel.
- 5 zones de l'ancien référentiel n'existaient pas (Toffo, Dogbo, Sèmè-Kpodji,
  Kétou, Zogbodomey) : leurs structures passent dans la zone officielle qui
  contient la commune, puis la zone est désactivée (jamais supprimée).
- 5 zones manquantes sont créées (Klouékanmè, Avrankou, Cotonou 2 et 3, 5, 6).
- Les structures de l'ancienne « ZS Cotonou » (désormais « Cotonou 1 et 4 ») et
  les hôpitaux de zone créés pour une zone fictive sont marqués « à vérifier ».
Sur une base vide (pas encore de départements), rien n'est fait : le seed
`seed_rhs_data` charge le même référentiel.
"""

from django.db import migrations

ZONES = [   ('zs-banikoara', 'ZS Banikoara', 'alibori'),
    ('zs-kandi', 'ZS Kandi-Gogounou-Ségbana', 'alibori'),
    ('zs-malanville', 'ZS Malanville-Karimama', 'alibori'),
    ('zs-natitingou', 'ZS Natitingou-Boukoumbé-Toucountouna', 'atacora'),
    ('zs-kouande', 'ZS Kouandé-Péhunco-Kérou', 'atacora'),
    ('zs-tanguieta', 'ZS Tanguiéta-Cobly-Matéri', 'atacora'),
    ('zs-abomey-calavi', 'ZS Abomey-Calavi-Sô-Ava', 'atlantique'),
    ('zs-allada', 'ZS Allada-Toffo-Zè', 'atlantique'),
    ('zs-ouidah', 'ZS Ouidah-Kpomassè-Tori-Bossito', 'atlantique'),
    ('zs-parakou', "ZS Parakou-N'Dali", 'borgou'),
    ('zs-nikki', 'ZS Nikki-Kalalé-Pèrèrè', 'borgou'),
    ('zs-tchaourou', 'ZS Tchaourou', 'borgou'),
    ('zs-bembereke', 'ZS Bembèrèkè-Sinendé', 'borgou'),
    ('zs-dassa', 'ZS Dassa-Zoumè-Glazoué', 'collines'),
    ('zs-savalou', 'ZS Savalou-Bantè', 'collines'),
    ('zs-save', 'ZS Savè-Ouèssè', 'collines'),
    ('zs-aplahoue', 'ZS Aplahoué-Djakotomey-Dogbo', 'couffo'),
    ('zs-klouekanme', 'ZS Klouékanmè-Toviklin-Lalo', 'couffo'),
    ('zs-djougou', 'ZS Djougou-Copargo-Ouaké', 'donga'),
    ('zs-bassila', 'ZS Bassila', 'donga'),
    ('zs-cotonou', 'ZS Cotonou 1 et 4', 'littoral'),
    ('zs-cotonou-2-3', 'ZS Cotonou 2 et 3', 'littoral'),
    ('zs-cotonou-5', 'ZS Cotonou 5', 'littoral'),
    ('zs-cotonou-6', 'ZS Cotonou 6', 'littoral'),
    ('zs-lokossa', 'ZS Lokossa-Athiémé', 'mono'),
    ('zs-come', 'ZS Comè-Bopa-Houéyogbé-Grand-Popo', 'mono'),
    ('zs-porto-novo', 'ZS Porto-Novo-Aguégués-Sèmè-Kpodji', 'oueme'),
    ('zs-adjohoun', 'ZS Adjohoun-Bonou-Dangbo', 'oueme'),
    ('zs-avrankou', 'ZS Avrankou-Adjarra-Akpro-Missérété', 'oueme'),
    ('zs-pobe', 'ZS Pobè-Kétou-Adja-Ouèrè', 'plateau'),
    ('zs-sakete', 'ZS Sakété-Ifangni', 'plateau'),
    ('zs-abomey', 'ZS Djidja-Abomey-Agbangnizoun', 'zou'),
    ('zs-bohicon', 'ZS Bohicon-Zakpota-Zogbodomey', 'zou'),
    ('zs-cove', 'ZS Covè-Ouinhi-Zagnanado', 'zou')]

FUSIONS = {   'zs-dogbo': 'zs-aplahoue',
    'zs-ketou': 'zs-pobe',
    'zs-seme-kpodji': 'zs-porto-novo',
    'zs-toffo': 'zs-allada',
    'zs-zogbodomey': 'zs-bohicon'}

# (code, nom, département, zones sanitaires)
COMMUNES = [   ('banikoara', 'Banikoara', 'alibori', ('zs-banikoara',)),
    ('kandi', 'Kandi', 'alibori', ('zs-kandi',)),
    ('gogounou', 'Gogounou', 'alibori', ('zs-kandi',)),
    ('segbana', 'Ségbana', 'alibori', ('zs-kandi',)),
    ('malanville', 'Malanville', 'alibori', ('zs-malanville',)),
    ('karimama', 'Karimama', 'alibori', ('zs-malanville',)),
    ('natitingou', 'Natitingou', 'atacora', ('zs-natitingou',)),
    ('boukoumbe', 'Boukoumbé', 'atacora', ('zs-natitingou',)),
    ('toucountouna', 'Toucountouna', 'atacora', ('zs-natitingou',)),
    ('kouande', 'Kouandé', 'atacora', ('zs-kouande',)),
    ('pehunco', 'Péhunco', 'atacora', ('zs-kouande',)),
    ('kerou', 'Kérou', 'atacora', ('zs-kouande',)),
    ('tanguieta', 'Tanguiéta', 'atacora', ('zs-tanguieta',)),
    ('cobly', 'Cobly', 'atacora', ('zs-tanguieta',)),
    ('materi', 'Matéri', 'atacora', ('zs-tanguieta',)),
    ('abomey-calavi', 'Abomey-Calavi', 'atlantique', ('zs-abomey-calavi',)),
    ('so-ava', 'Sô-Ava', 'atlantique', ('zs-abomey-calavi',)),
    ('allada', 'Allada', 'atlantique', ('zs-allada',)),
    ('toffo', 'Toffo', 'atlantique', ('zs-allada',)),
    ('ze', 'Zè', 'atlantique', ('zs-allada',)),
    ('ouidah', 'Ouidah', 'atlantique', ('zs-ouidah',)),
    ('kpomasse', 'Kpomassè', 'atlantique', ('zs-ouidah',)),
    ('tori-bossito', 'Tori-Bossito', 'atlantique', ('zs-ouidah',)),
    ('parakou', 'Parakou', 'borgou', ('zs-parakou',)),
    ('n-dali', "N'Dali", 'borgou', ('zs-parakou',)),
    ('nikki', 'Nikki', 'borgou', ('zs-nikki',)),
    ('kalale', 'Kalalé', 'borgou', ('zs-nikki',)),
    ('perere', 'Pèrèrè', 'borgou', ('zs-nikki',)),
    ('tchaourou', 'Tchaourou', 'borgou', ('zs-tchaourou',)),
    ('bembereke', 'Bembèrèkè', 'borgou', ('zs-bembereke',)),
    ('sinende', 'Sinendé', 'borgou', ('zs-bembereke',)),
    ('dassa-zoume', 'Dassa-Zoumè', 'collines', ('zs-dassa',)),
    ('glazoue', 'Glazoué', 'collines', ('zs-dassa',)),
    ('savalou', 'Savalou', 'collines', ('zs-savalou',)),
    ('bante', 'Bantè', 'collines', ('zs-savalou',)),
    ('save', 'Savè', 'collines', ('zs-save',)),
    ('ouesse', 'Ouèssè', 'collines', ('zs-save',)),
    ('aplahoue', 'Aplahoué', 'couffo', ('zs-aplahoue',)),
    ('djakotomey', 'Djakotomey', 'couffo', ('zs-aplahoue',)),
    ('dogbo', 'Dogbo', 'couffo', ('zs-aplahoue',)),
    ('klouekanme', 'Klouékanmè', 'couffo', ('zs-klouekanme',)),
    ('toviklin', 'Toviklin', 'couffo', ('zs-klouekanme',)),
    ('lalo', 'Lalo', 'couffo', ('zs-klouekanme',)),
    ('djougou', 'Djougou', 'donga', ('zs-djougou',)),
    ('copargo', 'Copargo', 'donga', ('zs-djougou',)),
    ('ouake', 'Ouaké', 'donga', ('zs-djougou',)),
    ('bassila', 'Bassila', 'donga', ('zs-bassila',)),
    ('cotonou', 'Cotonou', 'littoral', ('zs-cotonou', 'zs-cotonou-2-3', 'zs-cotonou-5', 'zs-cotonou-6')),
    ('lokossa', 'Lokossa', 'mono', ('zs-lokossa',)),
    ('athieme', 'Athiémé', 'mono', ('zs-lokossa',)),
    ('come', 'Comè', 'mono', ('zs-come',)),
    ('bopa', 'Bopa', 'mono', ('zs-come',)),
    ('houeyogbe', 'Houéyogbé', 'mono', ('zs-come',)),
    ('grand-popo', 'Grand-Popo', 'mono', ('zs-come',)),
    ('porto-novo', 'Porto-Novo', 'oueme', ('zs-porto-novo',)),
    ('aguegues', 'Aguégués', 'oueme', ('zs-porto-novo',)),
    ('seme-kpodji', 'Sèmè-Kpodji', 'oueme', ('zs-porto-novo',)),
    ('adjohoun', 'Adjohoun', 'oueme', ('zs-adjohoun',)),
    ('bonou', 'Bonou', 'oueme', ('zs-adjohoun',)),
    ('dangbo', 'Dangbo', 'oueme', ('zs-adjohoun',)),
    ('avrankou', 'Avrankou', 'oueme', ('zs-avrankou',)),
    ('adjarra', 'Adjarra', 'oueme', ('zs-avrankou',)),
    ('akpro-misserete', 'Akpro-Missérété', 'oueme', ('zs-avrankou',)),
    ('pobe', 'Pobè', 'plateau', ('zs-pobe',)),
    ('ketou', 'Kétou', 'plateau', ('zs-pobe',)),
    ('adja-ouere', 'Adja-Ouèrè', 'plateau', ('zs-pobe',)),
    ('sakete', 'Sakété', 'plateau', ('zs-sakete',)),
    ('ifangni', 'Ifangni', 'plateau', ('zs-sakete',)),
    ('djidja', 'Djidja', 'zou', ('zs-abomey',)),
    ('abomey', 'Abomey', 'zou', ('zs-abomey',)),
    ('agbangnizoun', 'Agbangnizoun', 'zou', ('zs-abomey',)),
    ('bohicon', 'Bohicon', 'zou', ('zs-bohicon',)),
    ('za-kpota', 'Za-Kpota', 'zou', ('zs-bohicon',)),
    ('zogbodomey', 'Zogbodomey', 'zou', ('zs-bohicon',)),
    ('cove', 'Covè', 'zou', ('zs-cove',)),
    ('ouinhi', 'Ouinhi', 'zou', ('zs-cove',)),
    ('zagnanado', 'Zagnanado', 'zou', ('zs-cove',))]

NOUVELLES_ZONES_COTONOU = ("zs-cotonou-2-3", "zs-cotonou-5", "zs-cotonou-6")


def appliquer_referentiel(apps, schema_editor):
    Departement = apps.get_model("api", "Departement")
    ZoneSanitaire = apps.get_model("api", "ZoneSanitaire")
    Commune = apps.get_model("api", "Commune")
    Structure = apps.get_model("api", "Structure")

    depts = {d.code: d for d in Departement.objects.all()}
    if not depts:
        return

    cotonou_deja_decoupe = ZoneSanitaire.objects.filter(code__in=NOUVELLES_ZONES_COTONOU).exists()

    zones = {}
    for code, nom, dept_code in ZONES:
        if dept_code not in depts:
            continue
        zones[code], _ = ZoneSanitaire.objects.update_or_create(
            code=code,
            defaults={"nom": nom, "departement": depts[dept_code], "actif": True},
        )

    for ancien_code, nouveau_code in FUSIONS.items():
        ancienne = ZoneSanitaire.objects.filter(code=ancien_code).first()
        cible = zones.get(nouveau_code)
        if not ancienne or not cible:
            continue
        if ancienne.zone_difficile and not cible.zone_difficile:
            cible.zone_difficile = True
            cible.motif_difficulte = ancienne.motif_difficulte
            cible.save(update_fields=["zone_difficile", "motif_difficulte"])
        hz_auto = "hz-" + ancien_code.removeprefix("zs-")
        for structure in Structure.objects.filter(zone_sanitaire=ancienne):
            structure.zone_sanitaire = cible
            if structure.code == hz_auto:
                structure.a_verifier = True
                structure.note_verification = (
                    f"Hôpital de zone créé pour « {ancienne.nom} », qui n'est pas une zone officielle "
                    f"(commune rattachée à « {cible.nom} ») : vérifier qu'il existe, sinon le désactiver."
                )[:255]
            structure.save()
        ancienne.actif = False
        ancienne.nom = f"{ancienne.nom} (fusionnée dans {cible.nom})"[:150]
        ancienne.save(update_fields=["actif", "nom"])

    cotonou = zones.get("zs-cotonou")
    if cotonou and not cotonou_deja_decoupe:
        Structure.objects.filter(zone_sanitaire=cotonou, a_verifier=False).update(
            a_verifier=True,
            note_verification=(
                "Cotonou compte désormais 4 zones sanitaires (1 et 4, 2 et 3, 5, 6) : "
                "confirmer la zone de cette structure."
            ),
        )

    for code, nom, dept_code, zone_codes in COMMUNES:
        if dept_code not in depts:
            continue
        commune, _ = Commune.objects.update_or_create(
            code=code,
            defaults={"nom": nom, "departement": depts[dept_code], "actif": True},
        )
        commune.zones_sanitaires.set([zones[z] for z in zone_codes if z in zones])
        # Zone d'une seule commune, ou commune unique (Cotonou) : la commune est certaine.
        zones_mono_commune = [
            zones[z] for z in zone_codes
            if z in zones and sum(1 for c in COMMUNES if z in c[3]) == 1
        ]
        if zones_mono_commune:
            Structure.objects.filter(zone_sanitaire__in=zones_mono_commune, commune__isnull=True).update(
                commune=commune
            )


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0023_communes_zones_officielles"),
    ]

    operations = [
        migrations.RunPython(appliquer_referentiel, migrations.RunPython.noop),
    ]
