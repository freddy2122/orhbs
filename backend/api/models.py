import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Departement(models.Model):
    code = models.SlugField(max_length=30, unique=True)
    nom = models.CharField(max_length=100)
    population = models.PositiveIntegerField(
        default=0,
        help_text="Population estimée pour le calcul des ratios RH.",
    )
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "Département"
        verbose_name_plural = "Départements"

    def __str__(self) -> str:
        return self.nom


class ZoneSanitaire(models.Model):
    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=150)
    departement = models.ForeignKey(
        Departement,
        on_delete=models.PROTECT,
        related_name="zones_sanitaires",
    )
    population = models.PositiveIntegerField(
        default=0,
        help_text="Population couverte par la zone ; 0 = non renseignée (aucun ratio calculé).",
    )
    zone_difficile = models.BooleanField(
        default=False,
        help_text="Zone classée difficile d'accès (enclavement, insécurité, éloignement…).",
    )
    motif_difficulte = models.CharField(max_length=255, blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["departement__nom", "nom"]
        verbose_name = "Zone sanitaire"
        verbose_name_plural = "Zones sanitaires"

    def __str__(self) -> str:
        return f"{self.nom} ({self.departement.nom})"


class Commune(models.Model):
    """Commune (77 au Bénin). Une zone sanitaire regroupe 1 à 4 communes ;
    seule Cotonou est partagée entre plusieurs zones, d'où le lien multiple."""

    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=100)
    departement = models.ForeignKey(Departement, on_delete=models.PROTECT, related_name="communes")
    zones_sanitaires = models.ManyToManyField(ZoneSanitaire, related_name="communes", blank=True)
    population = models.PositiveIntegerField(default=0, help_text="0 = non renseignée.")
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["departement__nom", "nom"]
        verbose_name = "Commune"
        verbose_name_plural = "Communes"

    def __str__(self) -> str:
        return self.nom


