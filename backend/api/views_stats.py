from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models import CampagneCollecte, UserProfile
from api.permissions import get_user_profile
from api.serializers import CampagneCollecteSerializer
from api.services.stats import (
    departement_stats,
    get_active_campagne,
    national_stats,
    structure_stats,
    zone_stats,
)


def serialize_campagne(campagne):
    if not campagne:
        return None
    return CampagneCollecteSerializer(campagne).data


def serialize_national_payload(stats):
    totals = stats["totals"]
    return {
        "campagne": serialize_campagne(stats["campagne"]),
        "effectif_total": totals["effectif_total"],
        "medecins": totals["medecins"],
        "infirmiers": totals["infirmiers"],
        "sages_femmes": totals["sages_femmes"],
        "dont_femmes": totals["dont_femmes"],
        "ratio_medecins": stats["ratio_medecins"],
        "ratio_infirmiers": stats["ratio_infirmiers"],
        "ratio_sages_femmes": stats.get("ratio_sages_femmes", 0),
        "ratio_rhs_10k": stats.get("ratio_rhs_10k", 0),
        "ratio_personnel_qualifie_10k": stats.get("ratio_personnel_qualifie_10k", 0),
        "seuil_oms_rhs": stats.get("seuil_oms_rhs", 23),
        "conforme_oms_rhs": stats.get("conforme_oms_rhs", False),
        "effectif_public": stats.get("effectif_public", 0),
        "effectif_prive": stats.get("effectif_prive", 0),
        "effectif_confessionnel": stats.get("effectif_confessionnel", 0),
        "population": stats["population"],
        "structures_actives": stats["structures_actives"],
        "structures_declarantes": stats["structures_declarantes"],
        "taux_reponse": stats["taux_reponse"],
        "departements_couverts": stats["departements_couverts"],
        "departements_total": stats["departements_total"],
        "en_attente_validation": stats["en_attente_validation"],
        "zones_difficiles": stats.get("zones_difficiles"),
    }


def serialize_totals(totals):
    return {
        "effectif_total": totals["effectif_total"],
        "medecins": totals["medecins"],
        "infirmiers": totals["infirmiers"],
        "sages_femmes": totals["sages_femmes"],
        "dont_femmes": totals["dont_femmes"],
        "pharmaciens": totals["pharmaciens"],
        "techniciens_laboratoire": totals["techniciens_laboratoire"],
        "techniciens_imagerie": totals["techniciens_imagerie"],
        "agents_sante_communautaire": totals["agents_sante_communautaire"],
        "chirurgiens_dentistes": totals["chirurgiens_dentistes"],
        "kinesitherapeutes": totals["kinesitherapeutes"],
        "autres_paramedicaux": totals["autres_paramedicaux"],
        "administratifs": totals["administratifs"],
        "agents_entretien": totals["agents_entretien"],
        "autre_personnel": totals["autre_personnel"],
        "structures_count": totals["structures_count"],
    }


def serialize_zone_ref(zone):
    if not zone:
        return None
    return {
        "code": zone.code,
        "nom": zone.nom,
        "population": zone.population,
        "zone_difficile": zone.zone_difficile,
        "motif_difficulte": zone.motif_difficulte,
    }


def serialize_departement_row(row):
    dept = row["departement"]
    return {
        "departement": {"code": dept.code, "nom": dept.nom, "population": dept.population},
        "rang": row["rang"],
        "totals": serialize_totals(row["totals"]),
        "secteurs": row["secteurs"],
        "ratio_medecins": row["ratio_medecins"],
        "structures_total": row["structures_total"],
        "structures_declarantes": row["structures_declarantes"],
        "taux_reponse": row["taux_reponse"],
    }


def serialize_zone_row(row):
    zone = row["zone"]
    return {
        "zone": {**serialize_zone_ref(zone), "communes": [c.nom for c in zone.communes.all()]},
        "departement": {"code": row["departement"].code, "nom": row["departement"].nom},
        "totals": serialize_totals(row["totals"]),
        "secteurs": row["secteurs"],
        "ratio_medecins": row["ratio_medecins"],
        "structures_total": row["structures_total"],
        "structures_declarantes": row["structures_declarantes"],
        "taux_reponse": row["taux_reponse"],
    }


