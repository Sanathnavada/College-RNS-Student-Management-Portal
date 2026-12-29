"""Bounded Excel parsing and atomic, explicitly typed import operations."""

from io import BytesIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from ..forms import ScoreForm
from ..models import CustomUser, Subjects, TestScores
from .people import save_person

PEOPLE_COLUMNS = {
    "2": (
        "first_name",
        "last_name",
        "username",
        "gender",
        "email",
        "password",
        "department_id",
        "address",
    ),
    "3": (
        "email",
        "password",
        "first_name",
        "last_name",
        "username",
        "address",
        "course_id",
        "session_year_id_id",
        "section",
        "gender",
        "father_name",
        "father_num",
        "mother_name",
        "mother_num",
        "gaurdian_name",
        "gaurdian_num",
        "parent_or_gaurdian_email",
    ),
}
MARK_COLUMNS = ("subject_code", "usn", "test1", "test2", "test3", "final", "attendance")


def read_workbook(upload, columns, *, sheet_name=None):
    if upload is None or not upload.name.lower().endswith(".xlsx"):
        raise ValidationError("Choose an .xlsx workbook.")
    if upload.size > 5 * 1024 * 1024:
        raise ValidationError("Workbooks must be smaller than 5 MiB.")
    try:
        upload.seek(0)
        with ZipFile(upload) as archive:
            if sum(info.file_size for info in archive.infolist()) > 50 * 1024 * 1024:
                raise ValidationError("The expanded workbook is too large.")
        upload.seek(0)
        workbook = load_workbook(upload, read_only=True, data_only=True)
        try:
            if sheet_name and sheet_name not in workbook.sheetnames:
                raise ValidationError(f"Name the worksheet {sheet_name}.")
            sheet = workbook[sheet_name] if sheet_name else workbook.worksheets[0]
            rows = sheet.iter_rows(values_only=True)
            header = next(rows, ())
            if not header or len(header) > 64:
                raise ValidationError(
                    "Provide a header row with no more than 64 columns."
                )
            names = [
                str(value).strip() if value is not None else "" for value in header
            ]
            if len([name for name in names if name]) != len(
                set(name for name in names if name)
            ):
                raise ValidationError("Column names must be unique.")
            missing = set(columns) - set(names)
            if missing:
                raise ValidationError("Missing columns: " + ", ".join(sorted(missing)))
            records = []
            for number, values in enumerate(rows, 2):
                if number > 1001:
                    raise ValidationError("Import at most 1,000 rows at a time.")
                if not any(value is not None for value in values):
                    continue
                records.append((number, dict(zip(names, values))))
            if not records:
                raise ValidationError("The workbook has no records.")
            return records
        finally:
            workbook.close()
    except ValidationError:
        raise
    except (
        BadZipFile,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        ParseError,
        SyntaxError,
        InvalidFileException,
    ) as error:
        raise ValidationError("This is not a readable Excel workbook.") from error


@transaction.atomic
def import_people(upload, *, role):
    records = read_workbook(upload, PEOPLE_COLUMNS[role])
    for number, row in records:
        try:
            save_person(row, role=role)
        except ValidationError as error:
            raise ValidationError(
                f"Row {number}: " + "; ".join(error.messages)
            ) from error
    return len(records)


@transaction.atomic
def import_marks(upload, *, faculty):
    if str(faculty.user_type) != "2":
        raise PermissionDenied
    records = read_workbook(upload, MARK_COLUMNS, sheet_name="Sheet1")
    for number, row in records:
        subject = Subjects.objects.filter(
            subject_code=row["subject_code"], staff_id=faculty
        ).first()
        if subject is None:
            raise ValidationError(f"Row {number}: subject is not assigned to you.")
        user = CustomUser.objects.filter(
            username=row["usn"], user_type="3", students__course_id=subject.course_id
        ).first()
        if user is None:
            raise ValidationError(
                f"Row {number}: student is not in the subject department."
            )
        form = ScoreForm(row)
        if not form.is_valid() or form.cleaned_data.get("final") is None:
            raise ValidationError(
                f"Row {number}: enter valid scores, a final score, and attendance. "
                + form.errors.as_text()
            )
        score = TestScores(
            subject_code=subject,
            usn=user,
            **{name: form.cleaned_data[name] for name in MARK_COLUMNS[2:]},
        )
        try:
            score.full_clean()
        except ValidationError as error:
            raise ValidationError(
                f"Row {number}: " + "; ".join(error.messages)
            ) from error
        score.save()
    return len(records)


def write_workbook(destination, records, *, sheet_name="Sheet1"):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_name
    if records:
        names = list(records[0])
        sheet.append(names)
        for row in records:
            sheet.append([row.get(name) for name in names])
    workbook.save(destination)
    workbook.close()


def workbook_bytes(records):
    output = BytesIO()
    write_workbook(output, records)
    return output.getvalue()
