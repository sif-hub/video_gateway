from django.utils import timezone
from .models import Alerte, Detection, Camera


def global_stats(request):
    alertes_non_lues = Alerte.objects.filter(est_lue=False).count()
    cameras_actives = Camera.objects.filter(statut='ACTIF').count()

    debut_jour = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    detections_jour = Detection.objects.filter(horodatage__gte=debut_jour).count()

    return {
        'nb_alertes_non_lues': alertes_non_lues,
        'nb_cameras_actives': cameras_actives,
        'nb_detections_jour': detections_jour,
    }
