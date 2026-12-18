from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from api.models import (
    CampagneCollecte,
    DeclarationRHS,
    Departement,
    Structure,
    UserProfile,
    ZoneSanitaire,
)

User = get_user_model()


class ZonesDifficilesEtCarteTests(TestCase):
    def setUp(self):
        self.dep = Departement.objects.create(code="atacora", nom="Atacora", population=1_000_000)
        self.zone_facile = ZoneSanitaire.objects.create(
            code="zs-nati", nom="ZS Natitingou", departement=self.dep, population=200_000
        )
        self.zone_difficile = ZoneSanitaire.objects.create(
            code="zs-tang",
            nom="ZS Tanguiéta",
            departement=self.dep,
            zone_difficile=True,
            motif_difficulte="Enclavement saisonnier",
        )
        self.campagne = CampagneCollecte.objects.create(
            code="c-2026",
            libelle="Campagne 2026",
            annee=2026,
            date_debut=date(2026, 1, 1),
            date_fin=date(2026, 12, 31),
        )
        self.hz = self._structure("hz-nati", Structure.TypeStructure.HZ, self.zone_facile, medecins=10)
        self.cs_isole = self._structure(
            "cs-isole", Structure.TypeStructure.CS, self.zone_facile, medecins=1, zone_difficile=True
        )
        self.cs_tang = self._structure("cs-tang", Structure.TypeStructure.CS, self.zone_difficile, medecins=2)
        self.clinique = self._structure("clin-nati", Structure.TypeStructure.PRIVE, self.zone_facile, medecins=4)
        self.confess = self._structure(
            "conf-tang", Structure.TypeStructure.CONFESSIONNEL, self.zone_difficile, medecins=3
        )

    def _structure(self, code, type_structure, zone, medecins, zone_difficile=False):
        structure = Structure.objects.create(
            code=code,
            nom=code.upper(),
            type_structure=type_structure,
            departement=self.dep,
            zone_sanitaire=zone,
            zone_difficile=zone_difficile,
        )
        DeclarationRHS.objects.create(
            campagne=self.campagne,
            structure=structure,
            medecins=medecins,
            effectif_total=medecins,
            statut=DeclarationRHS.Statut.VALIDE_NATIONAL,
        )
        return structure

    def test_structure_herite_du_classement_de_sa_zone(self):
        self.assertTrue(self.cs_tang.en_zone_difficile)
        self.assertTrue(self.cs_isole.en_zone_difficile)
        self.assertFalse(self.hz.en_zone_difficile)

    def test_departements_repartis_par_secteur(self):
        resp = self.client.get(reverse("public-stats-departements"))
        self.assertEqual(resp.status_code, 200)
        secteurs = resp.json()["departements"][0]["secteurs"]
        self.assertEqual(secteurs["public"]["medecins"], 13)
        self.assertEqual(secteurs["prive"]["medecins"], 4)
        self.assertEqual(secteurs["confessionnel"]["medecins"], 3)

    def test_ratio_de_zone_calcule_sur_la_population_de_la_zone(self):
        resp = self.client.get(reverse("public-stats-zones"), {"departement": "atacora"})
        zones = {z["zone"]["code"]: z for z in resp.json()["zones"]}
        # 15 médecins pour 200 000 habitants = 0,75 / 10 000
        self.assertEqual(zones["zs-nati"]["ratio_medecins"], 0.75)
        self.assertEqual(zones["zs-nati"]["zone"]["population"], 200_000)
        # Population non renseignée : pas de ratio plutôt qu'un faux 0
        self.assertIsNone(zones["zs-tang"]["ratio_medecins"])
        self.assertTrue(zones["zs-tang"]["zone"]["zone_difficile"])
        self.assertEqual(zones["zs-tang"]["zone"]["motif_difficulte"], "Enclavement saisonnier")

    def test_structures_exposent_secteur_et_zone_difficile(self):
        resp = self.client.get(reverse("public-stats-structures"))
        rows = {r["structure"]["code"]: r["structure"] for r in resp.json()["structures"]}
        self.assertEqual(rows["clin-nati"]["secteur"], "prive")
        self.assertEqual(rows["hz-nati"]["secteur"], "public")
        self.assertTrue(rows["cs-tang"]["zone_difficile"])
        self.assertEqual(rows["cs-tang"]["motif_difficulte"], "Enclavement saisonnier")
        self.assertTrue(rows["cs-isole"]["zone_difficile"])
        self.assertFalse(rows["hz-nati"]["zone_difficile"])

    def test_bilan_national_des_zones_difficiles(self):
        resp = self.client.get(reverse("public-stats-national"))
        bilan = resp.json()["zones_difficiles"]
        self.assertEqual(bilan["zones_count"], 1)
        # cs-tang + conf-tang (par leur zone) + cs-isole (classée elle-même)
        self.assertEqual(bilan["structures_count"], 3)
        self.assertEqual(bilan["medecins"], 6)

    def test_admin_peut_classer_une_zone_et_garder_ses_valeurs(self):
        admin = User.objects.create_user(username="adm", password="pwd12345")
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN, scope=UserProfile.Scope.NATIONAL)
        self.client.post(
            reverse("auth-login"),
            data={"username": "adm", "password": "pwd12345"},
            content_type="application/json",
        )
        url = reverse("admin-organization-detail", args=["zone", self.zone_facile.pk])
        resp = self.client.patch(
            url,
            data={"zone_difficile": True, "motif_difficulte": "Pistes impraticables", "population": 250_000},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.zone_facile.refresh_from_db()
        self.assertTrue(self.zone_facile.zone_difficile)
        self.assertEqual(self.zone_facile.population, 250_000)

        # Un POST de mise à jour sans ces champs ne doit pas les effacer.
        resp = self.client.post(
            reverse("admin-organization"),
            data={"kind": "zone", "code": "zs-nati", "nom": "ZS Natitingou", "departement_id": self.dep.pk},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.zone_facile.refresh_from_db()
        self.assertTrue(self.zone_facile.zone_difficile)
        self.assertEqual(self.zone_facile.population, 250_000)


class PyramideSanitaireTests(TestCase):
    def setUp(self):
        self.dep = Departement.objects.create(code="littoral", nom="Littoral", population=700_000)
        self.zone = ZoneSanitaire.objects.create(code="zs-cot", nom="ZS Cotonou", departement=self.dep)

    def test_chu_mel_au_niveau_central(self):
        from api.referentiel_benin import STRUCTURES_NATIONALES

        chu_mel = next(row for row in STRUCTURES_NATIONALES if row[0] == "chu-mel")
        self.assertEqual(Structure.NIVEAU_PAR_TYPE[chu_mel[2]], Structure.Niveau.CENTRAL)

    def test_prive_et_confessionnel_exigent_une_zone(self):
        for type_structure in (Structure.TypeStructure.PRIVE, Structure.TypeStructure.CONFESSIONNEL):
            self.assertIsNotNone(Structure.hierarchy_error(type_structure, self.dep, None))
            self.assertIsNone(Structure.hierarchy_error(type_structure, self.dep, self.zone))
        # Le niveau central et intermédiaire restent rattachés au seul département.
        self.assertIsNone(Structure.hierarchy_error(Structure.TypeStructure.CNHU, self.dep, None))
        self.assertIsNone(Structure.hierarchy_error(Structure.TypeStructure.DIRECTION, self.dep, None))

    def test_admin_refuse_une_clinique_sans_zone(self):
        admin = User.objects.create_user(username="adm2", password="pwd12345")
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN, scope=UserProfile.Scope.NATIONAL)
        self.client.post(
            reverse("auth-login"),
            data={"username": "adm2", "password": "pwd12345"},
            content_type="application/json",
        )
        payload = {"kind": "structure", "code": "clin-x", "nom": "Clinique X", "type_structure": "PRIVE",
                   "departement_id": self.dep.pk}
        resp = self.client.post(reverse("admin-organization"), data=payload, content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        payload["zone_sanitaire_id"] = self.zone.pk
        resp = self.client.post(reverse("admin-organization"), data=payload, content_type="application/json")
        self.assertEqual(resp.status_code, 201, resp.content)
