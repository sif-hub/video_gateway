"""
Peuple la base avec des données de démonstration réalistes.
Usage : python manage.py seed_demo_data
"""
import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Camera, Detection, DetectionMatricule, DetectionVisage, Alerte


CAMERAS_DEMO = [
    ('CAM-ENTREE-NORD', 'Entrée principale — Bâtiment Nord', '192.168.1.101', 'rtsp://192.168.1.101/stream1'),
    ('CAM-PARKING-A', 'Parking A — Zone couverte', '192.168.1.102', 'rtsp://192.168.1.102/stream1'),
    ('CAM-HALL-RDC', 'Hall d'accueil — Rez-de-chaussée', '192.168.1.103', 'rtsp://192.168.1.103/stream1'),
    ('CAM-COULOIR-B2', 'Couloir B — 2ème étage', '192.168.1.104', ''),
    ('CAM-SORTIE-URGENCE', 'Sortie de secours Sud', '192.168.1.105', 'rtsp://192.168.1.105/stream1'),
    ('CAM-SERVEUR', 'Salle serveurs — Accès restreint', '192.168.1.106', 'rtsp://192.168.1.106/stream1'),
]

PLAQUES_CM = [
    'LT-234-AA', 'CE-891-BB', 'LT-056-CC', 'NW-340-DD',
    'SW-129-EE', 'AD-778-FF', 'EN-450-GG', 'LT-993-HH',
    'CE-112-II', 'LT-667-JJ', 'MF-203-KK', 'LT-544-LL',
    'NW-821-MM', 'SW-037-NN', 'CE-460-OO',
]
PLAQUE_NOIRE = 'LT-000-XX'

IDENTIFIANTS_VISAGE = [
    'PERS_DUPONT_J', 'PERS_MBIDA_P', 'PERS_NGUEMA_A',
    'PERS_ETAME_C', 'PERS_BELLO_R', '', '', '',  # Inconnus
]


class Command(BaseCommand):
    help = 'Insère des données de démonstration dans la base de données'

    def add_arguments(self, parser):
        parser.add_argument(
            '--effacer',
            action='store_true',
            help='Effacer les données existantes avant de peupler',
        )

    def handle(self, *args, **options):
        if options['effacer']:
            self.stdout.write('Suppression des données existantes...')
            Alerte.objects.all().delete()
            Detection.objects.all().delete()
            Camera.objects.all().delete()

        self.stdout.write('Création des caméras...')
        cameras = []
        for nom, lieu, ip, flux in CAMERAS_DEMO:
            cam, _ = Camera.objects.get_or_create(
                adresse_ip=ip,
                defaults={
                    'nom': nom,
                    'emplacement': lieu,
                    'url_flux': flux,
                    'statut': 'ACTIF' if ip != '192.168.1.104' else 'INACTIF',
                    'resolution': random.choice(['1920x1080', '1280x720', '2560x1440']),
                    'fps': random.choice([15, 25, 30]),
                }
            )
            cameras.append(cam)
        self.stdout.write(self.style.SUCCESS(f'  {len(cameras)} caméras créées'))

        self.stdout.write('Génération des détections (7 derniers jours)...')
        maintenant = timezone.now()
        nb_creees = 0

        for delta_jours in range(7, 0, -1):
            base_time = maintenant - timedelta(days=delta_jours)
            nb_events = random.randint(40, 120)

            for _ in range(nb_events):
                offset_min = random.randint(0, 1440)
                moment = base_time + timedelta(minutes=offset_min)
                camera = random.choice(cameras)
                type_det = random.choices(
                    ['MATRICULE', 'HUMAIN', 'VISAGE'],
                    weights=[35, 40, 25],
                    k=1
                )[0]
                confiance = round(random.uniform(0.62, 0.99), 3)

                det = Detection.objects.create(
                    camera=camera,
                    type_detection=type_det,
                    confiance=confiance,
                    horodatage=moment,
                    boite_englobante={
                        'x': random.randint(0, 1500),
                        'y': random.randint(0, 900),
                        'largeur': random.randint(80, 400),
                        'hauteur': random.randint(60, 300),
                    },
                )

                if type_det == 'MATRICULE':
                    est_noire = (random.random() < 0.04)
                    plaque = PLAQUE_NOIRE if est_noire else random.choice(PLAQUES_CM)
                    dm = DetectionMatricule.objects.create(
                        detection=det,
                        numero_plaque=plaque,
                        code_pays='CM',
                        est_liste_noire=est_noire,
                        est_liste_blanche=random.random() < 0.1,
                        modele_vehicule=random.choice(['Toyota Hilux', 'Peugeot 307', 'Mercedes C200', 'Renault Logan', '']),
                        couleur_vehicule=random.choice(['Blanc', 'Noir', 'Gris', 'Rouge', '']),
                    )
                    if est_noire:
                        Alerte.objects.create(
                            detection=det,
                            niveau='CRIT',
                            titre=f'⚠ Plaque suspecte : {plaque}',
                            message=f'La plaque {plaque} figure sur la liste noire. Passage enregistré le {moment.strftime("%d/%m/%Y à %H:%M")} par {camera.nom}.',
                            est_lue=random.random() < 0.5,
                        )

                elif type_det == 'VISAGE':
                    ident = random.choice(IDENTIFIANTS_VISAGE)
                    DetectionVisage.objects.create(
                        detection=det,
                        identifiant_personne=ident,
                        est_connu=bool(ident),
                        age_estime=random.randint(18, 65) if random.random() > 0.3 else None,
                        genre_estime=random.choice(['M', 'F', 'I']),
                        port_masque=random.random() < 0.2,
                    )

                elif type_det == 'HUMAIN':
                    heure = moment.hour
                    if heure < 6 or heure >= 22:
                        Alerte.objects.create(
                            detection=det,
                            niveau='ELEVE',
                            titre='Présence détectée hors horaires',
                            message=f'Individu détecté à {moment.strftime("%H:%M")} par {camera.nom} ({camera.emplacement}).',
                            est_lue=random.random() < 0.3,
                        )

                nb_creees += 1

        self.stdout.write(self.style.SUCCESS(f'  {nb_creees} détections générées'))

        nb_alertes = Alerte.objects.count()
        self.stdout.write(self.style.SUCCESS(f'  {nb_alertes} alertes générées'))
        self.stdout.write(self.style.SUCCESS('\n✓ Données de démonstration insérées avec succès.'))
