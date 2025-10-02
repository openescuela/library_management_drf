from django import forms
from .api_client import api_get_authors

class BookForm(forms.Form):
    title = forms.CharField(max_length=255)
    ISBN = forms.CharField(max_length=13)
    publication_date = forms.DateField(widget=forms.DateInput(attrs={'type':'date'}))
    total_copies = forms.IntegerField(min_value=1)
    author = forms.ChoiceField(choices=[])

    def __init__(self, *args, **kwargs):
        authors_data = kwargs.pop('authors_data', None)  # Accept authors_data
        super().__init__(*args, **kwargs)
        if authors_data:
            self.fields['author'].choices = [
                (a['id'], f"{a['first_name']} {a['last_name']}") for a in authors_data.get('results', [])
            ]


class AuthorForm(forms.Form):
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    nationality = forms.CharField(max_length=100)