import json
from datetime import timedelta

from django.contrib import messages
from django.db.models import Count, Q, Avg
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator

from .models import Camera, Detection, DetectionMatricule, DetectionVisage, Alerte


# ─── Tableau de bord ──────────────────────────────────────────────────────────

def tableau_de_bord(request):
    maintenant = timezone.now()
    debut_jour = maintenant.replace(hour=0, minute=0, second=0, microsecond=0)
    il_y_a_7j = maintenant - timedelta(days=7)

    totaux = Detection.objects.filter(horodatage__gte=debut_jour).aggregate(
        total=Count('id'),
        matricules=Count('id', filter=Q(type_detection='MATRICULE')),
        humains=Count('id', filter=Q(type_detection='HUMAIN')),
        visages=Count('id', filter=Q(type_detection='VISAGE')),
    )

    nb_cameras = Camera.objects.count()
    nb_actives = Camera.objects.filter(statut='ACTIF').count()
    nb_alertes_crit = Alerte.objects.filter(est_lue=False, niveau='CRIT').count()
    confiance_moy = Detection.objects.filter(
        horodatage__gte=debut_jour
    ).aggregate(moy=Avg('confiance'))['moy'] or 0

    dernieres_detections = Detection.objects.select_related(
        'camera', 'info_matricule', 'info_visage'
    ).order_by('-horodatage')[:12]

    # Données pour le graphique des 24 dernières heures
    heures_data = []
    for h in range(23, -1, -1):
        debut_h = maintenant - timedelta(hours=h + 1)
        fin_h = maintenant - timedelta(hours=h)
        nb = Detection.objects.filter(horodatage__gte=debut_h, horodatage__lt=fin_h).count()
        heures_data.append({'heure': fin_h.strftime('%Hh'), 'nb': nb})

    # Évolution sur 7 jours
    tendance_7j = []
    for i in range(6, -1, -1):
        jour = maintenant - timedelta(days=i)
        debut_j = jour.replace(hour=0, minute=0, second=0, microsecond=0)
        fin_j = debut_j + timedelta(days=1)
        nb = Detection.objects.filter(horodatage__gte=debut_j, horodatage__lt=fin_j).count()
        tendance_7j.append({'jour': debut_j.strftime('%a'), 'nb': nb})

    cameras_recap = Camera.objects.annotate(
        nb_today=Count(
            'detections',
            filter=Q(detections__horodatage__gte=debut_jour)
        )
    ).order_by('-nb_today')[:6]

    max_heures = max((h['nb'] for h in heures_data), default=1) or 1

    ctx = {
        'page': 'dashboard',
        'totaux': totaux,
        'nb_cameras': nb_cameras,
        'nb_actives': nb_actives,
        'nb_alertes_crit': nb_alertes_crit,
        'confiance_moy': round(confiance_moy * 100, 1),
        'dernieres_detections': dernieres_detections,
        'heures_data': json.dumps(heures_data),
        'tendance_7j': json.dumps(tendance_7j),
        'cameras_recap': cameras_recap,
        'max_heures': max_heures,
    }
    return render(request, 'dashboard.html', ctx)


# ─── Caméras ──────────────────────────────────────────────────────────────────

def liste_cameras(request):
    debut_jour = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    cameras = Camera.objects.annotate(
        nb_today=Count('detections', filter=Q(detections__horodatage__gte=debut_jour)),
        nb_total=Count('detections'),
    ).order_by('nom')

    ctx = {
        'page': 'cameras',
        'cameras': cameras,
    }
    return render(request, 'cameras.html', ctx)


def creer_camera(request):
    if request.method == 'POST':
        try:
            Camera.objects.create(
                nom=request.POST['nom'].strip(),
                emplacement=request.POST['emplacement'].strip(),
                adresse_ip=request.POST['adresse_ip'].strip(),
                url_flux=request.POST.get('url_flux', '').strip(),
                resolution=request.POST.get('resolution', '1920x1080'),
                fps=int(request.POST.get('fps', 25)),
                statut=request.POST.get('statut', 'ACTIF'),
                notes=request.POST.get('notes', '').strip(),
            )
            messages.success(request, 'Caméra ajoutée avec succès.')
        except Exception as e:
            messages.error(request, f'Erreur lors de la création : {e}')
    return redirect('cameras')


