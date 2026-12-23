<h1 align="center">🎓 CampusDesk</h1>
<p align="center"><b>College Management System</b><br>Students, attendance, marks, fees and timetable in one clean web app.</p>
<p align="center">
<img src="https://img.shields.io/badge/Python-3-1f3b73?logo=python&logoColor=white">
<img src="https://img.shields.io/badge/Django-5-0d1730?logo=django&logoColor=white">
<img src="https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white">
<img src="https://img.shields.io/badge/SQLite-database-d4af37?logo=sqlite&logoColor=white">
<img src="https://img.shields.io/badge/tests-passing-2ea44f">
</p>

![Admin dashboard](screenshots/admin.png)

## ✨ Features
| 👨‍💼 Admin | 👩‍🏫 Teacher | 👨‍🎓 Student |
|---|---|---|
| Students, teachers, courses, subjects | Attendance for own subjects | Attendance percentage |
| Fees and payment status | Mid and final term marks | Printable result card |
| Class slots and notices | Own timetable | Fee status and timetable |
| Logins created automatically, password reset | Notices | Notices |
| Search and CSV export | | |

## 🔐 Built with care
- Role checks on every page: a teacher cannot open another teacher's class, a student only sees their own result
- CSRF protection, hashed passwords, secret key kept out of the repository
- CSV export is protected against spreadsheet formula injection
- Records in use cannot be deleted by mistake
- Automated tests for login, roles, attendance, marks and fees

## 📸 Screens
| Students | Attendance |
|---|---|
| ![Students](screenshots/students.png) | ![Attendance](screenshots/attendance.png) |
| **Result card** | **Timetable** |
| ![Result card](screenshots/result.png) | ![Timetable](screenshots/timetable.png) |

*All names and numbers shown are made-up demo data.*

## 🚀 Run it
```bash
python -m venv venv
venv\Scripts\activate            # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # demo data; logins are written to demo_login.txt
python manage.py runserver
```
Tests: `python manage.py test college`

## 🗂️ Structure
```
college/    models, forms, views, urls, tests, demo data command
templates/  pages for all three roles
static/     styles and scripts
config/     Django settings
```

## Before real use
Set `DJANGO_DEBUG=0` and `DJANGO_SECRET_KEY`, serve over HTTPS, add login attempt limits and take backups.