def serialize_structure_row(row):
    structure = row["structure"]
    return {
        "structure": {
            "code": structure.code,
            "nom": structure.nom,
            "type_structure": structure.type_structure,
            "type_structure_label": structure.get_type_structure_display(),
            "secteur": structure.secteur,
            "zone_difficile": structure.en_zone_difficile,
            "motif_difficulte": structure.motif_difficulte
            or (structure.zone_sanitaire.motif_difficulte if structure.zone_sanitaire else ""),
        },
        "departement": {"code": row["departement"].code, "nom": row["departement"].nom},
        "zone": serialize_zone_ref(row["zone"]),
        "effectif_total": row["effectif_total"],
        "medecins": row["medecins"],
        "infirmiers": row["infirmiers"],
        "sages_femmes": row["sages_femmes"],
        "dont_femmes": row["dont_femmes"],
        "date_validation": row["date_validation"],
    }


from api.permissions import get_user_profile, IsNationalOrManagement


class NationalStatsView(APIView):
    permission_classes = [IsAuthenticated, IsNationalOrManagement]

    def get(self, request):
        # profile presence and scope/role enforced by IsNationalOrManagement
        campagne_code = request.query_params.get("campagne")
        campagne = (
            CampagneCollecte.objects.filter(code=campagne_code).first()
            if campagne_code
            else get_active_campagne()
        )
        stats = national_stats(campagne)
        return Response(serialize_national_payload(stats))


class DepartementStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_user_profile(request.user)
        if not profile:
            return Response({"detail": "Non autorisé."}, status=403)
        
        campagne_code = request.query_params.get("campagne")
        campagne = (
            CampagneCollecte.objects.filter(code=campagne_code).first()
            if campagne_code
            else get_active_campagne()
        )
        rows = departement_stats(campagne)
        data = []
        for row in rows:
            dept = row["departement"]
            
            # Filtrer par périmètre utilisateur
            if profile.scope == UserProfile.Scope.DEPARTEMENTAL and profile.departement_id:
                if dept.id != profile.departement_id:
                    continue
            
            data.append(serialize_departement_row(row))
        return Response({"campagne": serialize_campagne(campagne), "departements": data})


class ZoneStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_user_profile(request.user)
        if not profile:
            return Response({"detail": "Non autorisé."}, status=403)
        
        campagne_code = request.query_params.get("campagne")
        departement_code = request.query_params.get("departement")
        
        # Si utilisateur départemental, forcer son département
        if profile.scope == UserProfile.Scope.DEPARTEMENTAL and profile.departement_id:
            from api.models import Departement
            dept = Departement.objects.filter(id=profile.departement_id).first()
            if dept:
                departement_code = dept.code
        
        campagne = (
            CampagneCollecte.objects.filter(code=campagne_code).first()
            if campagne_code
            else get_active_campagne()
        )
        rows = zone_stats(campagne, departement_code)
        data = [serialize_zone_row(row) for row in rows]
        return Response({"campagne": serialize_campagne(campagne), "zones": data})


class StructureStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_user_profile(request.user)
        if not profile:
            return Response({"detail": "Non autorisé."}, status=403)
        
        campagne_code = request.query_params.get("campagne")
        departement_code = request.query_params.get("departement")
        zone_code = request.query_params.get("zone")
        type_structure = request.query_params.get("type")
        
        # Filtrer par périmètre utilisateur
        if profile.scope == UserProfile.Scope.DEPARTEMENTAL and profile.departement_id:
            from api.models import Departement
            dept = Departement.objects.filter(id=profile.departement_id).first()
            if dept:
                departement_code = dept.code
        
        campagne = (
            CampagneCollecte.objects.filter(code=campagne_code).first()
            if campagne_code
            else get_active_campagne()
        )
        rows = structure_stats(campagne, departement_code, zone_code, type_structure)
        data = []
        for row in rows:
            structure = row["structure"]

            # Filtrer par périmètre utilisateur (structure)
            if profile.scope == UserProfile.Scope.STRUCTURE and profile.structure_id:
                if structure.id != profile.structure_id:
                    continue

            data.append(serialize_structure_row(row))
        return Response({"campagne": serialize_campagne(campagne), "structures": data})
