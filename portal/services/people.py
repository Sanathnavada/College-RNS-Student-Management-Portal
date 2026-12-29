"""Account and profile writes are validated together and committed atomically."""

from django.core.exceptions import ValidationError
from django.db import transaction

from ..forms import (
    AccountForm,
    AdministratorProfileForm,
    FacultyProfileForm,
    StudentProfileForm,
)
from ..models import AdminHOD, Staff, Students, TestScores

PROFILE_TYPES = {
    "1": (AdminHOD, AdministratorProfileForm),
    "2": (Staff, FacultyProfileForm),
    "3": (Students, StudentProfileForm),
}


def person_forms(data=None, *, role, user=None, self_service=False):
    model, form_type = PROFILE_TYPES[role]
    profile = model.objects.filter(admin=user).first() if user else None
    values = None
    if data is not None:
        values = data.dict() if hasattr(data, "dict") else dict(data)
        for old, new in {
            "department_id": "department",
            "course": "course_id",
            "session_year_id_id": "session_year_id",
        }.items():
            if old in values:
                values[new] = values[old]
        if profile:
            for field in form_type.base_fields:
                if field not in values:
                    value = getattr(profile, field)
                    values[field] = value.pk if hasattr(value, "pk") else value
        if self_service and user:
            values["username"], values["email"] = user.username, user.email
    account = AccountForm(values, instance=user)
    account.fields["password"].required = user is None
    account.fields["password"].label = (
        "Password" if user is None else "New password (optional)"
    )
    if self_service:
        account.fields["username"].disabled = account.fields["email"].disabled = True
    detail = form_type(values, instance=profile)
    if self_service:
        for name in ("course_id", "session_year_id", "section", "department"):
            if name in detail.fields:
                detail.fields[name].disabled = True
    for form in (account, detail):
        for field in form.fields.values():
            field.widget.attrs["class"] = "form-control"
            if field.widget.__class__.__name__ == "Textarea":
                field.widget.attrs["rows"] = 2
    return account, detail


@transaction.atomic
def save_person(data, *, role, user=None, self_service=False):
    original_username = user.username if user else None
    account, detail = person_forms(
        data, role=role, user=user, self_service=self_service
    )
    valid_account, valid_detail = account.is_valid(), detail.is_valid()
    if not (valid_account and valid_detail):
        raise ValidationError(account.errors.as_text() + "\n" + detail.errors.as_text())
    if (
        user
        and account.cleaned_data["username"] != original_username
        and TestScores.objects.filter(usn_id=original_username).exists()
    ):
        raise ValidationError(
            "The student ID cannot change after results have been recorded."
        )
    saved = account.save(commit=False)
    saved.user_type = role
    password = account.cleaned_data["password"]
    if password:
        saved.set_password(password)
    saved.save()
    profile = detail.save(commit=False)
    profile.admin = saved
    profile.save()
    return saved, profile
