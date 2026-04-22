# VGMS — Video Gateway Monitoring System

Système de détection et de surveillance vidéo intégrant la reconnaissance de **matricules**, la détection **d'humains** et de **visages**, avec une gateway vidéo centralisée.

---

## Stack technique

| Couche    | Technologie                          |
|-----------|--------------------------------------|
| Backend   | Django 4.2                           |
| Base de données | PostgreSQL (via psycopg2)      |
| Frontend  | HTML/CSS pur + JS vanilla            |
| Fonts     | Rajdhani, JetBrains Mono, DM Sans    |

---

## Installation

### 1. Cloner et préparer l'environnement

```bash
cd video_gateway
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

### 2. Configurer la base de données

Créer la base dans PostgreSQL :

```sql
CREATE DATABASE video_gateway_db;
CREATE USER vgms_user WITH PASSWORD 'votre_mdp';
GRANT ALL PRIVILEGES ON DATABASE video_gateway_db TO vgms_user;
```

Copier et remplir le fichier d'environnement :

```bash
cp .env.example .env
# Éditer .env avec vos identifiants PostgreSQL
```

### 3. Migrations et données de démo

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo_data        # Peuple avec 7 jours de données réalistes
```

### 4. Lancer le serveur

```bash
python manage.py runserver
```

Accéder à : http://127.0.0.1:8000

---

## API — Soumettre une détection

Endpoint pour les systèmes externes (gateway vidéo, scripts Python, etc.) :

```
POST /api/detection/
Content-Type: application/json
```

### Exemple — Matricule

```json
{
  "camera_id": 1,
  "type": "MATRICULE",
  "confiance": 0.94,
  "plaque": "LT-234-AA",
  "code_pays": "CM",
  "liste_noire": false
}
```

### Exemple — Visage

```json
{
  "camera_id": 2,
  "type": "VISAGE",
  "confiance": 0.87,
  "identifiant": "PERS_MBIDA_P",
  "age": 34,
  "genre": "M"
}
```

### Exemple — Humain

```json
{
  "camera_id": 3,
  "type": "HUMAIN",
  "confiance": 0.91,
  "boite_englobante": { "x": 320, "y": 140, "largeur": 120, "hauteur": 280 }
}
```

Réponse réussie (`201 Created`) :
```json
{
  "ok": true,
  "detection_id": 42,
  "type": "MATRICULE",
  "horodatage": "2025-01-15T14:32:17.241Z"
}
```

---

## Réinitialiser les données de démo

```bash
python manage.py seed_demo_data --effacer
```

---

## Structure du projet

```
video_gateway/
├── vgms/               Django project settings
├── core/               Application principale
│   ├── models.py       Camera, Detection, Alerte, …
│   ├── views.py        Dashboard, Caméras, Détections, Alertes, API
│   ├── urls.py
│   └── management/commands/seed_demo_data.py
├── templates/          HTML (base, dashboard, caméras, détections, alertes)
└── static/
    ├── css/vgms.css    Design system complet
    └── js/vgms.js      Interactivité
```
