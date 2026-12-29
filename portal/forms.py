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
        for name in ("test1", "test2", "test3"):
            self.fields[name].max_value = getattr(settings, "CIE_SCORE_MAX", 50)
        self.fields["final"].max_value = getattr(settings, "FINAL_SCORE_MAX", 100)

    def clean(self):
        data = super().clean()
        for name, value in list(data.items()):
            if value is None:
                continue
            maximum = self.fields[name].max_value
            if not math.isfinite(value) or value < 0 or value > maximum:
                self.add_error(name, f"Enter a finite number between 0 and {maximum}.")
        return data


class StudentContactForm(forms.ModelForm):
    class Meta:
        model = Students
        widgets = {"address": forms.TextInput()}
        fields = (
            "address",
            "gender",
            "father_name",
            "father_num",
            "mother_name",
            "mother_num",
            "gaurdian_name",
            "gaurdian_num",
            "parent_or_gaurdian_email",
        )


from django.contrib.auth.password_validation import validate_password

from .models import (
    AdminHOD,
    Courses,
    CustomUser,
    SessionYearModel,
    Staff,
    Subjects,
    TestDetails,
)


class AccountForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput,
        label="Password (leave blank to keep current)",
    )

    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"]
        if (
            CustomUser.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("This email address already has an account.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password:
            validate_password(password, self.instance)
        return password


class StudentProfileForm(StudentContactForm):
    father_num = forms.IntegerField(
        required=False, min_value=0, label="Father's phone number"
    )
    mother_num = forms.IntegerField(
        required=False, min_value=0, label="Mother's phone number"
    )

    class Meta(StudentContactForm.Meta):
        fields = (
            "course_id",
            "session_year_id",
            "section",
        ) + StudentContactForm.Meta.fields
        labels = {
            "course_id": "Department",
            "session_year_id": "Academic year",
            "gaurdian_num": "Guardian's phone number",
            "gaurdian_name": "Guardian name",
            "parent_or_gaurdian_email": "Parent / guardian email",
        }

    def clean_father_num(self):
        return self.cleaned_data["father_num"] or 0

    def clean_mother_num(self):
        return self.cleaned_data["mother_num"] or 0


class FacultyProfileForm(forms.ModelForm):
    class Meta:
        model = Staff
        widgets = {"address": forms.TextInput()}
        fields = ("department", "gender", "address")


class AdministratorProfileForm(forms.ModelForm):
    class Meta:
        model = AdminHOD
        widgets = {"address": forms.TextInput()}
        fields = ("department", "gender", "address")


class AssessmentScheduleForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["subject_code"].to_field_name = "subject_code"

    class Meta:
        model = TestDetails
        fields = ("subject_code", "semester", "test1_date", "test2_date", "test3_date")

    def clean(self):
        values = super().clean()
        dates = [
            values.get(name) for name in ("test1_date", "test2_date", "test3_date")
        ]
        if all(dates) and dates != sorted(dates):
            raise forms.ValidationError(
                "Assessment dates must be in chronological order."
            )
        return values


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Courses
        fields = ("course_name",)
        labels = {"course_name": "Department name"}


class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = SessionYearModel
        fields = ("session_start_year", "session_end_year")
        widgets = {name: forms.DateInput(attrs={"type": "date"}) for name in fields}

    def clean(self):
        data = super().clean()
        if (
            data.get("session_start_year")
            and data.get("session_end_year")
            and data["session_start_year"] >= data["session_end_year"]
        ):
            raise forms.ValidationError(
                "The academic year must end after its start date."
            )
        return data


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subjects
        fields = ("subject_name", "subject_code", "course_id", "staff_id", "sem")
        labels = {"course_id": "Department", "staff_id": "Faculty", "sem": "Semester"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["staff_id"].queryset = CustomUser.objects.filter(user_type="2")


class LeaveApplicationForm(forms.Form):
    leave_date = forms.DateField()
    reason = forms.CharField(max_length=2000, widget=forms.Textarea)


class FeedbackForm(forms.Form):
    message = forms.CharField(max_length=4000, widget=forms.Textarea)
