from django.urls import path

from . import views as v

urlpatterns = [
    path('', v.dashboard, name='dashboard'),
    path('classes/', v.classes, name='classes'),
    path('classes/<int:pk>/attendance/', v.attendance, name='attendance'),
    path('classes/<int:pk>/marks/', v.marks, name='marks'),
    path('result/', v.result_card, name='my_result'),
    path('result/<int:pk>/', v.result_card, name='result'),
    path('my-fees/', v.my_fees, name='my_fees'),
    path('timetable/', v.timetable, name='timetable'),
    path('fees/<int:pk>/pay/', v.pay_fee, name='pay_fee'),
    path('export/students.csv', v.export_students, name='export_students'),
    path('manage/<str:name>/', v.item_list, name='list'),
    path('manage/<str:name>/add/', v.item_edit, name='add'),
    path('manage/<str:name>/<int:pk>/', v.item_edit, name='edit'),
    path('manage/<str:name>/<int:pk>/delete/', v.item_delete, name='delete'),
    path('manage/<str:name>/<int:pk>/password/', v.reset_password, name='reset_password'),
]
