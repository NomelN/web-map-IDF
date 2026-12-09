import csv
import math
import unicodedata
import re
from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.core.paginator import Paginator
from django.db.models import Count
import folium
from .models import Localisation
from folium.plugins import FastMarkerCluster, Fullscreen, LocateControl

def _normalize(text):
    """Ignore la casse, les accents, les tirets et les apostrophes."""
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()


DEPARTEMENTS = {
    75: 'Paris', 77: 'Seine-et-Marne', 78: 'Yvelines', 91: 'Essonne',
    92: 'Hauts-de-Seine', 93: 'Seine-Saint-Denis', 94: 'Val-de-Marne', 95: "Val-d'Oise",
}


def _apply_filters(request, localisations):
    """Filtre par nombre de fleurs et par département (?fleurs=...&departement=...)."""
    # Tri inversé : de « 4 fleurs » à « 1 fleur »
    labels = sorted(set(Localisation.objects.values_list('label_vvf', flat=True)), reverse=True)
    codes = sorted(set(Localisation.objects.values_list('departement', flat=True)))
    departements = [(str(code), DEPARTEMENTS.get(code, '')) for code in codes]

    # Les valeurs inconnues sont ignorées
    active = {}
    fleurs = request.GET.get('fleurs', '')
    if fleurs in labels:
        localisations = localisations.filter(label_vvf=fleurs)
        active['fleurs'] = fleurs
    departement = request.GET.get('departement', '')
    if departement in dict(departements):
        localisations = localisations.filter(departement=int(departement))
        active['departement'] = departement

    context = {
        'labels': labels,
        'departements': departements,
        'fleurs': active.get('fleurs', ''),
        'departement': active.get('departement', ''),
        'filter_query': urlencode(active),
    }
    return localisations, context


