from django.contrib import admin
from django.utils.html import format_html
from .models import Camera, Detection, DetectionMatricule, DetectionVisage, Alerte


@admin.register(Camera)
class CameraAdmin(admin.ModelAdmin):
    list_display = ['nom', 'emplacement', 'adresse_ip', 'statut_badge', 'fps', 'cree_le']
    list_filter = ['statut']
    search_fields = ['nom', 'emplacement', 'adresse_ip']
    readonly_fields = ['cree_le', 'derniere_activite']

    def statut_badge(self, obj):
        couleurs = {'ACTIF': '#22c55e', 'INACTIF': '#64748b', 'ERREUR': '#ef4444'}
        c = couleurs.get(obj.statut, '#64748b')
        return format_html(
            '<span style="color:{};font-weight:600;">● {}</span>', c, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


class DetectionMatriculeInline(admin.StackedInline):
    model = DetectionMatricule
    extra = 0


class DetectionVisageInline(admin.StackedInline):
    model = DetectionVisage
    extra = 0


@admin.register(Detection)
class DetectionAdmin(admin.ModelAdmin):
    list_display = ['id', 'type_badge', 'camera', 'confiance_display', 'horodatage', 'traitee']
    list_filter = ['type_detection', 'traitee', 'horodatage']
    search_fields = ['camera__nom', 'info_matricule__numero_plaque']
    readonly_fields = ['horodatage']
    inlines = [DetectionMatriculeInline, DetectionVisageInline]
    date_hierarchy = 'horodatage'

    def type_badge(self, obj):
        couleurs = {
            'MATRICULE': ('#dbeafe', '#1d4ed8'),
            'HUMAIN': ('#dcfce7', '#15803d'),
            'VISAGE': ('#fef3c7', '#b45309'),
        }
        bg, fg = couleurs.get(obj.type_detection, ('#f1f5f9', '#334155'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;">{}</span>',
            bg, fg, obj.type_detection
        )
    type_badge.short_description = 'Type'

    def confiance_display(self, obj):
        pct = obj.confiance_pct
        c = '#22c55e' if pct >= 90 else '#f59e0b' if pct >= 70 else '#ef4444'
        return format_html('<span style="color:{};">{:.1f}%</span>', c, pct)
    confiance_display.short_description = 'Confiance'


@admin.register(Alerte)
class AlerteAdmin(admin.ModelAdmin):
    list_display = ['titre', 'niveau_badge', 'est_lue', 'cree_le']
    list_filter = ['niveau', 'est_lue']
    search_fields = ['titre', 'message']
    readonly_fields = ['cree_le']
    actions = ['marquer_lues']

    def niveau_badge(self, obj):
        couleurs = {
            'INFO': ('#dbeafe', '#1d4ed8'),
            'AVERT': ('#fef3c7', '#b45309'),
            'ELEVE': ('#fee2e2', '#dc2626'),
            'CRIT': ('#4c0519', '#fb7185'),
        }
        bg, fg = couleurs.get(obj.niveau, ('#f1f5f9', '#334155'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;">{}</span>',
            bg, fg, obj.get_niveau_display()
        )
    niveau_badge.short_description = 'Niveau'

    def marquer_lues(self, request, queryset):
        queryset.update(est_lue=True)
        self.message_user(request, f'{queryset.count()} alerte(s) marquée(s) comme lues.')
    marquer_lues.short_description = 'Marquer comme lues'
