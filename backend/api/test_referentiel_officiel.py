import importlib
from collections import Counter

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from api.models import Commune, Departement, Structure, UserProfile, ZoneSanitaire
from api.referentiel_benin import (
    DEPARTEMENTS,
    ZONES_FUSIONNEES,
    ZONES_OFFICIELLES,
    communes_officielles,
)

migration_0024 = importlib.import_module("api.migrations.0024_referentiel_zones_officielles")
User = get_user_model()

# Découpage administratif officiel : 77 communes réparties dans les 12 départements.
COMMUNES_PAR_DEPARTEMENT = {
    "alibori": 6, "atacora": 9, "atlantique": 8, "borgou": 8, "collines": 6, "couffo": 6,
    "donga": 4, "littoral": 1, "mono": 6, "oueme": 9, "plateau": 5, "zou": 9,
}


class ReferentielOfficielTests(TestCase):
    def test_34_zones_et_77_communes(self):
        self.assertEqual(len(ZONES_OFFICIELLES), 34)
        self.assertEqual(len({z[0] for z in ZONES_OFFICIELLES}), 34)
        communes = communes_officielles()
        self.assertEqual(len(communes), 77)
        self.assertEqual(dict(Counter(c[2] for c in communes)), COMMUNES_PAR_DEPARTEMENT)
        # Chaque commune appartient à une seule zone, sauf Cotonou (4 zones du Littoral).
        multi = {c[0]: len(c[3]) for c in communes if len(c[3]) > 1}
        self.assertEqual(multi, {"cotonou": 4})

    def test_migration_identique_au_referentiel(self):
        self.assertEqual(
            migration_0024.ZONES, [(c, n, d) for c, n, d, _, _ in ZONES_OFFICIELLES]
        )
        self.assertEqual(
            migration_0024.COMMUNES, [(c, n, d, tuple(z)) for c, n, d, z in communes_officielles()]
        )
        self.assertEqual(migration_0024.FUSIONS, ZONES_FUSIONNEES)


class MigrationZonesOfficiellesTests(TestCase):
    """Rejoue la migration de données sur une base dans l'état de l'ancien référentiel."""

    def setUp(self):
        self.depts = {
            code: Departement.objects.create(code=code, nom=nom, population=pop)
            for code, nom, pop in DEPARTEMENTS
        }
        self.toffo = ZoneSanitaire.objects.create(
            code="zs-toffo", nom="ZS Toffo", departement=self.depts["atlantique"],
            zone_difficile=True, motif_difficulte="Enclavement",
        )
        self.allada = ZoneSanitaire.objects.create(
            code="zs-allada", nom="ZS Allada", departement=self.depts["atlantique"]
        )
        self.cotonou = ZoneSanitaire.objects.create(
            code="zs-cotonou", nom="ZS Cotonou", departement=self.depts["littoral"]
        )
        self.hz_toffo = Structure.objects.create(
            code="hz-toffo", nom="HZ Toffo", type_structure="HZ",
            departement=self.depts["atlantique"], zone_sanitaire=self.toffo,
        )
        self.cs_toffo = Structure.objects.create(
            code="cs-toffo", nom="CS Toffo", type_structure="CS",
            departement=self.depts["atlantique"], zone_sanitaire=self.toffo,
        )
        self.clinique = Structure.objects.create(
            code="clinique-x", nom="Clinique X", type_structure="PRIVE",
            departement=self.depts["littoral"], zone_sanitaire=self.cotonou,
        )

    def _migrer(self):
        migration_0024.appliquer_referentiel(django_apps, None)
        for obj in (self.toffo, self.allada, self.cotonou, self.hz_toffo, self.cs_toffo, self.clinique):
            obj.refresh_from_db()

    def test_renomme_cree_et_fusionne_sans_perte(self):
        self._migrer()
        self.assertEqual(ZoneSanitaire.objects.filter(actif=True).count(), 34)
        self.assertEqual(self.allada.nom, "ZS Allada-Toffo-Zè")
        # Zone fictive : structures reversées, zone désactivée (pas supprimée), classement conservé.
        self.assertFalse(self.toffo.actif)
        self.assertEqual(self.cs_toffo.zone_sanitaire, self.allada)
        self.assertFalse(self.cs_toffo.a_verifier)
        self.assertEqual(self.hz_toffo.zone_sanitaire, self.allada)
        self.assertTrue(self.hz_toffo.a_verifier)
        self.assertTrue(self.allada.zone_difficile)

    def test_cotonou_decoupe_et_structures_a_verifier(self):
        self._migrer()
        self.assertEqual(self.cotonou.nom, "ZS Cotonou 1 et 4")
        self.assertEqual(ZoneSanitaire.objects.filter(departement__code="littoral", actif=True).count(), 4)
        self.assertTrue(self.clinique.a_verifier)
        self.assertEqual(self.clinique.commune.code, "cotonou")
        self.assertEqual(Commune.objects.get(code="cotonou").zones_sanitaires.count(), 4)
        self.assertEqual(Commune.objects.count(), 77)

    def test_rejouer_ne_change_rien(self):
        self._migrer()
        self.clinique.a_verifier = False
        self.clinique.save()
        self._migrer()
        self.assertFalse(self.clinique.a_verifier)
        self.assertEqual(Commune.objects.count(), 77)
        self.assertEqual(ZoneSanitaire.objects.filter(actif=True).count(), 34)

    def test_base_vide_ignoree(self):
        Structure.objects.all().delete()
        ZoneSanitaire.objects.all().delete()
        Departement.objects.all().delete()
        migration_0024.appliquer_referentiel(django_apps, None)
        self.assertEqual(ZoneSanitaire.objects.count(), 0)


