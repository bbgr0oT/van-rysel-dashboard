"""
Van Rysel Roubaix — Scraper automatique
Génère roster.json et races.json à partir de sources publiques.

Sources :
  - Roster  : ProCyclingStats (fallback: données statiques si 403)
  - Courses : ProCyclingStats calendrier UCI Continental
  - Stats   : FirstCycling pour résultats individuels

Usage :
  python scraper.py              # scrape tout
  python scraper.py --roster     # roster seulement
  python scraper.py --races      # courses seulement
"""

import requests
from bs4 import BeautifulSoup
import json
import argparse
import time
import re
from datetime import datetime, timedelta
from pathlib import Path

# ── CONFIG ──────────────────────────────────────────────────────────────────

PCS_TEAM_URL    = "https://www.procyclingstats.com/team/van-rysel-roubaix-{year}"
PCS_RACES_URL   = "https://www.procyclingstats.com/team/van-rysel-roubaix-{year}/program"
OUTPUT_DIR      = Path("data")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Referer": "https://www.google.com/",
}

# Données de fallback — roster 2026 réel (sources : LNC, NordSports, PCS)
# Mis à jour si le scraping réussit, utilisé tel quel sinon.
ROSTER_FALLBACK = [
    {
        "id": "daniel-arnes",
        "nom": "Daniel Årnes",
        "prenom": "Daniel",
        "nom_famille": "Årnes",
        "nationalite": "NOR",
        "age": 26,
        "specialite": "puncheur",
        "profils_course": ["semi_montagne", "semi_classique"],
        "ftp_estime": 310,
        "pcs_slug": "daniel-arnes",
        "strava_id": None,
    },
    {
        "id": "kevin-avoine",
        "nom": "Kévin Avoine",
        "prenom": "Kévin",
        "nom_famille": "Avoine",
        "nationalite": "FRA",
        "age": 28,
        "specialite": "echappee",
        "profils_course": ["plat_pave", "semi_classique"],
        "ftp_estime": 295,
        "pcs_slug": "kevin-avoine",
        "strava_id": None,
    },
    {
        "id": "remi-capron",
        "nom": "Rémi Capron",
        "prenom": "Rémi",
        "nom_famille": "Capron",
        "nationalite": "FRA",
        "age": 26,
        "specialite": "rouleur",
        "profils_course": ["plat_pave", "contre_la_montre"],
        "ftp_estime": 300,
        "pcs_slug": "remi-capron",
        "strava_id": None,
    },
    {
        "id": "louis-hardouin",
        "nom": "Louis Hardouin",
        "prenom": "Louis",
        "nom_famille": "Hardouin",
        "nationalite": "FRA",
        "age": 25,
        "specialite": "puncheur",
        "profils_course": ["plat_pave", "semi_classique"],
        "ftp_estime": 290,
        "pcs_slug": "louis-hardouin",
        "strava_id": None,
    },
    {
        "id": "joppe-heremans",
        "nom": "Joppe Heremans",
        "prenom": "Joppe",
        "nom_famille": "Heremans",
        "nationalite": "BEL",
        "age": 23,
        "specialite": "sprinteur_classique",
        "profils_course": ["plat_pave", "semi_classique", "sprint"],
        "ftp_estime": 305,
        "pcs_slug": "joppe-heremans",
        "strava_id": None,
    },
    {
        "id": "leandre-huck",
        "nom": "Léandre Huck",
        "prenom": "Léandre",
        "nom_famille": "Huck",
        "nationalite": "FRA",
        "age": 22,
        "specialite": "echappee",
        "profils_course": ["plat_pave", "semi_classique"],
        "ftp_estime": 285,
        "pcs_slug": "leandre-huck",
        "strava_id": None,
    },
    {
        "id": "maxime-jarnet",
        "nom": "Maxime Jarnet",
        "prenom": "Maxime",
        "nom_famille": "Jarnet",
        "nationalite": "FRA",
        "age": 27,
        "specialite": "echappee",
        "profils_course": ["semi_montagne", "semi_classique"],
        "ftp_estime": 298,
        "pcs_slug": "maxime-jarnet",
        "strava_id": None,
    },
    {
        "id": "kenny-molly",
        "nom": "Kenny Molly",
        "prenom": "Kenny",
        "nom_famille": "Molly",
        "nationalite": "BEL",
        "age": 30,
        "specialite": "classique",
        "profils_course": ["plat_pave", "semi_classique", "pave"],
        "ftp_estime": 315,
        "pcs_slug": "kenny-molly",
        "strava_id": None,
    },
    {
        "id": "joes-oosterlinck",
        "nom": "Joes Oosterlinck",
        "prenom": "Joes",
        "nom_famille": "Oosterlinck",
        "nationalite": "BEL",
        "age": 24,
        "specialite": "sprinteur",
        "profils_course": ["plat_pave", "sprint"],
        "ftp_estime": 308,
        "pcs_slug": "joes-oosterlinck",
        "strava_id": None,
    },
    {
        "id": "antoine-raugel",
        "nom": "Antoine Raugel",
        "prenom": "Antoine",
        "nom_famille": "Raugel",
        "nationalite": "FRA",
        "age": 28,
        "specialite": "classique",
        "profils_course": ["plat_pave", "pave", "semi_classique"],
        "ftp_estime": 320,
        "pcs_slug": "antoine-raugel",
        "strava_id": None,
    },
    {
        "id": "arnaud-tendon",
        "nom": "Arnaud Tendon",
        "prenom": "Arnaud",
        "nom_famille": "Tendon",
        "nationalite": "SUI",
        "age": 23,
        "specialite": "polyvalent",
        "profils_course": ["semi_montagne", "semi_classique", "pave"],
        "ftp_estime": 302,
        "pcs_slug": "arnaud-tendon",
        "strava_id": None,
    },
    {
        "id": "killian-theot",
        "nom": "Killian Théot",
        "prenom": "Killian",
        "nom_famille": "Théot",
        "nationalite": "FRA",
        "age": 24,
        "specialite": "sprinteur_classique",
        "profils_course": ["plat_pave", "sprint", "semi_classique"],
        "ftp_estime": 312,
        "pcs_slug": "killian-theot",
        "strava_id": None,
    },
]

