from django.test import TestCase
from core.models import Pessoa


class PessoaModelTest(TestCase):
    def test_create_pessoa(self):
        p = Pessoa.objects.create(nome="Ana", email="ana@ex.com", idade=30)
        self.assertEqual(Pessoa.objects.count(), 1)
        self.assertEqual(p.nome, "Ana")
