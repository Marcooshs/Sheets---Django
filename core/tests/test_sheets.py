from django.test import TestCase
from unittest.mock import patch, MagicMock

from core.models import Pessoa, Sincronizacao
from core import sheets


class ImportFromSheetsTest(TestCase):
    @patch('core.sheets._worksheet')
    def test_importa_criando_e_atualizando_pessoas(self, mock_ws_factory):
        ws = MagicMock()
        mock_ws_factory.return_value = ws
        ws.get_all_records.return_value = [
            {'Nome': 'Ana', 'Email': 'ana@example.com', 'Idade': 30},
            {'Nome': 'Bruno', 'Email': 'bruno@example.com', 'Idade': 25},
        ]

        ok, msg = sheets.import_from_sheets()

        self.assertTrue(ok)
        self.assertIn('criados', msg)
        self.assertIn('atualizados', msg)
        self.assertEqual(Pessoa.objects.count(), 2)

        sync = Sincronizacao.objects.filter(tipo= 'import').first()
        self.assertIsNotNone(sync)
        self.assertTrue(sync.sucesso)

    @patch('core.sheets._worksheet')
    def test_import_sem_dados_registra_sucesso_com_zero(self, mock_ws_factory):
        ws = MagicMock()
        mock_ws_factory.return_value = ws
        ws.get_all_records.return_value = []

        ok, msg = sheets.import_from_sheets()

        self.assertTrue(ok)
        self.assertIn('0 criados', msg)
        self.assertIn('0 atualizados', msg)
        self.assertEqual(Pessoa.objects.count(), 0)

        sync = Sincronizacao.objects.filter(tipo= 'import').first()
        self.assertIsNotNone(sync)
        self.assertTrue(sync.sucesso)


class ExportToSheetsTest(TestCase):
    @patch('core.sheets._worksheet')
    def test_export_limpa_planilha_e_escreve_header_e_linhas(self, mock_ws_factory):
        pessoa = Pessoa.objects.create(
            nome= 'Ana',
            email= 'ana@example.com',
            idade= 30,
        )

        ws = MagicMock()
        mock_ws_factory.return_value = ws

        ok, msg = sheets.export_to_sheets()

        self.assertTrue(ok)

        ws.clear.assert_called_once()
        ws.update.assert_called_once()

        args, kwargs = ws.update.call_args
        self.assertEqual(args[0], 'A1')
        data_enviada = args[1]

        self.assertEqual(data_enviada[0], ['Nome', 'Email', 'Idade'])
        self.assertEqual(data_enviada[1], [pessoa.nome, pessoa.email, pessoa.idade])

        sync = Sincronizacao.objects.filter(tipo='export').first()
        self.assertIsNotNone(sync)
        self.assertTrue(sync.sucesso)