class Structure(models.Model):
    class TypeStructure(models.TextChoices):
        # Niveau central : hôpitaux nationaux de référence (CNHU-HKM, CHU-MEL…)
        CNHU = "CNHU", "Hôpital national de référence (CNHU, CHU-MEL)"
        # Niveau intermédiaire (département)
        DIRECTION = "DIRECTION", "Direction départementale de la santé (DDS)"
        CHU = "CHU", "Centre hospitalier universitaire départemental (CHUD)"
        # Niveau périphérique (zone sanitaire)
        HZ = "HZ", "Hôpital de zone"
        CSCOM = "CSCOM", "Centre de santé de commune"
        CS = "CS", "Centre de santé d'arrondissement"
        UVS = "UVS", "Unité villageoise de santé"
        DISPENSAIRE = "DISPENSAIRE", "Dispensaire / maternité isolé(e)"
        # Secteur privé et confessionnel
        PRIVE = "PRIVE", "Établissement privé"
        CONFESSIONNEL = "CONFESSIONNEL", "Établissement confessionnel / associatif"

    class Niveau(models.TextChoices):
        CENTRAL = "central", "Niveau central"
        INTERMEDIAIRE = "intermediaire", "Niveau intermédiaire (département)"
        PERIPHERIQUE = "peripherique", "Niveau périphérique (zone sanitaire)"
        PRIVE = "prive", "Secteur privé et confessionnel"

    NIVEAU_PAR_TYPE = {
        TypeStructure.CNHU: Niveau.CENTRAL,
        TypeStructure.DIRECTION: Niveau.INTERMEDIAIRE,
        TypeStructure.CHU: Niveau.INTERMEDIAIRE,
        TypeStructure.HZ: Niveau.PERIPHERIQUE,
        TypeStructure.CSCOM: Niveau.PERIPHERIQUE,
        TypeStructure.CS: Niveau.PERIPHERIQUE,
        TypeStructure.UVS: Niveau.PERIPHERIQUE,
        TypeStructure.DISPENSAIRE: Niveau.PERIPHERIQUE,
        TypeStructure.PRIVE: Niveau.PRIVE,
        TypeStructure.CONFESSIONNEL: Niveau.PRIVE,
    }

    SECTEUR_PAR_TYPE = {
        TypeStructure.PRIVE: "prive",
        TypeStructure.CONFESSIONNEL: "confessionnel",
    }

    @property
    def niveau(self) -> str:
        return self.NIVEAU_PAR_TYPE.get(self.type_structure, self.Niveau.PERIPHERIQUE).value

    @classmethod
    def secteur_du_type(cls, type_structure) -> str:
        return cls.SECTEUR_PAR_TYPE.get(type_structure, "public")

    @property
    def secteur(self) -> str:
        return self.secteur_du_type(self.type_structure)

    @property
    def en_zone_difficile(self) -> bool:
        """Difficile soit par classement propre (structure isolée), soit par sa zone sanitaire."""
        return self.zone_difficile or bool(self.zone_sanitaire and self.zone_sanitaire.zone_difficile)

    @classmethod
    def zone_difficile_q(cls, prefix: str = "") -> Q:
        return Q(**{f"{prefix}zone_difficile": True}) | Q(**{f"{prefix}zone_sanitaire__zone_difficile": True})

    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=200)
    type_structure = models.CharField(
        max_length=20,
        choices=TypeStructure.choices,
        default=TypeStructure.CS,
    )
    departement = models.ForeignKey(
        Departement,
        on_delete=models.PROTECT,
        related_name="structures",
    )
    zone_sanitaire = models.ForeignKey(
        ZoneSanitaire,
        on_delete=models.PROTECT,
        related_name="structures",
        null=True,
        blank=True,
    )
    commune = models.ForeignKey(
        Commune,
        on_delete=models.PROTECT,
        related_name="structures",
        null=True,
        blank=True,
    )
    zone_difficile = models.BooleanField(
        default=False,
        help_text="Structure isolée / difficile d'accès, même si sa zone ne l'est pas.",
    )
    motif_difficulte = models.CharField(max_length=255, blank=True)
    a_verifier = models.BooleanField(
        default=False,
        help_text="Rattachement à confirmer par l'administration (ex. après la refonte des zones).",
    )
    note_verification = models.CharField(max_length=255, blank=True)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "Structure sanitaire"
        verbose_name_plural = "Structures sanitaires"

    def __str__(self) -> str:
        return self.nom

    @classmethod
    def hierarchy_error(cls, type_structure, departement, zone_sanitaire, commune=None):
        """Cohérence avec la pyramide sanitaire ; renvoie un message d'erreur ou None."""
        if type_structure not in cls.TypeStructure.values:
            return "Type de structure inconnu."
        if zone_sanitaire and departement and zone_sanitaire.departement_id != departement.id:
            return "La zone sanitaire doit appartenir au même département que la structure."
        niveau = cls.NIVEAU_PAR_TYPE.get(type_structure)
        if niveau == cls.Niveau.PERIPHERIQUE and not zone_sanitaire:
            return "Une structure du niveau périphérique doit être rattachée à une zone sanitaire."
        if niveau == cls.Niveau.PRIVE and not zone_sanitaire:
            # Le privé et le confessionnel sont implantés dans une zone sanitaire et
            # comptent dans sa couverture RH : sans rattachement ils disparaissent des stats par zone.
            return "Une structure privée ou confessionnelle doit être rattachée à une zone sanitaire."
        if commune is not None:
            if departement and commune.departement_id != departement.id:
                return "La commune doit appartenir au même département que la structure."
            if zone_sanitaire and not commune.zones_sanitaires.filter(pk=zone_sanitaire.pk).exists():
                return "La commune ne fait pas partie de la zone sanitaire choisie."
        return None

    def clean(self):
        error = self.hierarchy_error(
            self.type_structure, self.departement, self.zone_sanitaire, self.commune
        )
        if error:
            raise ValidationError(error)