def modifier_camera(request, pk):
    cam = get_object_or_404(Camera, pk=pk)
    if request.method == 'POST':
        cam.nom = request.POST['nom'].strip()
        cam.emplacement = request.POST['emplacement'].strip()
        cam.adresse_ip = request.POST['adresse_ip'].strip()
        cam.url_flux = request.POST.get('url_flux', '').strip()
        cam.resolution = request.POST.get('resolution', '1920x1080')
        cam.fps = int(request.POST.get('fps', 25))
        cam.statut = request.POST.get('statut', 'ACTIF')
        cam.notes = request.POST.get('notes', '').strip()
        cam.save()
        messages.success(request, f'Caméra « {cam.nom} » mise à jour.')
    return redirect('cameras')


def supprimer_camera(request, pk):
    cam = get_object_or_404(Camera, pk=pk)
    if request.method == 'POST':
        nom = cam.nom
        cam.delete()
        messages.success(request, f'Caméra « {nom} » supprimée.')
    return redirect('cameras')


def toggle_camera(request, pk):
    cam = get_object_or_404(Camera, pk=pk)
    if request.method == 'POST':
        cam.statut = 'INACTIF' if cam.statut == 'ACTIF' else 'ACTIF'
        cam.save(update_fields=['statut'])
        return JsonResponse({'statut': cam.statut, 'ok': True})
    return JsonResponse({'ok': False}, status=400)


# ─── Détections ───────────────────────────────────────────────────────────────

def liste_detections(request):
    qs = Detection.objects.select_related(
        'camera', 'info_matricule', 'info_visage'
    ).order_by('-horodatage')

    type_filtre = request.GET.get('type', '')
    camera_filtre = request.GET.get('camera', '')
    date_debut = request.GET.get('date_debut', '')
    date_fin = request.GET.get('date_fin', '')
    confiance_min = request.GET.get('confiance_min', '')
    recherche = request.GET.get('q', '')

    if type_filtre:
        qs = qs.filter(type_detection=type_filtre)
    if camera_filtre:
        qs = qs.filter(camera_id=camera_filtre)
    if date_debut:
        qs = qs.filter(horodatage__date__gte=date_debut)
    if date_fin:
        qs = qs.filter(horodatage__date__lte=date_fin)
    if confiance_min:
        qs = qs.filter(confiance__gte=float(confiance_min) / 100)
    if recherche:
        qs = qs.filter(
            Q(info_matricule__numero_plaque__icontains=recherche) |
            Q(info_visage__identifiant_personne__icontains=recherche) |
            Q(camera__nom__icontains=recherche)
        )

    paginator = Paginator(qs, 20)
    page_num = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_num)

    ctx = {
        'page': 'detections',
        'page_obj': page_obj,
        'cameras': Camera.objects.all(),
        'type_filtre': type_filtre,
        'camera_filtre': camera_filtre,
        'date_debut': date_debut,
        'date_fin': date_fin,
        'confiance_min': confiance_min,
        'recherche': recherche,
        'nb_total': qs.count(),
    }
    return render(request, 'detections.html', ctx)


def detail_detection(request, pk):
    detection = get_object_or_404(
        Detection.objects.select_related('camera', 'info_matricule', 'info_visage'),
        pk=pk
    )
    alertes = detection.alertes.all()

    detections_voisines = Detection.objects.filter(
        camera=detection.camera,
        horodatage__range=(
            detection.horodatage - timedelta(minutes=5),
            detection.horodatage + timedelta(minutes=5),
        )
    ).exclude(pk=pk).order_by('-horodatage')[:5]

    ctx = {
        'page': 'detections',
        'detection': detection,
        'alertes': alertes,
        'detections_voisines': detections_voisines,
    }
    return render(request, 'detection_detail.html', ctx)


# ─── Alertes ──────────────────────────────────────────────────────────────────

def liste_alertes(request):
    qs = Alerte.objects.select_related('detection__camera').order_by('-cree_le')

    niveau_filtre = request.GET.get('niveau', '')
    statut_filtre = request.GET.get('statut', '')

    if niveau_filtre:
        qs = qs.filter(niveau=niveau_filtre)
    if statut_filtre == 'non_lues':
        qs = qs.filter(est_lue=False)
    elif statut_filtre == 'lues':
        qs = qs.filter(est_lue=True)

    stats = {
        'total': Alerte.objects.count(),
        'non_lues': Alerte.objects.filter(est_lue=False).count(),
        'critiques': Alerte.objects.filter(niveau='CRIT', est_lue=False).count(),
        'elevees': Alerte.objects.filter(niveau='ELEVE', est_lue=False).count(),
    }

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    ctx = {
        'page': 'alertes',
        'page_obj': page_obj,
        'stats': stats,
        'niveau_filtre': niveau_filtre,
        'statut_filtre': statut_filtre,
    }
    return render(request, 'alertes.html', ctx)


