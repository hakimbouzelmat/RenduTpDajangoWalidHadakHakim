from django import forms

from .models import Idee


class IdeeForm(forms.ModelForm):
    class Meta:
        model = Idee
        fields = ["titre", "description"]

    def clean_titre(self):
        # Le CharField du formulaire retire déjà les espaces autour (strip=True)
        titre = self.cleaned_data["titre"]
        if len(titre) < 5:
            raise forms.ValidationError("Le titre doit faire au moins 5 caractères.")
        return titre
