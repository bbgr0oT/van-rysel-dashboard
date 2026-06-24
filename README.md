# Van Rysel Roubaix — Performance Dashboard

Tableau de bord de prédiction de performance pour l'équipe continentale Van Rysel Roubaix.
Construit avec HTML/JS/Chart.js côté front, Python côté scraping, GitHub Actions pour l'automatisation.

## Structure du repo


```
van-rysel-dashboard/
│
├── index.html                        # Dashboard principal (déployer sur GitHub Pages)
│
├── scraper.py                        # Scraper Python (roster + calendrier)
│
├── data/
│   ├── roster.json                   # Liste des coureurs (auto-mis à jour)
│   ├── races.json                    # Calendrier des courses (auto-mis à jour)
│   └── metadata.json                 # Infos de dernière mise à jour
│
└── .github/
    └── workflows/
        └── update-data.yml           # Cron GitHub Actions (tous les lundis 8h)
```

## Mise en route

### 1. Cloner et tester le scraper

```bash
git clone https://github.com/TON_PSEUDO/van-rysel-dashboard.git
cd van-rysel-dashboard

pip install requests beautifulsoup4

python scraper.py               # Tout mettre à jour
python scraper.py --roster      # Roster seulement
python scraper.py --races       # Courses seulement
python scraper.py --year 2026   # Saison spécifique
```

### 2. Déployer sur GitHub Pages

1. Crée le repo sur github.com (Public)
2. Upload tous les fichiers
3. Settings → Pages → Source: `main` branch → `/root`
4. URL disponible sous 2 minutes : `https://TON_PSEUDO.github.io/van-rysel-dashboard`

### 3. Activer l'automatisation

Le fichier `.github/workflows/update-data.yml` est déjà configuré.
Il tourne automatiquement **tous les lundis à 8h** et commit les nouvelles données si elles ont changé.

Tu peux aussi le déclencher manuellement :
- GitHub → onglet Actions → "Mise à jour données Van Rysel" → "Run workflow"

## Fonctionnement du scraper

```
Chaque lundi
    ↓
GitHub Actions lance scraper.py
    ↓
Tente ProCyclingStats (roster + programme équipe)
    ↓ si 403
Fallback sur données intégrées (roster 2026 complet)
    ↓
Génère data/roster.json + data/races.json + data/metadata.json
    ↓
Valide les JSON (≥5 coureurs, pas d'erreur de parsing)
    ↓
Git commit + push si changement
    ↓
GitHub Pages sert les nouveaux fichiers automatiquement
```

## Ajouter l'API Strava

Voir `STRAVA_SETUP.md` pour la procédure complète OAuth 2.0.
Une fois configurée, le dashboard récupère les vraies données de puissance
et calcule CTL/ATL/TSB en temps réel.

## Données en fallback

Le scraper embarque les données 2026 réelles (sources : LNC Pro, NordSports, PCS) :

**Coureurs (12)** : Årnes, Avoine, Capron, Hardouin, Heremans, Huck, Jarnet, Molly, Oosterlinck, Raugel, Tendon, Théot

**Courses (8)** : Étoile de Bessèges, Tour de la Provence, Paris–Roubaix, GP de Denain, 4 Jours de Dunkerque, Tour de Wallonie, Paris–Tours, Chrono des Nations

## Technologies

| Couche | Outil |
|--------|-------|
| Frontend | HTML + Chart.js |
| Scraping | Python 3 + BeautifulSoup4 |
| Automatisation | GitHub Actions |
| Déploiement | GitHub Pages |
| Données live (étape 2) | Strava API + OpenWeatherMap |
| Backend avancé (étape 4) | FastAPI + fitparse |
