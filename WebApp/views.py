from django.shortcuts import render
import folium
from .models import Localisation
from folium.plugins import FastMarkerCluster, Fullscreen, LocateControl
from folium import plugins
from django.db.models import Q

# Create your views here.
def index(request):
    # Récupération des paramètres de recherche
    search_query = request.GET.get('search', '')
    search_type = request.GET.get('search_type', 'ville')

    # Filtrage des localisations en fonction de la recherche
    localisations = Localisation.objects.all()
    if search_query:
        if search_type == 'ville':
            localisations = localisations.filter(ville__icontains=search_query)
        else:  # search_type == 'departement'
            localisations = localisations.filter(departement__icontains=search_query)

    # Create a folium map carte centred on Chelles
    m = folium.Map(location=[48.866667, 2.333333], zoom_start=12, tiles='CartoDB positron')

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
            <h3 style='color: #2c3e50; margin-bottom: 10px;'>{localisation.label_vvf}</h3>
            <p style='margin: 5px 0;'><strong>Ville:</strong> {localisation.ville}</p>
            <p style='margin: 5px 0;'><strong>Adresse:</strong> {localisation.adresse}</p>
            <p style='margin: 5px 0;'><strong>Code postal:</strong> {int(localisation.code_postal)}</p>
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

        # Add marker
        folium.Marker(
            location=[localisation.latitude, localisation.longitude],
            popup=folium.Popup(popup_content, max_width=300),
            icon=icon
        ).add_to(marker_cluster)

    # Add legend
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000; background-color: white; 
    padding: 10px; border: 2px solid grey; border-radius: 5px; font-family: Arial, sans-serif;">
        <h4 style="margin-top: 0;">Légende</h4>
        <p><i class="fa fa-circle" style="color: green;"></i> 4 fleurs</p>
        <p><i class="fa fa-circle" style="color: orange;"></i> 3 fleurs</p>
        <p><i class="fa fa-circle" style="color: purple;"></i> 2 fleurs</p>
        <p><i class="fa fa-circle" style="color: darkgreen;"></i> 1 fleur</p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    context = {
        'map': m._repr_html_(),
        'search_query': search_query,
    }
    return render(request, 'index.html', context)