# Courses UCI Continental 2026 — profils réels
RACES_FALLBACK = [
    {
        "id": "etoile-bessèges-2026",
        "nom": "Étoile de Bessèges",
        "date_debut": "2026-02-04",
        "date_fin": "2026-02-08",
        "categorie": "2.1",
        "pays": "FRA",
        "ville_depart": "Bessèges",
        "ville_arrivee": "Bessèges",
        "distance_km": 650,
        "denivele_m": 8200,
        "paves": False,
        "profil": "semi_montagne",
        "importance": 3,
        "pcs_slug": "etoile-de-bessèges",
    },
    {
        "id": "tour-provence-2026",
        "nom": "Tour de la Provence",
        "date_debut": "2026-02-12",
        "date_fin": "2026-02-15",
        "categorie": "2.1",
        "pays": "FRA",
        "ville_depart": "Berre-l'Étang",
        "ville_arrivee": "Manosque",
        "distance_km": 610,
        "denivele_m": 9500,
        "paves": False,
        "profil": "semi_montagne",
        "importance": 3,
        "pcs_slug": "tour-de-la-provence",
    },
    {
        "id": "paris-roubaix-2026",
        "nom": "Paris–Roubaix",
        "date_debut": "2026-04-12",
        "date_fin": "2026-04-12",
        "categorie": "1.UWT",
        "pays": "FRA",
        "ville_depart": "Compiègne",
        "ville_arrivee": "Roubaix",
        "distance_km": 257,
        "denivele_m": 1200,
        "paves": True,
        "secteurs_paves": 29,
        "km_paves": 54.5,
        "profil": "plat_pave",
        "importance": 10,
        "pcs_slug": "paris-roubaix",
    },
    {
        "id": "gp-denain-2026",
        "nom": "GP de Denain",
        "date_debut": "2026-04-16",
        "date_fin": "2026-04-16",
        "categorie": "1.1",
        "pays": "FRA",
        "ville_depart": "Denain",
        "ville_arrivee": "Denain",
        "distance_km": 197,
        "denivele_m": 800,
        "paves": True,
        "secteurs_paves": 5,
        "km_paves": 8.0,
        "profil": "semi_classique",
        "importance": 6,
        "pcs_slug": "gp-de-denain",
    },
    {
        "id": "4-jours-dunkerque-2026",
        "nom": "4 Jours de Dunkerque",
        "date_debut": "2026-05-06",
        "date_fin": "2026-05-10",
        "categorie": "2.1",
        "pays": "FRA",
        "ville_depart": "Dunkerque",
        "ville_arrivee": "Dunkerque",
        "distance_km": 850,
        "denivele_m": 4200,
        "paves": False,
        "profil": "plat_pave",
        "importance": 7,
        "pcs_slug": "4-jours-de-dunkerque",
    },
    {
        "id": "tour-wallonie-2026",
        "nom": "Tour de Wallonie",
        "date_debut": "2026-07-27",
        "date_fin": "2026-07-31",
        "categorie": "2.1",
        "pays": "BEL",
        "ville_depart": "Liège",
        "ville_arrivee": "Liège",
        "distance_km": 830,
        "denivele_m": 11000,
        "paves": False,
        "profil": "semi_montagne",
        "importance": 6,
        "pcs_slug": "tour-de-wallonie",
    },
    {
        "id": "paris-tours-2026",
        "nom": "Paris–Tours",
        "date_debut": "2026-10-04",
        "date_fin": "2026-10-04",
        "categorie": "1.Pro",
        "pays": "FRA",
        "ville_depart": "Paris",
        "ville_arrivee": "Tours",
        "distance_km": 213,
        "denivele_m": 1800,
        "paves": False,
        "profil": "semi_classique",
        "importance": 7,
        "pcs_slug": "paris-tours",
    },
    {
        "id": "chrono-nations-2026",
        "nom": "Chrono des Nations",
        "date_debut": "2026-10-11",
        "date_fin": "2026-10-11",
        "categorie": "1.1",
        "pays": "FRA",
        "ville_depart": "Les Herbiers",
        "ville_arrivee": "Les Herbiers",
        "distance_km": 44,
        "denivele_m": 380,
        "paves": False,
        "profil": "contre_la_montre",
        "importance": 5,
        "pcs_slug": "chrono-des-nations",
    },
]