class CommuneDeStructureTests(TestCase):
    def setUp(self):
        self.dep = Departement.objects.create(code="couffo", nom="Couffo", population=1)
        self.aplahoue = ZoneSanitaire.objects.create(code="zs-aplahoue", nom="ZS A", departement=self.dep)
        self.klouekanme = ZoneSanitaire.objects.create(code="zs-klouekanme", nom="ZS K", departement=self.dep)
        self.dogbo = Commune.objects.create(code="dogbo", nom="Dogbo", departement=self.dep)
        self.dogbo.zones_sanitaires.set([self.aplahoue])
        admin = User.objects.create_user(username="adm3", password="pwd12345")
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN, scope=UserProfile.Scope.NATIONAL)
        self.client.post(
            reverse("auth-login"),
            data={"username": "adm3", "password": "pwd12345"},
            content_type="application/json",
        )

    def test_commune_hors_zone_refusee(self):
        payload = {
            "kind": "structure", "code": "cs-dogbo", "nom": "CS Dogbo", "type_structure": "CS",
            "departement_id": self.dep.pk, "zone_sanitaire_id": self.klouekanme.pk, "commune_id": self.dogbo.pk,
        }
        resp = self.client.post(reverse("admin-organization"), data=payload, content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        payload["zone_sanitaire_id"] = self.aplahoue.pk
        resp = self.client.post(reverse("admin-organization"), data=payload, content_type="application/json")
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()["item"]["commune"]["code"], "dogbo")

    def test_organisation_liste_les_communes(self):
        resp = self.client.get(reverse("admin-organization"))
        self.assertEqual(resp.status_code, 200)
        commune = resp.json()["communes"][0]
        self.assertEqual(commune["zones_sanitaires"], [self.aplahoue.pk])

    def test_confirmer_une_structure_a_verifier(self):
        structure = Structure.objects.create(
            code="hz-x", nom="HZ X", type_structure="HZ", departement=self.dep,
            zone_sanitaire=self.aplahoue, a_verifier=True, note_verification="À confirmer",
        )
        url = reverse("admin-organization-detail", args=["structure", structure.pk])
        resp = self.client.patch(url, data={"a_verifier": False}, content_type="application/json")
        self.assertEqual(resp.status_code, 200, resp.content)
        structure.refresh_from_db()
        self.assertFalse(structure.a_verifier)
        self.assertEqual(structure.note_verification, "")
