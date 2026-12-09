import csv
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from ...models import Localisation


# Noms de colonnes du fichier villes_idf_label_vvf.csv -> noms utilisés par la commande
COLUMN_ALIASES = {
    'organisme': 'mairie',
    'rue_2': 'adresse_2',
    'code_departement': 'departement',
    'cp': 'code_postal',
    'geocode2': 'wgs84',
}
REQUIRED_COLUMNS = {'mairie', 'label_vvf', 'adresse_2', 'departement', 'code_postal', 'ville', 'wgs84'}
VALID_LABELS = {'1 fleur', '2 fleurs', '3 fleurs', '4 fleurs'}


class Command(BaseCommand):
    help = (
        "Charge les communes d'Île-de-France labellisées villes et villages fleuris "
        "depuis un fichier CSV. Remplace toutes les communes existantes."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'csv_path', nargs='?',
            default=str(settings.BASE_DIR / 'data' / 'villes_idf_label_vvf.csv'),
            help='Chemin du fichier CSV (par défaut : data/villes_idf_label_vvf.csv)',
        )

    def handle(self, *args, **options):
        data_file = options['csv_path']
        keys = (
            "mairie", "label_vvf", "adresse_2", "departement",
            "code_postal", "ville", "longitude", "latitude",
        )

        records = []
        try:
            csvfile = open(data_file, 'r', encoding='utf-8-sig')
        except OSError as error:
            raise CommandError(f'Fichier illisible : {error}')

        with csvfile:
            reader = csv.DictReader(csvfile, delimiter=";")
            columns = {COLUMN_ALIASES.get(name, name) for name in reader.fieldnames or []}
            missing = REQUIRED_COLUMNS - columns
            if missing:
                raise CommandError(f'Colonnes manquantes dans le fichier : {", ".join(sorted(missing))}')

            for row in reader:
                row = {COLUMN_ALIASES.get(name, name): value for name, value in row.items()}
                latitude, longitude = map(float, row['wgs84'].split(','))
                row['latitude'] = latitude
                row['longitude'] = longitude
                
                # Convert code_postal to integer
                row['code_postal'] = int(float(row['code_postal']))
                
                # Convert departement to integer (extract first 2 digits)
                row['departement'] = int(float(row['departement']))
                
                # Clean ville name - remove all variations of CEDEX
                ville = row['ville']
                ville = ville.replace(' CEDEX', '').replace(' Cedex', '').replace(' cedex', '')
                ville = ville.replace('CEDEX ', '').replace('Cedex ', '').replace('cedex ', '')
                ville = ville.replace('CEDEX', '').replace('Cedex', '').replace('cedex', '')
                row['ville'] = ville.strip()
                
                records.append({k: row[k] for k in keys})

        unknown = {r['label_vvf'] for r in records} - VALID_LABELS
        if unknown:
            raise CommandError(f'Niveaux inconnus dans le fichier : {", ".join(sorted(unknown))}')

        # Remove duplicates based on ville + code_postal combination
        unique_records = {}
        for record in records:
            key = (record['ville'], record['code_postal'])
            if key not in unique_records:
                unique_records[key] = record
            else:
                # Keep the record with better quality (longer address or more specific data)
                existing = unique_records[key]
                if len(record['adresse_2']) > len(existing['adresse_2']):
                    unique_records[key] = record

        # Tout ou rien : une erreur en cours de chargement ne doit pas vider la base
        with transaction.atomic():
            self.stdout.write('Clearing existing data...')
            Localisation.objects.all().delete()

            self.stdout.write(f'Loading {len(unique_records)} unique records...')
            for record in unique_records.values():
                Localisation.objects.create(
                    mairie=record['mairie'],
                    ville=record['ville'],
                    adresse=record['adresse_2'],
                    code_postal=record['code_postal'],
                    departement=record['departement'],
                    longitude=record['longitude'],
                    latitude=record['latitude'],
                    label_vvf=record['label_vvf'],
                )
        
        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {len(unique_records)} localisations'))
