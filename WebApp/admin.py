from django.contrib import admin
from .models import Localisation

@admin.register(Localisation)
class LocalisationAdmin(admin.ModelAdmin):
    list_display = ('ville', 'departement', 'label_vvf', 'code_postal', 'mairie', 'coordonnees')
    list_filter = ('label_vvf', 'departement')
    search_fields = ('ville', 'mairie', 'departement', 'adresse', 'code_postal')
    list_per_page = 25
    ordering = ('ville',)
    list_editable = ('label_vvf',)
    readonly_fields = ('coordonnees',)
    
    def coordonnees(self, obj):
        return f"{obj.latitude}, {obj.longitude}"
    coordonnees.short_description = "Coordonnées"
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('ville', 'mairie', 'adresse', 'code_postal', 'departement')
        }),
        ('Localisation', {
            'fields': ('latitude', 'longitude')
        }),
        ('Label', {
            'fields': ('label_vvf',)
        }),
    )
    
    actions = ['export_selected_csv', 'bulk_update_label', 'delete_selected_localisations']
    
    def export_selected_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="villes_fleuries.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Ville', 'Mairie', 'Adresse', 'Code Postal', 'Département', 'Latitude', 'Longitude', 'Label VVF'])
        
        for localisation in queryset:
            writer.writerow([
                localisation.ville,
                localisation.mairie,
                localisation.adresse,
                localisation.code_postal,
                localisation.departement,
                localisation.latitude,
                localisation.longitude,
                localisation.label_vvf
            ])
        
        return response
    
    export_selected_csv.short_description = "Exporter en CSV"
    
    def bulk_update_label(self, request, queryset):
        from django.shortcuts import render, redirect
        from django import forms
        from django.contrib import messages
        
        class LabelForm(forms.Form):
            label_choices = [
                ('1 fleur', '1 fleur'),
                ('2 fleurs', '2 fleurs'),
                ('3 fleurs', '3 fleurs'),
                ('4 fleurs', '4 fleurs'),
            ]
            new_label = forms.ChoiceField(choices=label_choices, label="Nouveau label")
        
        if 'apply' in request.POST:
            form = LabelForm(request.POST)
            if form.is_valid():
                new_label = form.cleaned_data['new_label']
                count = queryset.update(label_vvf=new_label)
                messages.success(request, f'{count} localisation(s) mise(s) à jour avec le label "{new_label}".')
                return redirect(request.get_full_path())
        else:
            form = LabelForm()
        
        context = {
            'form': form,
            'queryset': queryset,
            'action_name': 'Mise à jour groupée des labels',
        }
        return render(request, 'admin/bulk_action.html', context)
    
    bulk_update_label.short_description = "Mettre à jour les labels sélectionnés"
    
    def delete_selected_localisations(self, request, queryset):
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f'{count} localisation(s) supprimée(s) avec succès.')
    
    delete_selected_localisations.short_description = "Supprimer les localisations sélectionnées"
