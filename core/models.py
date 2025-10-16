from django.db import models


class Pessoa(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    idade = models.IntegerField()

    def __str__(self):
        return self.nome


class Sincronizacao(models.Model):
    TIPO_CHOICES = (
        ('import', 'Importação'),
        ('export', 'Exportação'),
    )
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    data = models.DateTimeField(auto_now_add=True)
    sucesso = models.BooleanField(default=True)
    mensagem = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ('-data',)

    def __str__(self):
        status = "OK" if self.sucesso else "FALHA"
        return f"{self.get_tipo_display()} - {status} @ {self.data:%Y-%m-%d %H:%M:%S}"