def _distance_km(lat1, lon1, lat2, lon2):
    """Distance à vol d'oiseau entre deux points (formule de haversine)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def _read_position(data):
    """Renvoie [latitude, longitude] arrondies à environ 100 m, ou None si invalides."""
    try:
        latitude, longitude = float(data['latitude']), float(data['longitude'])
    except (KeyError, ValueError):
        return None
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return None
    return [round(latitude, 3), round(longitude, 3)]


# Create your views here.
def index(request):
    localisations, filters = _apply_filters(request, Localisation.objects.all())

    # Commune choisie depuis la liste (?commune=<id>)
    commune_id = request.GET.get('commune', '')
    selected = next((loc for loc in localisations if str(loc.pk) == commune_id), None)

    # Carte centrée sur la commune choisie, sinon sur Paris
    m = folium.Map(
        location=[selected.latitude, selected.longitude] if selected else [48.866667, 2.333333],
        zoom_start=15 if selected else 12,
        # Plan IGN (Géoplateforme) : gratuit, sans clé API
        tiles=(
            'https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0'
            '&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&FORMAT=image/png'
            '&TILEMATRIXSET=PM&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}'
        ),
        attr='&copy; IGN - Géoplateforme',
    )

    # Add controls
    Fullscreen().add_to(m)
    LocateControl().add_to(m)

    # Create a FastMarkerCluster and add it to the map
    marker_cluster = FastMarkerCluster(data=[]).add_to(m)

    # Add markers
    for localisation in localisations:
        # Create popup content with improved style
        popup_content = f"""
        <div style='font-family: Arial, sans-serif; padding: 10px;'>
            <h3 style='color: #2c3e50; font-weight: bold; margin-bottom: 4px;'>{localisation.ville}</h3>
            <p style='margin: 0 0 10px 0; color: #6c757d; font-size: 12px;'>🌸 {localisation.label_vvf}</p>
            <p style='margin: 5px 0;'><strong>Adresse:</strong> {localisation.adresse}</p>
            <p style='margin: 5px 0;'><strong>Code postal:</strong> {localisation.code_postal}</p>
            <p style='margin: 5px 0;'><strong>Département:</strong> {localisation.departement}</p>
        </div>
        """
        
        # Select icon based on label
        if localisation.label_vvf == "4 fleurs":
            icon = folium.Icon(color='green', icon='info-sign')
        elif localisation.label_vvf == "3 fleurs":
            icon = folium.Icon(color='orange', icon='info-sign')
        elif localisation.label_vvf == "2 fleurs":
            icon = folium.Icon(color='purple', icon='info-sign')
        else:
            icon = folium.Icon(color='darkgreen', icon='info-sign')

        # Add marker. La commune choisie reste hors des regroupements, fiche ouverte
        is_selected = selected is not None and localisation.pk == selected.pk
        folium.Marker(
            location=[localisation.latitude, localisation.longitude],
            popup=folium.Popup(popup_content, max_width=300, show=is_selected),
            icon=icon
        ).add_to(m if is_selected else marker_cluster)


    # Avec un filtre, la carte se cadre sur les communes trouvées
    if filters['filter_query'] and localisations and not selected:
        latitudes = [loc.latitude for loc in localisations]
        longitudes = [loc.longitude for loc in localisations]
        m.fit_bounds(
            [[min(latitudes), min(longitudes)], [max(latitudes), max(longitudes)]],
            max_zoom=14,
            # Marge pour que les marqueurs ne passent pas sous les filtres
            padding_top_left=(30, 90),
            padding_bottom_right=(30, 30),
        )

    context = {
        'map': m.get_root().render(),
        'total_results': localisations.count(),
        **filters,
        **_department_panel(filters),
    }
    return render(request, 'index.html', context)




def _select_localisations(request):
    """Communes à afficher selon les filtres, la recherche et le tri demandés."""
    localisations, filters = _apply_filters(request, Localisation.objects.all())

    # Recherche par nom de ville, code postal ou département
    query = request.GET.get('q', '').strip()
    if query:
        if query.isdigit():
            ids = [
                loc.pk for loc in localisations
                if str(loc.code_postal).startswith(query) or str(loc.departement) == query
            ]
        else:
            term = _normalize(query)
            ids = [loc.pk for loc in localisations if term in _normalize(loc.ville)]
        localisations = localisations.filter(pk__in=ids)

    # Order by ville by default
    localisations = localisations.order_by('ville')

    # Tri par distance si une position a été enregistrée
    position = request.session.get('position')
    by_distance = request.GET.get('tri') == 'distance' and position is not None
    if by_distance:
        localisations = list(localisations)
        for loc in localisations:
            loc.distance = _distance_km(*position, loc.latitude, loc.longitude)
        localisations.sort(key=lambda loc: loc.distance)
        for loc in localisations:
            loc.distance_label = f'{loc.distance:.1f} km'.replace('.', ',')

    return localisations, filters, query, by_distance


def _safe_cell(value):
    """Empêche un tableur d'interpréter un texte comme une formule."""
    return "'" + value if value.startswith(('=', '+', '-', '@')) else value


def export_csv(request):
    localisations, _, _, by_distance = _select_localisations(request)

    # BOM UTF-8 et point-virgule : le fichier s'ouvre directement dans Excel en français
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="villes-fleuries.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')

    header = ['Ville', 'Mairie', 'Adresse', 'Code postal', 'Département', 'Label', 'Latitude', 'Longitude']
    if by_distance:
        header.append('Distance (km)')
    writer.writerow(header)

    for loc in localisations:
        row = [
            _safe_cell(loc.ville), _safe_cell(loc.mairie), _safe_cell(loc.adresse),
            loc.code_postal, loc.departement, _safe_cell(loc.label_vvf),
            loc.latitude, loc.longitude,
        ]
        if by_distance:
            row.append(f'{loc.distance:.1f}'.replace('.', ','))
        writer.writerow(row)
    return response