def marquer_alerte_lue(request, pk):
    alerte = get_object_or_404(Alerte, pk=pk)
    if request.method == 'POST':
        alerte.marquer_lue()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'ok': True})
    return redirect('alertes')


def tout_marquer_lu(request):
    if request.method == 'POST':
        Alerte.objects.filter(est_lue=False).update(est_lue=True)
        messages.success(request, 'Toutes les alertes ont été marquées comme lues.')
    return redirect('alertes')


# ─── API Détection (endpoint pour les systèmes externes) ──────────────────────

@csrf_exempt
@require_http_methods(['POST'])
def api_soumettre_detection(request):
    """
    Endpoint appelé par la gateway vidéo pour soumettre une détection.
    Corps JSON attendu :
    {
        "camera_id": 1,
        "type": "MATRICULE" | "HUMAIN" | "VISAGE",
        "confiance": 0.95,
        "metadata": { ... },
        "plaque": "LT-234-AA",      (si type == MATRICULE)
        "identifiant": "PERS_001"   (si type == VISAGE)
    }
    """
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'erreur': 'JSON invalide'}, status=400)

    type_det = payload.get('type', '').upper()
    if type_det not in ('MATRICULE', 'HUMAIN', 'VISAGE'):
        return JsonResponse({'erreur': 'Type de détection invalide'}, status=400)

    confiance = float(payload.get('confiance', 0.0))
    if not (0.0 <= confiance <= 1.0):
        return JsonResponse({'erreur': 'Confiance doit être entre 0 et 1'}, status=400)

    camera = None
    camera_id = payload.get('camera_id')
    if camera_id:
        try:
            camera = Camera.objects.get(pk=camera_id)
            camera.derniere_activite = timezone.now()
            camera.save(update_fields=['derniere_activite'])
        except Camera.DoesNotExist:
            pass

    detection = Detection.objects.create(
        camera=camera,
        type_detection=type_det,
        confiance=confiance,
        boite_englobante=payload.get('boite_englobante'),
        metadata=payload.get('metadata', {}),
    )

    # Données spécifiques selon le type
    if type_det == 'MATRICULE' and payload.get('plaque'):
        plaque = payload['plaque'].upper().strip()
        est_noire = payload.get('liste_noire', False)
        dm = DetectionMatricule.objects.create(
            detection=detection,
            numero_plaque=plaque,
            code_pays=payload.get('code_pays', 'CM'),
            est_liste_noire=est_noire,
            proprietaire=payload.get('proprietaire', ''),
        )
        if est_noire:
            Alerte.objects.create(
                detection=detection,
                niveau='CRIT',
                titre=f'Plaque suspecte : {plaque}',
                message=f'La plaque {plaque} figure sur la liste noire. Détectée par {camera.nom if camera else "caméra inconnue"}.',
            )
        elif confiance >= 0.9:
            Alerte.objects.create(
                detection=detection,
                niveau='INFO',
                titre=f'Nouvelle plaque : {plaque}',
                message=f'Matricule {plaque} détecté avec une confiance de {round(confiance*100)}%.',
            )

    elif type_det == 'VISAGE':
        identifiant = payload.get('identifiant', '')
        DetectionVisage.objects.create(
            detection=detection,
            identifiant_personne=identifiant,
            est_connu=bool(identifiant),
            age_estime=payload.get('age'),
            genre_estime=payload.get('genre', 'I'),
            port_masque=payload.get('masque', False),
        )

    elif type_det == 'HUMAIN':
        # Alerte si détection humaine en dehors des heures ouvrées
        heure = timezone.now().hour
        if heure < 6 or heure >= 22:
            Alerte.objects.create(
                detection=detection,
                niveau='ELEVE',
                titre='Présence humaine hors horaires',
                message=f'Individu détecté à {timezone.now().strftime("%H:%M")} par {camera.nom if camera else "caméra inconnue"}.',
            )

    return JsonResponse({
        'ok': True,
        'detection_id': detection.pk,
        'type': detection.type_detection,
        'horodatage': detection.horodatage.isoformat(),
    }, status=201)


@require_http_methods(['GET'])
def api_stats(request):
    debut_jour = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    data = Detection.objects.filter(horodatage__gte=debut_jour).aggregate(
        total=Count('id'),
        matricules=Count('id', filter=Q(type_detection='MATRICULE')),
        humains=Count('id', filter=Q(type_detection='HUMAIN')),
        visages=Count('id', filter=Q(type_detection='VISAGE')),
    )
    data['alertes_non_lues'] = Alerte.objects.filter(est_lue=False).count()
    data['cameras_actives'] = Camera.objects.filter(statut='ACTIF').count()
    return JsonResponse(data)
