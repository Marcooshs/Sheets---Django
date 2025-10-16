from django.contrib import admin
from .models import Pessoa, Sincronizacao

@admin.register(Pessoa)
class PessoaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'email', 'idade')
    search_fields = ('nome', 'email')
    list_filter = ('idade',)
    ordering = ('nome',)

@admin.register(Sincronizacao)
class SincronizacaoAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'data', 'sucesso', 'mensagem_curta')
    list_filter = ('tipo', 'sucesso', 'data')
    search_fields = ('mensagem',)
    date_hierarchy = 'data'
    ordering = ('-data',)

    def mensagem_curta(self, obj):
        return (obj.mensagem or "")[:60]
    mensagem_curta.short_description = "Mensagem"