class UserProfile(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur ORHS"
        COORDINATION = "coordination", "Coordination ORHS"
        REDACTEUR = "redacteur", "Rédacteur"
        ANALYSTE = "analyste", "Analyste / Statisticien"
        VALIDATEUR = "validateur", "Validateur"
        COLLECTEUR = "collecteur", "Collecteur"
        DECIDEUR = "decideur", "Décideur"
        PARTENAIRE = "partenaire", "Partenaire accrédité"

    class Scope(models.TextChoices):
        NATIONAL = "national", "National"
        DEPARTEMENTAL = "departemental", "Départemental"
        STRUCTURE = "structure", "Structure"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    scope = models.CharField(
        max_length=20,
        choices=Scope.choices,
        default=Scope.NATIONAL,
    )
    departement = models.ForeignKey(
        Departement,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="profiles",
    )
    structure = models.ForeignKey(
        Structure,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="profiles",
    )
    organisation = models.CharField(max_length=200, blank=True)
    poste = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


class CampagneCollecte(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    libelle = models.CharField(max_length=200)
    annee = models.PositiveSmallIntegerField()
    periode = models.CharField(max_length=40, blank=True)
    date_debut = models.DateField()
    date_fin = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-annee", "-date_debut"]
        verbose_name = "Campagne de collecte"
        verbose_name_plural = "Campagnes de collecte"

    def __str__(self) -> str:
        return self.libelle


class DeclarationRHS(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        SOUMIS = "soumis", "Soumis"
        VALIDE_DEPARTEMENT = "valide_departement", "Validé département"
        VALIDE_NATIONAL = "valide_national", "Validé national"
        REJETE = "rejete", "Rejeté"

    campagne = models.ForeignKey(
        CampagneCollecte,
        on_delete=models.PROTECT,
        related_name="declarations",
    )
    structure = models.ForeignKey(
        Structure,
        on_delete=models.PROTECT,
        related_name="declarations",
    )
    statut = models.CharField(
        max_length=25,
        choices=Statut.choices,
        default=Statut.BROUILLON,
    )
    effectif_total = models.PositiveIntegerField(default=0)
    dont_femmes = models.PositiveIntegerField(default=0)
    dont_hommes = models.PositiveIntegerField(default=0)
    # Professionnels de santé
    medecins = models.PositiveIntegerField(default=0)
    medecins_generalistes = models.PositiveIntegerField(default=0)
    medecins_specialistes = models.PositiveIntegerField(default=0)
    infirmiers = models.PositiveIntegerField(default=0)
    infirmiers_auxiliaires = models.PositiveIntegerField(default=0)
    sages_femmes = models.PositiveIntegerField(default=0)
    sages_femmes_auxiliaires = models.PositiveIntegerField(default=0)
    pharmaciens = models.PositiveIntegerField(default=0)
    techniciens_laboratoire = models.PositiveIntegerField(default=0)
    techniciens_imagerie = models.PositiveIntegerField(default=0)
    agents_sante_communautaire = models.PositiveIntegerField(default=0)
    chirurgiens_dentistes = models.PositiveIntegerField(default=0)
    kinesitherapeutes = models.PositiveIntegerField(default=0)
    autres_paramedicaux = models.PositiveIntegerField(default=0)
    administratifs = models.PositiveIntegerField(default=0)
    agents_entretien = models.PositiveIntegerField(default=0)
    autre_personnel = models.PositiveIntegerField(default=0)
    # Planification RH
    postes_budgetes = models.PositiveIntegerField(default=0)
    postes_pourvus = models.PositiveIntegerField(default=0)
    postes_vacants = models.PositiveIntegerField(default=0)
    departs_retraite_6_mois = models.PositiveIntegerField(default=0)
    departs_retraite_12_mois = models.PositiveIntegerField(default=0)
    observations = models.TextField(blank=True)
    soumis_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="declarations_soumises",
    )
    date_soumission = models.DateTimeField(null=True, blank=True)
    valide_dept_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="declarations_validees_dept",
    )
    date_valide_dept = models.DateTimeField(null=True, blank=True)
    valide_national_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="declarations_validees_national",
    )
    date_valide_national = models.DateTimeField(null=True, blank=True)
    commentaire_rejet = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Déclaration RHS"
        verbose_name_plural = "Déclarations RHS"
        constraints = [
            models.UniqueConstraint(
                fields=["campagne", "structure"],
                name="unique_declaration_campagne_structure",
            )
        ]

    def __str__(self) -> str:
        return f"{self.structure.nom} — {self.campagne.libelle}"

    def clean(self):
        errors = []
        if self.dont_femmes + self.dont_hommes > self.effectif_total and self.effectif_total > 0:
            errors.append("Femmes + hommes ne peut pas dépasser l'effectif total.")
        if self.medecins_generalistes + self.medecins_specialistes > self.medecins:
            errors.append("La somme médecins généralistes + spécialistes dépasse le total médecins.")
        if self.postes_pourvus + self.postes_vacants > self.postes_budgetes and self.postes_budgetes > 0:
            errors.append("Postes pourvus + vacants dépasse les postes budgétés.")
        if errors:
            raise ValidationError(errors)

    @classmethod
    def official_filter(cls) -> Q:
        return Q(statut=cls.Statut.VALIDE_NATIONAL)

    def recalc_effectif_from_categories(self):
        """Recalcule effectif_total à partir des catégories professionnelles."""
        from api.constants.rhs_fields import ALL_DECLARATION_COUNT_FIELDS

        total = sum(getattr(self, field, 0) or 0 for field in ALL_DECLARATION_COUNT_FIELDS)
        if total > 0:
            self.effectif_total = total


