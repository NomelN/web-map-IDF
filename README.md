# web-map-IDF
This is a web application to represent all the flowery towns of Ile-de-France on an interactive map.

## Lancer le projet

Il faut **Python 3.12**. Avec Python 3.14 ou plus récent, la version de Django du projet fait planter des pages de l'administration.

Toutes les commandes se lancent depuis le dossier du projet.

### Première installation

1. Créer et activer l'environnement virtuel, puis installer les dépendances :

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Créer le fichier de configuration `.env` (uniquement s'il n'existe pas déjà) :

   ```bash
   cp -n .env.example .env
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

   Ouvrir `.env` et coller la clé affichée après `SECRET_KEY=`.

3. Créer la base de données et charger les communes :

   ```bash
   python manage.py migrate
   python manage.py load_data
   ```

4. Créer un compte administrateur :

   ```bash
   python manage.py createsuperuser
   ```

### Les fois suivantes

```bash
source .venv/bin/activate
python manage.py runserver
```

- Carte : http://127.0.0.1:8000/
- Liste et recherche : http://127.0.0.1:8000/list/
- Statistiques : http://127.0.0.1:8000/stats/
- Administration : http://127.0.0.1:8000/admin/

`Ctrl+C` arrête le serveur.

## Configuration (`.env`)

| Variable | Rôle | En local |
|---|---|---|
| `SECRET_KEY` | Clé secrète de Django, obligatoire | une clé générée |
| `DEBUG` | Affiche le détail des erreurs | `True` |
| `ALLOWED_HOSTS` | Noms de domaine autorisés, séparés par des virgules | vide |

Le fichier `.env` et la base `db.sqlite3` ne sont pas versionnés : ne pas les ajouter à Git.

En production, mettre `DEBUG=False`, une clé différente et le nom de domaine dans `ALLOWED_HOSTS`. Les fichiers statiques de l'administration doivent alors être servis par l'hébergeur. Le site doit être en HTTPS pour que « Autour de moi » et la géolocalisation fonctionnent.

## En cas de problème

| Symptôme | Solution |
|---|---|
| `KeyError: 'SECRET_KEY'` | Le fichier `.env` manque, voir l'étape 2. |
| `The SECRET_KEY setting must not be empty` | Remplir `SECRET_KEY=` dans `.env`. |
| `No module named 'django'` | Activer l'environnement : `source .venv/bin/activate`. |
| `no such table` | Lancer `python manage.py migrate`. |
| La carte n'a aucun marqueur | Lancer `python manage.py load_data`. |
| Erreur 500 dans l'administration, `'super' object has no attribute 'dicts'` | `.venv` utilise un Python trop récent : `deactivate`, `rm -rf .venv`, puis refaire l'étape 1. |
| Le port 8000 est occupé | `python manage.py runserver 8001` |
| Mot de passe administrateur oublié | `python manage.py changepassword <identifiant>` |

**Attention :** `load_data` efface toutes les communes avant de recharger un fichier CSV. Les modifications faites dans l'administration sont perdues. Sans argument, il lit `data/villes_idf_label_vvf.csv` ; pour un autre fichier : `python manage.py load_data chemin/du/fichier.csv`. En cas d'erreur dans le fichier, rien n'est modifié. Avant de recharger, sauvegarder la base : `cp db.sqlite3 db.sqlite3.sauvegarde`.

## Idées de fonctionnalités


  Interface utilisateur

  - Barre de recherche avancée : Autocomplétion, recherche par code postal, filtres multiples
  - Statistiques en temps réel : Dashboard avec nombre de villes par nombre de fleurs
  - Vue liste/grille : Alternative à la vue carte pour parcourir les villes
  - Mode sombre/clair : Toggle pour l'interface utilisateur

  Fonctionnalités cartographiques

  - Layers de carte : Satellite, terrain, OpenStreetMap
  - Zones/régions : Affichage des contours des départements
  - Heatmap : Visualisation de la densité des villes fleuries
  - Itinéraires : Calcul d'itinéraires entre plusieurs villes fleuries
  - Géolocalisation : "Trouver les villes fleuries près de moi"

  Données et contenu

  - Photos des villes : Intégration d'images pour chaque localisation
  - Informations détaillées : Population, histoire, services touristiques
  - Données historiques : Évolution du label au fil des années
  - Export de données : CSV, PDF, JSON des résultats de recherche

  Fonctionnalités sociales

  - Système de favoris : Marquer ses villes préférées
  - Commentaires/notes : Avis des visiteurs
  - Partage : URLs partageable pour des villes/recherches spécifiques

  Outils d'administration

  - Interface d'administration : CRUD pour gérer les données
  - Import/export : Mise à jour des données depuis fichiers CSV
  - Statistiques d'usage : Analytics de l'application
  

![Logo_Villes_et_villages_fleuris svg](https://github.com/NomelN/web-map-IDF/assets/61651276/a5f39a5c-eba5-429b-8644-f38a6df024e6)
