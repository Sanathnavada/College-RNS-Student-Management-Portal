import math
from django import forms
from django.conf import settings
from .models import Students


class ScoreForm(forms.Form):
    test1 = forms.FloatField(min_value=0)
    test2 = forms.FloatField(min_value=0)
    test3 = forms.FloatField(min_value=0)
    final = forms.FloatField(min_value=0, required=False)
    attendance = forms.FloatField(min_value=0, max_value=100)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('test1', 'test2', 'test3'):
            self.fields[name].max_value = getattr(settings, 'CIE_SCORE_MAX', 50)
        self.fields['final'].max_value = getattr(settings, 'FINAL_SCORE_MAX', 100)

    def clean(self):
        data = super().clean()
        for name, value in list(data.items()):
            if value is None:
                continue
            maximum = self.fields[name].max_value
            if not math.isfinite(value) or value < 0 or value > maximum:
                self.add_error(name, f'Enter a finite number between 0 and {maximum}.')
        return data


class StudentContactForm(forms.ModelForm):
    class Meta:
        model = Students
        fields = ('address', 'gender', 'father_name', 'father_num', 'mother_name',
                  'mother_num', 'gaurdian_name', 'gaurdian_num', 'parent_or_gaurdian_email')