class AgentSante(models.Model):
    class Sexe(models.TextChoices):
        M = "M", "Masculin"
        F = "F", "Féminin"

    class Secteur(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVE = "prive", "Privé"
        CONFESSIONNEL = "confessionnel", "Confessionnel"

    class StatutAgent(models.TextChoices):
        ACTIF = "actif", "En activité"
        DETACHE = "detache", "Détaché"
        CONGE = "conge", "Congé longue durée"
        RETRAITE = "retraite", "Retraité"
        SUSPENDU = "suspendu", "Suspendu"
        INTERIMAIRE = "interimaire", "Intérimaire"
        REMPLACANT = "remplacant", "Remplaçant"

    class TypeContrat(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        CONTRACTUEL = "contractuel", "Contractuel"
        PRESTATAIRE = "prestataire", "Prestataire"
        STAGIAIRE = "stagiaire", "Stagiaire"
        INTERIMAIRE = "interimaire", "Intérimaire"
        REMPLACANT = "remplacant", "Remplaçant"

    campagne = models.ForeignKey(
        CampagneCollecte,
        on_delete=models.PROTECT,
        related_name="agents",
    )
    structure = models.ForeignKey(
        Structure,
        on_delete=models.PROTECT,
        related_name="agents",
    )
    matricule = models.CharField(max_length=50)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    sexe = models.CharField(max_length=1, choices=Sexe.choices)
    date_naissance = models.DateField(null=True, blank=True)
    profession = models.CharField(max_length=120)
    grade = models.CharField(max_length=120, blank=True)
    specialite = models.CharField(max_length=120, blank=True)
    diplome_principal = models.CharField(max_length=200, blank=True)
    ecole_formation = models.CharField(max_length=200, blank=True)
    annee_diplome = models.PositiveSmallIntegerField(null=True, blank=True)
    secteur = models.CharField(
        max_length=20,
        choices=Secteur.choices,
        default=Secteur.PUBLIC,
    )
    statut_agent = models.CharField(
        max_length=20,
        choices=StatutAgent.choices,
        default=StatutAgent.ACTIF,
    )
    type_contrat = models.CharField(
        max_length=20,
        choices=TypeContrat.choices,
        default=TypeContrat.PERMANENT,
    )
    poste_occupe = models.CharField(max_length=200, blank=True)
    date_prise_service = models.DateField(null=True, blank=True)
    date_fin_contrat = models.DateField(null=True, blank=True)
    depart_retraite_prevu = models.DateField(null=True, blank=True)
    salaire = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Rémunération mensuelle en FCFA.",
    )
    date_debut_conge = models.DateField(null=True, blank=True)
    date_fin_conge = models.DateField(null=True, blank=True)
    # contact / professional identifiers
    telephone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    telephone_pro = models.CharField(max_length=30, blank=True)
    email_pro = models.EmailField(blank=True)
    # external identifiers
    matricule_externe = models.CharField(max_length=100, blank=True)
    identifiant_rh = models.CharField(max_length=100, blank=True)
    # administrative status
    nationalite = models.CharField(max_length=80, default="Béninoise")
    statut_administratif = models.CharField(max_length=40, blank=True)
    date_suspension = models.DateField(null=True, blank=True)
    # optional JSON field to keep a simple historique des contrats when needed
    historique_contrats = models.JSONField(null=True, blank=True, default=list)
    actif = models.BooleanField(default=True)
    source_fichier = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom", "prenom"]
        verbose_name = "Agent de santé"
        verbose_name_plural = "Agents de santé"
        constraints = [
            models.UniqueConstraint(
                fields=["campagne", "matricule"],
                name="unique_agent_campagne_matricule",
            )
        ]

    def __str__(self) -> str:
        return f"{self.prenom} {self.nom} ({self.matricule})"


class AgentQualification(models.Model):
    agent = models.ForeignKey(
        "AgentSante",
        on_delete=models.CASCADE,
        related_name="qualifications",
    )
    intitule = models.CharField(max_length=200)
    niveau = models.CharField(max_length=120, blank=True)
    ecole = models.CharField(max_length=200, blank=True)
    date_obtention = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=200, blank=True)
    ajoute_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="qualifications_ajoutees",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_obtention", "-created_at"]
        verbose_name = "Qualification agent"
        verbose_name_plural = "Qualifications agents"

    def __str__(self):
        return f"{self.intitule} ({self.agent})"


