from django.test import TestCase
from django.db import IntegrityError

from core.models import Pessoa, Sincronizacao


class PessoaModelTest(TestCase):
    def test_str_retorna_nome(self):
        pessoa = Pessoa.objects.create(
            nome= 'Ana',
            email= 'ana@example.com',
            idade= 30,
        )
        self.assertEqual(str(pessoa), 'Ana')

    def test_email_e_unico(self):
        Pessoa.objects.create(
            nome= 'Ana',
            email= 'ana@example.com',
            idade= 30,
        )
        with self.assertRaises(IntegrityError):
            Pessoa.objects.create(
                nome= 'Ana 2',
                email= 'ana@example.com',
                idade= 25,
            )


class SincronizacaoModelTest(TestCase):
    def test_str_contem_tipo_e_status(self):
        sync = Sincronizacao.objects.create(
            tipo= 'import',
            sucesso= True,
            mensagem= 'ok',
        )
        text = str(sync)
        self.assertIn('Importação', text)
        self.assertIn('OK', text)

    def test_ordering_padrao_e_por_data_desc(self):
        primeira = Sincronizacao.objects.create(
            tipo= 'import',
            sucesso= True,
            mensagem= 'primeira',
        )
        segunda = Sincronizacao.objects.create(
            tipo= 'export',
            sucesso= False,
            mensagem= 'segunda',
        )
        itens = list(Sincronizacao.objects.all())
        self.assertEqual(itens[0], segunda)
        self.assertEqual(itens[1], primeira)
