from django.shortcuts import render
from django.core.paginator import Paginator
import folium
from .models import Localisation
from folium.plugins import FastMarkerCluster, Fullscreen, LocateControl

# Create your views here.
def index(request):
    localisations = Localisation.objects.all()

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

        # Add marker
        folium.Marker(
            location=[localisation.latitude, localisation.longitude],
            popup=folium.Popup(popup_content, max_width=300),
            icon=icon
        ).add_to(marker_cluster)


    context = {
        'map': m._repr_html_(),
        'total_results': localisations.count(),
    }
    return render(request, 'index.html', context)




def list_view(request):
    localisations = Localisation.objects.all()
    
    # Order by ville by default
    localisations = localisations.order_by('ville')
    
    # Pagination
    paginator = Paginator(localisations, 12)  # 12 results per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_results': paginator.count,
    }
    return render(request, 'list_view.html', context)
