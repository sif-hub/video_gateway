# VGMS - Video Gateway Monitoring System

Système de surveillance vidéo avancé avec détection de plaques d'immatriculation, reconnaissance de visages et détection de présence humaine.

## 🎯 Fonctionnalités

- 📹 **Gestion multi-caméras** - Ajoutez et gérez plusieurs flux vidéo
- 🔍 **Détection de plaques** - Reconnaissance de matricules avec OCR
- 😊 **Reconnaissance faciale** - Identification de visages et stockage
- 👤 **Détection humaine** - Alertes de présence avec horodatage
- ⚠️ **Système d'alertes** - Notifications en temps réel pour événements critiques
- 📊 **Tableau de bord** - Vue d'ensemble avec statistiques en direct
- 🎨 **Interface moderne** - Design responsive et intuitif
- 📱 **API REST** - Intégration facile avec systèmes externes

## 🚀 Installation

### Prérequis
- Python 3.8+
- pip
- PostgreSQL (ou SQLite pour développement)

### Démarrage rapide

```bash
# Cloner le repository
git clone https://github.com/your-username/video_gateway.git
cd video_gateway

# Créer un environnement virtuel
python3 -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt

# Appliquer les migrations
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Lancer le serveur
python manage.py runserver
```

L'application sera accessible sur `http://localhost:8000`

## 📁 Structure du Projet

```
video_gateway/
├── vgms/                 # Configuration Django
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/                 # Application principale
│   ├── models.py         # Modèles de données
│   ├── views.py          # Vues Django
│   ├── urls.py           # Routes
│   └── management/
│       └── commands/
│           └── seed_demo_data.py
├── templates/            # Templates HTML
├── static/               # Assets statiques (CSS, JS, images)
├── media/                # Fichiers uploadés
└── manage.py
```

## 🔌 API Endpoints

### Soumettre une détection
```bash
POST /api/detection/
Content-Type: application/json

{
  "camera_id": 1,
  "type": "MATRICULE",
  "confiance": 0.95,
  "metadata": {...},
  "plaque": "LT-234-AA"
}
```

### Récupérer les statistiques
```bash
GET /api/stats/
```

Retourne :
```json
{
  "total": 120,
  "matricules": 45,
  "humains": 30,
  "visages": 45,
  "alertes_non_lues": 3,
  "cameras_actives": 4
}
```

## 🎨 Personnalisation

### Thème
Modifiez les couleurs dans `static/css/vgms.css` :
```css
:root {
  --primary: #2563eb;
  --success: #10b981;
  --danger: #ef4444;
  /* ... */
}
```

### Paramètres
Éditez `vgms/settings.py` pour :
- Configuration de la base de données
- Paramètres de sécurité
- Répertoires de stockage

## 📊 Données de Démonstration

Charger des données de test :
```bash
python manage.py seed_demo_data
```

## 🔐 Sécurité

- Variables d'environnement pour les secrets (voir `.env.example`)
- CSRF protection activée
- Authentification utilisateur requise
- Validation des données

## 🛠️ Développement

### Exécuter les tests
```bash
python manage.py test
```

### Créer des migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### Collecter les fichiers statiques
```bash
python manage.py collectstatic
```

## 📝 Logs

Les logs sont enregistrés dans `*.log`

## 🤝 Contribution

Les contributions sont bienvenues ! Veuillez :
1. Fork le projet
2. Créer une branche feature (`git checkout -b feature/AmazingFeature`)
3. Commit vos changements (`git commit -m 'Add some AmazingFeature'`)
4. Push vers la branche (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT - voir le fichier LICENSE pour plus de détails.

## 👥 Auteur

**Video Gateway Team** - Système de surveillance vidéo intelligent

## ⚡ Performance

- Optimisé pour traiter 100+ détections/minute
- Support multi-threading pour les analyses parallèles
- Cache intelligent pour les opérations fréquentes
- Base de données optimisée avec indexes

## 🐛 Problèmes Connus

- La reconnaissance faciale nécessite de bonnes conditions d'éclairage
- Les plates avec des caractères spéciaux peuvent nécessiter un nettoyage

## 📮 Support

Pour toute question ou problème, ouvrez une issue sur GitHub.

---

**Dernière mise à jour:** 22 avril 2026
**Version:** 2.4.1