def list_view(request):
    # « Autour de moi » : la position arrive en POST pour ne pas figurer dans l'URL
    if request.method == 'POST':
        position = _read_position(request.POST)
        params = request.GET.copy()
        params.pop('page', None)
        if position:
            request.session['position'] = position
            params['tri'] = 'distance'
        return redirect(f'{request.path}?{params.urlencode()}')

    localisations, filters, query, by_distance = _select_localisations(request)

    # Pagination
    paginator = Paginator(localisations, 12)  # 12 results per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Paramètres à conserver d'une page à l'autre
    extra = {}
    if query:
        extra['q'] = query
    if by_distance:
        extra['tri'] = 'distance'
    page_query = '&'.join(filter(None, [filters['filter_query'], urlencode(extra)]))

    context = {
        'page_obj': page_obj,
        'total_results': paginator.count,
        'query': query,
        'page_query': page_query,
        'by_distance': by_distance,
        # Même filtres et recherche, en revenant à l'ordre alphabétique
        'alpha_query': '&'.join(filter(None, [
            filters['filter_query'], urlencode({'q': query}) if query else '',
        ])),
        **filters,
    }
    return render(request, 'list_view.html', context)


def _bar(name, count, maximum, total, params):
    """Une barre du graphique, avec le lien vers la liste filtrée correspondante."""
    return {
        'name': name,
        'count': count,
        'ratio': f'{count / maximum:.4f}',
        'share': f'{100 * count / total:.1f}'.replace('.', ','),
        'query': urlencode(params),
    }


def _department_counts():
    """Nombre de communes par (département, niveau), avec les départements et niveaux présents."""
    rows = Localisation.objects.values('departement', 'label_vvf').annotate(n=Count('pk'))
    counts = {(row['departement'], row['label_vvf']): row['n'] for row in rows}
    codes = sorted({code for code, _ in counts})
    labels = sorted({label for _, label in counts}, reverse=True)
    return counts, codes, labels


def _department_panel(filters):
    """Tableau des départements affiché sur la carte ; un clic filtre la carte sur le département."""
    counts, codes, labels = _department_counts()
    rows = []
    for code in codes:
        active = str(code) == filters['departement']
        params = {'fleurs': filters['fleurs'], 'departement': '' if active else str(code)}
        cells = [counts.get((code, label), 0) for label in labels]
        rows.append({
            'name': f'{code} - {DEPARTEMENTS.get(code, "")}',
            'cells': cells,
            'total': sum(cells),
            'active': active,
            # Le filtre « fleurs » est conservé ; recliquer sur le département actif l'enlève
            'query': urlencode({k: v for k, v in params.items() if v}),
        })
    return {
        'panel_labels': labels,
        'panel_rows': rows,
        'panel_column_totals': [sum(counts.get((code, label), 0) for code in codes) for label in labels],
        'panel_total': sum(counts.values()),
        'panel_all_query': urlencode({'fleurs': filters['fleurs']}) if filters['fleurs'] else '',
    }


def stats(request):
    counts, codes, labels = _department_counts()

    by_code = {code: sum(counts.get((code, label), 0) for label in labels) for code in codes}
    by_label = {label: sum(counts.get((code, label), 0) for code in codes) for label in labels}
    total = sum(by_code.values())

    department_bars = [
        _bar(f'{code} - {DEPARTEMENTS.get(code, "")}', by_code[code],
             max(by_code.values()), total, {'departement': code})
        for code in sorted(codes, key=by_code.get, reverse=True)
    ]
    label_bars = [
        _bar(label, by_label[label], max(by_label.values()), total, {'fleurs': label})
        for label in labels
    ]
    table = [
        {
            'name': f'{code} - {DEPARTEMENTS.get(code, "")}',
            'total': by_code[code],
            'query': urlencode({'departement': code}),
            'cells': [
                {
                    'count': counts.get((code, label), 0),
                    'query': urlencode({'fleurs': label, 'departement': code}),
                }
                for label in labels
            ],
        }
        for code in codes
    ]

    context = {
        'total': total,
        'top_count': by_label.get('4 fleurs', 0),
        'department_count': len(codes),
        'department_bars': department_bars,
        'label_bars': label_bars,
        'table': table,
        'column_totals': label_bars,
    }
    return render(request, 'stats.html', context)
