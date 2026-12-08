import unicodedata
import re

from django.shortcuts import render
from django.core.paginator import Paginator
import folium
from .models import Localisation
from folium.plugins import FastMarkerCluster, Fullscreen, LocateControl

def _normalize(text):
    """Ignore la casse, les accents, les tirets et les apostrophes."""
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()


# Create your views here.
def index(request):
    localisations = Localisation.objects.all()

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


    context = {
        'map': m.get_root().render(),
        'total_results': localisations.count(),
    }
    return render(request, 'index.html', context)




def list_view(request):
    localisations = Localisation.objects.all()
    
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
    
    # Pagination
    paginator = Paginator(localisations, 12)  # 12 results per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_results': paginator.count,
        'query': query,
    }
    return render(request, 'list_view.html', context)
