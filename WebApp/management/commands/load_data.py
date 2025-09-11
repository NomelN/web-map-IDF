import csv
from django.conf import settings
from django.core.management.base import BaseCommand
from ...models import Localisation


class Command(BaseCommand):
    help = "Load data from communes d'iles de france labellisées villes et villages fleuris 2016"

    def handle(self, *args, **options):
        data_file = settings.BASE_DIR / 'data' / 'communes-dile-de-france-labellisees-villes-et-villages-fleuris-2016.csv'
        keys = (
            "mairie", "label_vvf", "adresse_2", "departement", "libgeo",
            "code_postal", "ville", "longitude", "latitude", "mairie",
                )

        records = []
        with open(data_file, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile, delimiter=";")

            for row in reader:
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

        # Clear existing data to avoid conflicts
        self.stdout.write('Clearing existing data...')
        Localisation.objects.all().delete()

        # add the data to the database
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
