from ...services.imports import write_workbook

"""Non-destructive, repeatable synthetic data for the local RNSIT demo."""
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import (
    AdminHOD,
    Courses,
    CustomUser,
    FeedbackStaff,
    FeedbackStudent,
    SessionYearModel,
    Staff,
    StaffLeave,
    StudentLeave,
    Students,
    Subjects,
    TestDetails,
    TestScores,
)

PASSWORD = "RnsDemo123!"


class Command(BaseCommand):
    help = "Add connected synthetic demo records without clearing or overwriting existing data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--samples-dir", type=Path, default=settings.VAR_DIR / "demo_data"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not getattr(settings, "DEMO_MODE", False):
            raise CommandError("Use --settings=config.settings for demo seeding.")

        def account(username, email, role, first, last):
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "user_type": role,
                    "first_name": first,
                    "last_name": last,
                },
            )
            if str(user.user_type) != role:
                raise CommandError(
                    f"{username} exists with a different role; no records changed."
                )
            if created:
                user.set_password(PASSWORD)
                user.save()
            elif user.first_name == "Demo" and user.last_name in (
                "Admin",
                "Staff",
                "Student",
            ):
                # Upgrade only the placeholder names created by the earlier setup.
                user.first_name, user.last_name = first, last
                user.save(update_fields=["first_name", "last_name"])
            return user

        departments = [
            Courses.objects.get_or_create(course_name=name)[0]
            for name in (
                "Computer Science",
                "Information Science",
                "Electronics and Communication",
            )
        ]
        year, _ = SessionYearModel.objects.get_or_create(
            session_start_year=date(2026, 8, 1), session_end_year=date(2027, 7, 31)
        )
        admin = account("demo_admin", "admin@rns.local", "1", "Asha", "Rao")
        AdminHOD.objects.get_or_create(
            admin=admin,
            defaults={
                "department": departments[0],
                "gender": "F",
                "address": "Bengaluru (synthetic demo)",
            },
        )

        faculty_names = [
            ("Meera", "Iyer"),
            ("Vikram", "Rao"),
            ("Nandini", "Shah"),
            ("Rohan", "Das"),
            ("Kavya", "Menon"),
            ("Arjun", "Patil"),
        ]
        faculty = []
        for index, (first, last) in enumerate(faculty_names):
            user = account(
                "demo_staff" if index == 0 else f"RNSDEMO_F{index + 1:02}",
                "staff@rns.local"
                if index == 0
                else f"faculty{index + 1}@rns-demo.test",
                "2",
                first,
                last,
            )
            profile, _ = Staff.objects.get_or_create(
                admin=user,
                defaults={
                    "department": departments[index // 2],
                    "gender": "F" if index % 2 == 0 else "M",
                    "address": "Bengaluru (synthetic demo)",
                },
            )
            faculty.append(user)

        names = [
            ("Aarav", "Sharma"),
            ("Diya", "Nair"),
            ("Ishaan", "Reddy"),
            ("Ananya", "Rao"),
            ("Aditya", "Menon"),
            ("Sana", "Khan"),
            ("Riya", "Patil"),
            ("Kabir", "Shah"),
            ("Neha", "Iyer"),
            ("Dev", "Kumar"),
            ("Maya", "Das"),
            ("Vihaan", "Joshi"),
            ("Tara", "Rao"),
            ("Arnav", "Nair"),
            ("Sara", "Menon"),
            ("Kiran", "Reddy"),
            ("Zoya", "Shah"),
            ("Rahul", "Patil"),
        ]
        students = []
        for index, (first, last) in enumerate(names):
            user = account(
                "demo_student" if index == 0 else f"RNSDEMO{index + 1:03}",
                "student@rns.local"
                if index == 0
                else f"student{index + 1}@rns-demo.test",
                "3",
                first,
                last,
            )
            profile, _ = Students.objects.get_or_create(
                admin=user,
                defaults={
                    "course_id": departments[index // 6],
                    "session_year_id": year,
                    "section": "A",
                    "gender": "F" if index % 2 else "M",
                    "address": "Bengaluru (synthetic demo)",
                    "father_name": f"Parent of {first}",
                    "mother_name": "",
                    "father_num": 0,
                    "mother_num": 0,
                    "parent_or_gaurdian_email": f"parent{index + 1}@rns-demo.test",
                },
            )
            students.append((user, profile))

        subject_names = [
            ["Database Management Systems", "Data Structures", "Computer Networks"],
            ["Software Engineering", "Operating Systems", "Web Technologies"],
            ["Digital Electronics", "Signals and Systems", "Microcontrollers"],
        ]
        subjects = []
        for department_index, prefix in enumerate(("CS", "IS", "EC")):
            for subject_index, name in enumerate(subject_names[department_index]):
                code = f"DEMO-{prefix}{301 + subject_index}"
                teacher = faculty[department_index * 2 + subject_index % 2]
                subject, _ = Subjects.objects.get_or_create(
                    subject_code=code,
                    defaults={
                        "subject_name": name,
                        "sem": 3,
                        "course_id": departments[department_index],
                        "staff_id": teacher,
                    },
                )
                if subject.course_id_id != departments[department_index].pk:
                    raise CommandError(
                        f"Demo subject {code} belongs to a different department."
                    )
                TestDetails.objects.get_or_create(
                    subject_code=subject,
                    semester=3,
                    defaults={
                        "test1_date": date(2027, 1, 12),
                        "test2_date": date(2027, 2, 9),
                        "test3_date": date(2027, 3, 16),
                    },
                )
                subjects.append(subject)
                for index in range(department_index * 6, department_index * 6 + 6):
                    user, profile = students[index]
                    # Reserve a CS student for the example import, so it works on a fresh setup.
                    if index == 2:
                        continue
                    if profile.course_id_id != subject.course_id_id:
                        continue
                    TestScores.objects.get_or_create(
                        subject_code=subject,
                        usn=user,
                        defaults={
                            "test1": 26 + (index * 7 + subject_index * 3) % 24,
                            "test2": 28 + (index * 5 + subject_index * 4) % 22,
                            "test3": 29 + (index * 3 + subject_index * 6) % 21,
                            "final": 62 + (index * 3 + subject_index * 5) % 35,
                            "attendance": 76 + (index * 3 + subject_index * 2) % 25,
                        },
                    )

        for index, status in enumerate((0, 1, 2)):
            StudentLeave.objects.get_or_create(
                student=students[index][1],
                leave_date=f"2027-01-{18 + index:02}",
                leave_message=[
                    "Medical appointment (demo)",
                    "Family function (demo)",
                    "Personal leave (demo)",
                ][index],
                defaults={"leave_status": status},
            )
            StaffLeave.objects.get_or_create(
                staff_id=Staff.objects.get(admin=faculty[index]),
                leave_date=f"2027-01-{21 + index:02}",
                leave_message="Faculty leave application (demo)",
                defaults={"leave_status": status},
            )
            FeedbackStudent.objects.get_or_create(
                student_id=students[index][1],
                feedback=[
                    "Could the DBMS practice sheet be shared before CIE 1? (demo)",
                    "The lab timetable is now clearer. Thank you! (demo)",
                    "Can we arrange a revision session for networks? (demo)",
                ][index],
                defaults={
                    "feedback_reply": ""
                    if index != 1
                    else "Thank you for your feedback."
                },
            )
            FeedbackStaff.objects.get_or_create(
                staff_id=Staff.objects.get(admin=faculty[index]),
                feedback=[
                    "Please confirm the CIE marks submission deadline. (demo)",
                    "The revised classroom allocation works well. (demo)",
                    "A projector is needed for the next lab session. (demo)",
                ][index],
                defaults={"feedback_reply": "" if index != 1 else "Noted, thank you."},
            )

        sample_dir = options["samples_dir"]
        sample_dir.mkdir(parents=True, exist_ok=True)
        write_workbook(
            sample_dir / "marks-import.xlsx",
            [
                {
                    "subject_code": subjects[0].subject_code,
                    "usn": students[2][0].username,
                    "test1": 42,
                    "test2": 44,
                    "test3": 43,
                    "final": 86,
                    "attendance": 94,
                }
            ],
            sheet_name="Sheet1",
        )
        write_workbook(
            sample_dir / "students-import.xlsx",
            [
                {
                    "email": "import-student@rns-demo.test",
                    "password": PASSWORD,
                    "first_name": "Anika",
                    "last_name": "Sen",
                    "username": "RNSDEMO_IMPORT",
                    "address": "Bengaluru (synthetic demo)",
                    "course_id": departments[0].pk,
                    "session_year_id_id": year.pk,
                    "section": "A",
                    "gender": "F",
                    "father_name": "Demo parent",
                    "father_num": 0,
                    "mother_name": "Demo parent",
                    "mother_num": 0,
                    "gaurdian_name": "Demo guardian",
                    "gaurdian_num": 0,
                    "parent_or_gaurdian_email": "import-parent@rns-demo.test",
                }
            ],
            sheet_name="Sheet1",
        )
        write_workbook(
            sample_dir / "faculty-import.xlsx",
            [
                {
                    "email": "import-faculty@rns-demo.test",
                    "password": PASSWORD,
                    "first_name": "Anil",
                    "last_name": "Sen",
                    "username": "RNSDEMO_F_IMPORT",
                    "gender": "M",
                    "department_id": departments[0].pk,
                    "address": "Bengaluru (synthetic demo)",
                }
            ],
            sheet_name="Sheet1",
        )
        (sample_dir / "README.txt").write_text(
            "Synthetic demo workbooks. Generated IDs match this local database.\n"
            "Each example can be imported once; re-importing existing usernames or marks reports duplicates.\n"
            "marks-import.xlsx: log in as staff@rns.local; Add results > Import marks.\n"
            "students-import.xlsx / faculty-import.xlsx: log in as admin@rns.local.\n"
            "Reserved marks recipient: RNSDEMO003. Password for demo accounts: RnsDemo123!\n",
            encoding="utf-8",
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Demo ready: 3 departments, 6 faculty, 18 students, 9 subjects, up to 51 results, requests and feedback."
            )
        )
        self.stdout.write(f"Example workbooks: {sample_dir}")
        self.stdout.write(
            "Logins: admin@rns.local | staff@rns.local | student@rns.local"
        )
        self.stdout.write("Password for newly created demo accounts: " + PASSWORD)