# ── HELPERS ──────────────────────────────────────────────────────────────────

def get_page(url, retries=3, delay=2):
    """GET avec retries et délai poli."""
    for i in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            if r.status_code == 200:
                return BeautifulSoup(r.text, "html.parser")
            print(f"  ⚠️  {url} → HTTP {r.status_code}")
            time.sleep(delay)
        except Exception as e:
            print(f"  ❌ Erreur réseau : {e}")
            time.sleep(delay * 2)
    return None


def save_json(data, filename):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  ✅ Sauvegardé : {path} ({len(data)} entrées)")


# ── SCRAPER ROSTER ────────────────────────────────────────────────────────────

def scrape_roster(year=None):
    """
    Tente de scraper le roster sur ProCyclingStats.
    Fallback sur les données statiques si 403/timeout.
    """
    if year is None:
        year = datetime.now().year

    print(f"\n🔍 Scraping roster {year}...")
    url = PCS_TEAM_URL.format(year=year)
    soup = get_page(url)

    if soup:
        # PCS structure : ul.list.pad2 > li > a[href="/rider/..."]
        riders_raw = soup.select("ul.list.pad2 li a[href*='/rider/']")

        if riders_raw:
            print(f"  ✅ PCS : {len(riders_raw)} coureurs trouvés")
            roster = []
            for a in riders_raw:
                slug = a["href"].split("/rider/")[-1].rstrip("/")
                nom_complet = a.text.strip()
                parts = nom_complet.split(" ", 1)
                prenom = parts[0].title() if parts else ""
                nom_f = parts[1].title() if len(parts) > 1 else ""

                roster.append({
                    "id": slug,
                    "nom": nom_complet,
                    "prenom": prenom,
                    "nom_famille": nom_f,
                    "nationalite": "???",  # PCS ne donne pas la nationalité ici
                    "age": None,
                    "specialite": "inconnu",
                    "profils_course": [],
                    "ftp_estime": 295,
                    "pcs_slug": slug,
                    "strava_id": None,
                })

            # Enrichit avec les données statiques si le coureur est connu
            fallback_index = {r["pcs_slug"]: r for r in ROSTER_FALLBACK}
            for r in roster:
                if r["pcs_slug"] in fallback_index:
                    known = fallback_index[r["pcs_slug"]]
                    r.update({k: v for k, v in known.items() if r.get(k) in (None, "???", "inconnu", [])})

            return roster

    # Fallback
    print(f"  ⚠️  PCS inaccessible — utilisation des données intégrées ({len(ROSTER_FALLBACK)} coureurs)")
    return ROSTER_FALLBACK


