from django.db import models
from django.utils import timezone


class Camera(models.Model):
    STATUT_ACTIF = 'ACTIF'
    STATUT_INACTIF = 'INACTIF'
    STATUT_ERREUR = 'ERREUR'
    STATUTS = [
        (STATUT_ACTIF, 'Actif'),
        (STATUT_INACTIF, 'Inactif'),
        (STATUT_ERREUR, 'Erreur'),
    ]

    nom = models.CharField(max_length=200)
    emplacement = models.CharField(max_length=400)
    adresse_ip = models.GenericIPAddressField()
    url_flux = models.CharField(max_length=600, blank=True)
    statut = models.CharField(max_length=10, choices=STATUTS, default=STATUT_ACTIF)
    resolution = models.CharField(max_length=20, default='1920x1080')
    fps = models.PositiveSmallIntegerField(default=25)
    cree_le = models.DateTimeField(auto_now_add=True)
    derniere_activite = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'cameras'
        ordering = ['nom']
        verbose_name = 'Caméra'
        verbose_name_plural = 'Caméras'

    def __str__(self):
        return f"{self.nom} ({self.emplacement})"

    @property
    def est_active(self):
        return self.statut == self.STATUT_ACTIF

    def detections_aujourd_hui(self):
        debut = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        return self.detection_set.filter(horodatage__gte=debut).count()


class Detection(models.Model):
    TYPE_MATRICULE = 'MATRICULE'
    TYPE_HUMAIN = 'HUMAIN'
    TYPE_VISAGE = 'VISAGE'
    TYPES_DETECTION = [
        (TYPE_MATRICULE, 'Matricule'),
        (TYPE_HUMAIN, 'Humain'),
        (TYPE_VISAGE, 'Visage'),
    ]

    camera = models.ForeignKey(
        Camera,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detections',
    )
    type_detection = models.CharField(max_length=15, choices=TYPES_DETECTION)
    confiance = models.FloatField(help_text="Score de confiance entre 0.0 et 1.0")
    horodatage = models.DateTimeField(default=timezone.now, db_index=True)
    capture = models.ImageField(upload_to='snapshots/%Y/%m/%d/', blank=True, null=True)
    boite_englobante = models.JSONField(
        null=True,
        blank=True,
        help_text="Coordonnées {x, y, largeur, hauteur} en pixels"
    )
    metadata = models.JSONField(default=dict, blank=True)
    traitee = models.BooleanField(default=False)

    class Meta:
        db_table = 'detections'
        ordering = ['-horodatage']
        verbose_name = 'Détection'
        verbose_name_plural = 'Détections'
        indexes = [
            models.Index(fields=['type_detection', 'horodatage']),
            models.Index(fields=['camera', 'horodatage']),
        ]

    def __str__(self):
        cam = self.camera.nom if self.camera else "Inconnue"
        return f"[{self.type_detection}] {cam} — {self.horodatage:%d/%m/%Y %H:%M:%S}"

    @property
    def confiance_pct(self):
        return round(self.confiance * 100, 1)

    @property
    def niveau_confiance(self):
        if self.confiance >= 0.90:
            return 'eleve'
        elif self.confiance >= 0.70:
            return 'moyen'
        return 'faible'


class DetectionMatricule(models.Model):
    detection = models.OneToOneField(
        Detection,
        on_delete=models.CASCADE,
        related_name='info_matricule'
    )
    numero_plaque = models.CharField(max_length=25, db_index=True)
    code_pays = models.CharField(max_length=5, default='CM')
    est_liste_blanche = models.BooleanField(default=False)
    est_liste_noire = models.BooleanField(default=False)
    proprietaire = models.CharField(max_length=300, blank=True)
    modele_vehicule = models.CharField(max_length=200, blank=True)
    couleur_vehicule = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = 'detections_matricules'
        verbose_name = 'Détail matricule'
        verbose_name_plural = 'Détails matricules'

    def __str__(self):
        return self.numero_plaque


class DetectionVisage(models.Model):
    detection = models.OneToOneField(
        Detection,
        on_delete=models.CASCADE,
        related_name='info_visage'
    )
    identifiant_personne = models.CharField(max_length=150, blank=True)
    est_connu = models.BooleanField(default=False)
    age_estime = models.PositiveSmallIntegerField(null=True, blank=True)
    GENRES = [('M', 'Masculin'), ('F', 'Féminin'), ('I', 'Indéterminé')]
    genre_estime = models.CharField(max_length=1, choices=GENRES, default='I')
    expression = models.CharField(max_length=50, blank=True)
    port_masque = models.BooleanField(default=False)

    class Meta:
        db_table = 'detections_visages'
        verbose_name = 'Détail visage'
        verbose_name_plural = 'Détails visages'

    def __str__(self):
        return self.identifiant_personne or f"Visage inconnu #{self.pk}"


class Alerte(models.Model):
    NIVEAUX = [
        ('INFO', 'Information'),
        ('AVERT', 'Avertissement'),
        ('ELEVE', 'Élevé'),
        ('CRIT', 'Critique'),
    ]

    detection = models.ForeignKey(
        Detection,
        on_delete=models.CASCADE,
        related_name='alertes'
    )
    niveau = models.CharField(max_length=5, choices=NIVEAUX, default='AVERT')
    titre = models.CharField(max_length=350)
    message = models.TextField()
    est_lue = models.BooleanField(default=False, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)
    resolue_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'alertes'
        ordering = ['-cree_le']
        verbose_name = 'Alerte'
        verbose_name_plural = 'Alertes'

    def __str__(self):
        return f"[{self.niveau}] {self.titre}"

    def marquer_lue(self):
        self.est_lue = True
        self.save(update_fields=['est_lue'])

    def resoudre(self):
        self.resolue_le = timezone.now()
        self.est_lue = True
        self.save(update_fields=['resolue_le', 'est_lue'])