class ImportFichier(models.Model):
    class StatutImport(models.TextChoices):
        EN_COURS = "en_cours", "En cours"
        TERMINE = "termine", "Terminé"
        ERREUR = "erreur", "Erreur"

    campagne = models.ForeignKey(
        CampagneCollecte,
        on_delete=models.PROTECT,
        related_name="imports",
        null=True,
        blank=True,
    )
    structure = models.ForeignKey(
        Structure,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="imports",
    )
    nom_fichier = models.CharField(max_length=255, blank=True)
    importe_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="imports_fichiers",
    )
    statut = models.CharField(
        max_length=20,
        choices=StatutImport.choices,
        default=StatutImport.EN_COURS,
    )
    lignes_total = models.PositiveIntegerField(default=0)
    lignes_ok = models.PositiveIntegerField(default=0)
    lignes_erreur = models.PositiveIntegerField(default=0)
    rapport_erreurs = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Import fichier"
        verbose_name_plural = "Imports fichiers"


class CategoriePublication(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    code = models.SlugField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    ordre_affichage = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["ordre_affichage", "nom"]
        verbose_name = "Catégorie de publication"
        verbose_name_plural = "Catégories de publications"

    def __str__(self) -> str:
        return self.nom


class EditorialWorkflow(models.Model):
    """Circuit brouillon → relecture → publié partagé par les contenus du site public."""

    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        EN_RELECTURE = "en_relecture", "En relecture"
        PUBLIE = "publie", "Publié"
        REJETE = "rejete", "Rejeté"

    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.BROUILLON)
    motif_rejet = models.TextField(blank=True)
    soumis_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_soumis",
    )
    date_soumission = models.DateTimeField(null=True, blank=True)
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_valides",
    )
    date_validation = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class Publication(EditorialWorkflow):
    class TypePublication(models.TextChoices):
        RAPPORT_ANNUEL = "rapport_annuel", "Rapport annuel"
        ANNUAIRE_STATISTIQUE = "annuaire", "Annuaire statistique"
        PLAN_STRATEGIQUE = "pdrhs", "Plan stratégique (PDRHS)"
        NOTE_POLITIQUE = "note", "Note de politique"
        BULLETIN_TRIMESTRIEL = "bulletin", "Bulletin trimestriel"
        ETUDE_THEMATIQUE = "etude", "Étude thématique"
        COMMUNIQUE = "communique", "Communiqué"
        AUTRE = "autre", "Autre"

    titre = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True)
    type_publication = models.CharField(
        max_length=30,
        choices=TypePublication.choices,
        default=TypePublication.AUTRE,
    )
    categorie = models.ForeignKey(
        CategoriePublication,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications",
    )
    resume = models.TextField(blank=True)
    contenu = models.TextField(blank=True)
    image = models.ImageField(upload_to="publications/couvertures/%Y/%m/", blank=True, null=True)
    fichier_pdf = models.FileField(upload_to="publications/%Y/%m/", blank=True, null=True)
    fichier_taille = models.PositiveIntegerField(null=True, blank=True)
    annee = models.PositiveSmallIntegerField(null=True, blank=True)
    mois = models.PositiveSmallIntegerField(null=True, blank=True)
    auteur = models.CharField(max_length=200, blank=True)
    mot_cles = models.CharField(max_length=500, blank=True, help_text="Mots-clés séparés par des virgules")
    langue = models.CharField(max_length=10, default="fr")
    publie = models.BooleanField(default=False)
    date_publication = models.DateTimeField(null=True, blank=True)
    telechargements = models.PositiveIntegerField(default=0)
    vues = models.PositiveIntegerField(default=0)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications_creees",
    )
    modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications_modifiees",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_publication", "-created_at"]
        verbose_name = "Publication"
        verbose_name_plural = "Publications"

    def __str__(self) -> str:
        return self.titre

    def increment_telechargements(self):
        self.telechargements += 1
        self.save(update_fields=["telechargements"])

    def increment_vues(self):
        self.vues += 1
        self.save(update_fields=["vues"])


