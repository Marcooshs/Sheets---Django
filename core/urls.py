from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('importar/', views.importar_view, name='importar'),
    path('exportar/', views.exportar_view, name='exportar'),
]
