from django.urls import path
from . import views

urlpatterns = [
    path('', views.tableau_de_bord, name='dashboard'),

    # Caméras
    path('cameras/', views.liste_cameras, name='cameras'),
    path('cameras/creer/', views.creer_camera, name='creer_camera'),
    path('cameras/<int:pk>/modifier/', views.modifier_camera, name='modifier_camera'),
    path('cameras/<int:pk>/supprimer/', views.supprimer_camera, name='supprimer_camera'),
    path('cameras/<int:pk>/toggle/', views.toggle_camera, name='toggle_camera'),

    # Détections
    path('detections/', views.liste_detections, name='detections'),
    path('detections/<int:pk>/', views.detail_detection, name='detection_detail'),

    # Alertes
    path('alertes/', views.liste_alertes, name='alertes'),
    path('alertes/<int:pk>/lue/', views.marquer_alerte_lue, name='marquer_lue'),
    path('alertes/tout-lire/', views.tout_marquer_lu, name='tout_marquer_lu'),

    # API
    path('api/detection/', views.api_soumettre_detection, name='api_detection'),
    path('api/stats/', views.api_stats, name='api_stats'),
]