class PasswordHistory(models.Model):
    """Empreintes des anciens mots de passe, pour interdire leur réutilisation."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="password_history"
    )
    password_hash = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class LoginLockout(models.Model):
    """Compteur d'échecs de connexion par identifiant (existant ou non)."""

    username = models.CharField(max_length=150, unique=True)
    failed_count = models.PositiveSmallIntegerField(default=0)
    last_failed_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "create", "Création"
        UPDATE = "update", "Modification"
        DELETE = "delete", "Suppression"
        LOGIN = "login", "Connexion"
        LOGOUT = "logout", "Déconnexion"
        VALIDATE = "validate", "Validation"
        REJECT = "reject", "Rejet"
        SUBMIT = "submit", "Soumission"
        IMPORT = "import", "Import"
        EXPORT = "export", "Export"
        VIEW = "view", "Consultation"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=100, blank=True)
    object_repr = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    changes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Journal d'audit"
        verbose_name_plural = "Journaux d'audit"
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["action", "-created_at"]),
            models.Index(fields=["model_name", "-created_at"]),
        ]

    def __str__(self) -> str:
        user_str = self.user.username if self.user else "Anonyme"
        return f"{user_str} - {self.get_action_display()} - {self.created_at}"


class MouvementAgent(models.Model):
    class TypeMouvement(models.TextChoices):
        AFFECTATION = "affectation", "Affectation"
        MUTATION = "mutation", "Mutation inter-structures"
        PROMOTION = "promotion", "Promotion/Avancement"
        DETACHEMENT = "detachment", "Détachement"
        MISE_DISPOSITION = "mise_disposition", "Mise à disposition"
        CONGE_LONGUE_DUREE = "conge_ld", "Congé longue durée"
        RETRAITE = "retraite", "Départ à la retraite"
        DEMISSION = "demission", "Démission"
        REVOCATION = "revocation", "Révocation"
        DECES = "deces", "Décès"
        RENTREE = "rentree", "Retour de congé/détachement"
        INTERIM = "interim", "Intérim"
        REMPLACEMENT = "remplacement", "Remplacement"

    agent = models.ForeignKey(
        AgentSante,
        on_delete=models.CASCADE,
        related_name="mouvements",
    )
    type_mouvement = models.CharField(
        max_length=30,
        choices=TypeMouvement.choices,
    )
    structure_origine = models.ForeignKey(
        Structure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_sortants",
    )
    structure_destination = models.ForeignKey(
        Structure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_entrants",
    )
    grade_precedent = models.CharField(max_length=120, blank=True)
    grade_nouveau = models.CharField(max_length=120, blank=True)
    poste_precedent = models.CharField(max_length=200, blank=True)
    poste_nouveau = models.CharField(max_length=200, blank=True)
    date_effet = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    motif = models.TextField(blank=True)
    reference_arrete = models.CharField(max_length=200, blank=True)
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_valides",
    )
    date_validation = models.DateTimeField(null=True, blank=True)
    observations = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mouvements_crees",
    )

    class Meta:
        ordering = ["-date_effet"]
        verbose_name = "Mouvement d'agent"
        verbose_name_plural = "Mouvements d'agents"
        indexes = [
            models.Index(fields=["agent", "-date_effet"]),
            models.Index(fields=["type_mouvement", "-date_effet"]),
        ]

    def __str__(self) -> str:
        return f"{self.agent} - {self.get_type_mouvement_display()} - {self.date_effet}"