# ── SCRAPER COURSES ───────────────────────────────────────────────────────────

def scrape_races(year=None):
    """
    Tente de scraper le programme de l'équipe sur PCS.
    Fallback sur les données statiques enrichies.
    """
    if year is None:
        year = datetime.now().year

    print(f"\n🔍 Scraping calendrier {year}...")
    url = PCS_RACES_URL.format(year=year)
    soup = get_page(url)

    if soup:
        # PCS programme : tableau avec colonnes Date / Course / Cat / ...
        rows = soup.select("table.basic tr")
        if len(rows) > 1:
            print(f"  ✅ PCS : {len(rows)-1} courses trouvées")
            races = []
            for row in rows[1:]:
                cols = row.find_all("td")
                if len(cols) < 3:
                    continue
                date_str = cols[0].text.strip()
                nom_a = cols[1].find("a")
                nom = nom_a.text.strip() if nom_a else cols[1].text.strip()
                slug = nom_a["href"].split("/")[-1] if nom_a else ""
                cat = cols[2].text.strip() if len(cols) > 2 else ""

                # Parse date DD/MM → YYYY-MM-DD
                try:
                    d = datetime.strptime(f"{date_str}/{year}", "%d/%m/%Y")
                    date_iso = d.strftime("%Y-%m-%d")
                except ValueError:
                    date_iso = f"{year}-01-01"

                paves = any(k in nom.lower() for k in ["roubaix", "denain", "gent", "flandres", "nieuwsblad"])
                races.append({
                    "id": slug or nom.lower().replace(" ", "-").replace("–", "-"),
                    "nom": nom,
                    "date_debut": date_iso,
                    "date_fin": date_iso,
                    "categorie": cat,
                    "pays": "???",
                    "paves": paves,
                    "profil": "pave" if paves else "inconnu",
                    "importance": 10 if "roubaix" in nom.lower() else 5,
                    "pcs_slug": slug,
                })
            return races

    print(f"  ⚠️  PCS inaccessible — utilisation du calendrier intégré ({len(RACES_FALLBACK)} courses)")
    return RACES_FALLBACK


# ── ENRICHISSEMENT ────────────────────────────────────────────────────────────

def enrichir_avec_meteo(races):
    """
    Ajoute un champ meteo_disponible selon si la course est dans les 5 prochains jours.
    (La météo réelle est fetchée côté dashboard au moment voulu.)
    """
    today = datetime.now().date()
    for race in races:
        try:
            race_date = datetime.strptime(race["date_debut"], "%Y-%m-%d").date()
            delta = (race_date - today).days
            race["jours_avant"] = delta
            race["meteo_disponible"] = 0 <= delta <= 5
        except ValueError:
            race["jours_avant"] = None
            race["meteo_disponible"] = False
    return races


def generer_metadata(roster, races):
    """Génère un fichier metadata.json avec les infos de dernière mise à jour."""
    return {
        "derniere_mise_a_jour": datetime.now().isoformat(),
        "saison": datetime.now().year,
        "nb_coureurs": len(roster),
        "nb_courses": len(races),
        "source_roster": "ProCyclingStats (avec fallback données intégrées)",
        "source_courses": "ProCyclingStats + données manuelles enrichies",
        "prochaine_course": next(
            (r["nom"] for r in sorted(races, key=lambda r: r["date_debut"])
             if r.get("jours_avant", -1) >= 0),
            None
        ),
    }


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Scraper Van Rysel Roubaix")
    parser.add_argument("--roster", action="store_true", help="Scrape uniquement le roster")
    parser.add_argument("--races",  action="store_true", help="Scrape uniquement les courses")
    parser.add_argument("--year",   type=int, default=None, help="Saison (défaut : année courante)")
    args = parser.parse_args()

    do_all = not args.roster and not args.races

    roster = scrape_roster(args.year) if (args.roster or do_all) else []
    races  = scrape_races(args.year)  if (args.races  or do_all) else []

    if races:
        races = enrichir_avec_meteo(races)

    if roster:
        save_json(roster, "roster.json")
    if races:
        save_json(races, "races.json")
    if do_all:
        meta = generer_metadata(roster, races)
        save_json(meta, "metadata.json")
        print(f"\n📊 Résumé : {meta['nb_coureurs']} coureurs · {meta['nb_courses']} courses")

    print("\n✅ Terminé !")


if __name__ == "__main__":
    main()