class AlerteEmail(models.Model):
    class TypeAlerte(models.TextChoices):
        SEUIL_COUVERTURE = "seuil_couverture", "Seuil critique de couverture"
        RAPPEL_COLLECTE = "rappel_collecte", "Rappel collecte données"
        RETRAITE_PROCHE = "retraite_proche", "Départ retraite imminent"
        STRUCTURE_SANS_MEDECIN = "structure_sans_medecin", "Structure sans médecin"
        DESEQUILIBRE_GENRE = "desequilibre_genre", "Déséquilibre genre"
        VALIDATION_EN_ATTENTE = "validation_attente", "Validation en attente"

    class StatutAlerte(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente d'envoi"
        ENVOYE = "envoye", "Envoyé"
        ERREUR = "erreur", "Erreur d'envoi"
        IGNORE = "ignore", "Ignoré"
        TRAITE = "traite", "Traité"

    type_alerte = models.CharField(max_length=30, choices=TypeAlerte.choices)
    statut = models.CharField(
        max_length=20,
        choices=StatutAlerte.choices,
        default=StatutAlerte.EN_ATTENTE,
    )
    destinataires = models.JSONField(default=list, help_text="Liste des emails destinataires")
    sujet = models.CharField(max_length=300)
    corps = models.TextField()
    donnees_contexte = models.JSONField(default=dict, blank=True)
    structure_concernee = models.ForeignKey(
        Structure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertes",
    )
    departement_concerne = models.ForeignKey(
        Departement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertes",
    )
    seuil_declencheur = models.CharField(max_length=100, blank=True)
    valeur_actuelle = models.FloatField(null=True, blank=True)
    valeur_seuil = models.FloatField(null=True, blank=True)
    date_prevue_envoi = models.DateTimeField(null=True, blank=True)
    date_envoi = models.DateTimeField(null=True, blank=True)
    erreur_message = models.TextField(blank=True)
    nombre_tentatives = models.PositiveSmallIntegerField(default=0)
    action_prise = models.TextField(blank=True)
    date_traitement = models.DateTimeField(null=True, blank=True)
    traite_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertes_traitees",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alertes_creees",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Alerte email"
        verbose_name_plural = "Alertes emails"
        indexes = [
            models.Index(fields=["statut", "date_prevue_envoi"]),
            models.Index(fields=["type_alerte", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_type_alerte_display()} - {self.statut}"


class ConfigAlerte(models.Model):
    type_alerte = models.CharField(
        max_length=30,
        choices=AlerteEmail.TypeAlerte.choices,
        unique=True,
    )
    actif = models.BooleanField(default=True)
    seuil_min = models.FloatField(null=True, blank=True)
    seuil_max = models.FloatField(null=True, blank=True)
    destinataires_defaut = models.JSONField(default=list, help_text="Liste des emails par défaut")
    frequence_rappel_heures = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Fréquence de rappel en heures (pour alertes récurrentes)",
    )
    template_sujet = models.CharField(max_length=300, blank=True)
    template_corps = models.TextField(blank=True)
    dernier_envoi = models.DateTimeField(null=True, blank=True)
    modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="config_alertes_modifiees",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuration d'alerte"
        verbose_name_plural = "Configurations d'alertes"

    def __str__(self) -> str:
        return f"Config {self.get_type_alerte_display()}"


class ContenuEditorial(EditorialWorkflow):
    class TypeContenu(models.TextChoices):
        ACTUALITE = "actualite", "Actualité"
        EVENEMENT = "evenement", "Événement"
        OPPORTUNITE = "opportunite", "Opportunité"
        FAQ = "faq", "FAQ"
        TEXTE_LEGAL = "texte_legal", "Texte juridique"
        FORMATION = "formation", "Formation / institution"

    type_contenu = models.CharField(max_length=20, choices=TypeContenu.choices)
    titre = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True)
    resume = models.TextField(blank=True)
    contenu = models.TextField(blank=True)
    image = models.ImageField(upload_to="contenus/%Y/%m/", blank=True, null=True)
    categorie = models.CharField(max_length=80, blank=True)
    lieu = models.CharField(max_length=200, blank=True)
    organisation = models.CharField(max_length=200, blank=True)
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    annee = models.PositiveSmallIntegerField(null=True, blank=True)
    publie = models.BooleanField(default=False)
    date_publication = models.DateTimeField(null=True, blank=True)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contenus_editoriaux",
    )
    modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contenus_modifies",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_publication", "-created_at"]
        verbose_name = "Contenu éditorial"
        verbose_name_plural = "Contenus éditoriaux"
        indexes = [
            models.Index(fields=["type_contenu", "publie"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_type_contenu_display()} — {self.titre}"


class InscriptionOrdre(models.Model):
    class TypeEntree(models.TextChoices):
        MEDECIN = "medecin", "Médecin"
        CLINIQUE = "clinique", "Clinique"

    class Statut(models.TextChoices):
        INSCRIT = "inscrit", "Inscrit"
        SUSPENDU = "suspendu", "Suspendu"
        RADIE = "radie", "Radié"

    type_entree = models.CharField(max_length=20, choices=TypeEntree.choices)
    nom = models.CharField(max_length=200)
    numero_inscription = models.CharField(max_length=80, blank=True)
    ordre = models.CharField(max_length=150, default="Ordre National des Médecins du Bénin")
    specialite = models.CharField(max_length=120, blank=True)
    departement = models.CharField(max_length=80, blank=True)
    commune = models.CharField(max_length=80, blank=True)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.INSCRIT)
    inscrit_depuis = models.DateField(null=True, blank=True)
    titre = models.CharField(max_length=40, blank=True)
    nationalite = models.CharField(max_length=80, blank=True)
    universite = models.CharField(max_length=200, blank=True)
    annee_diplome = models.PositiveSmallIntegerField(null=True, blank=True)
    mode_exercice = models.CharField(max_length=20, blank=True)
    lieu_exercice = models.CharField(max_length=200, blank=True)
    adresse = models.CharField(max_length=300, blank=True)
    telephone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    directeur = models.CharField(max_length=200, blank=True)
    numero_autorisation = models.CharField(max_length=80, blank=True)
    lits = models.PositiveSmallIntegerField(null=True, blank=True)
    publie = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "Inscription à un ordre"
        verbose_name_plural = "Inscriptions aux ordres"

    def __str__(self) -> str:
        return f"{self.nom} ({self.get_statut_display()})"


class AbonneNewsletter(models.Model):
    class Source(models.TextChoices):
        SITE = "site", "Site public"
        ADMIN = "admin", "Administration"

    email = models.EmailField(unique=True)
    actif = models.BooleanField(default=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.SITE)
    token_desabonnement = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    date_desabonnement = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Abonné newsletter"
        verbose_name_plural = "Abonnés newsletter"

    def __str__(self) -> str:
        return self.email


class CampagneNewsletter(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        FILE = "file", "En file d'envoi"
        ENVOYE = "envoye", "Envoyée"
        ANNULE = "annule", "Annulée"

    sujet = models.CharField(max_length=200)
    corps = models.TextField()
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.BROUILLON)
    destinataires_prevus = models.PositiveIntegerField(default=0)
    envoyes = models.PositiveIntegerField(default=0)
    erreurs = models.PositiveIntegerField(default=0)
    date_envoi = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campagnes_newsletter",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Campagne newsletter"
        verbose_name_plural = "Campagnes newsletter"

    def __str__(self) -> str:
        return self.sujet


class EnvoiNewsletter(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        ENVOYE = "envoye", "Envoyé"
        ERREUR = "erreur", "Erreur"

    campagne = models.ForeignKey(
        CampagneNewsletter,
        on_delete=models.CASCADE,
        related_name="envois",
    )
    abonne = models.ForeignKey(
        AbonneNewsletter,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="envois",
    )
    email = models.EmailField()
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    erreur_message = models.TextField(blank=True)
    date_envoi = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Envoi newsletter"
        verbose_name_plural = "Envois newsletter"

    def __str__(self) -> str:
        return f"{self.email} — {self.campagne.sujet}"


class RapportGenere(models.Model):
    modele = models.CharField(max_length=50)
    nom_modele = models.CharField(max_length=200, blank=True)
    parametres = models.JSONField(default=dict, blank=True)
    snapshot = models.JSONField(default=dict, blank=True)
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rapports_generes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Rapport généré"
        verbose_name_plural = "Rapports générés"

    def __str__(self) -> str:
        return f"{self.nom_modele or self.modele} — {self.created_at}"
