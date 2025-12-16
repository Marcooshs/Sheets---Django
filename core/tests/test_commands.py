from io import StringIO
from unittest.mock import patch, MagicMock

from django.core.management import call_command
from django.test import TestCase

from core.models import Pessoa


class ImportCommandTest(TestCase):
    @patch('core.management.commands.import_from_sheets._get_ws')
    def test_comando_import_from_sheets_sucesso(self, mock_get_ws):
        ws = MagicMock()
        mock_get_ws.return_value = ws
        ws.get_all_records.return_value = [
            {'Nome': 'Ana', 'Email': 'ana@example.com', 'Idade': 30},
            {'Nome': 'Bruno', 'Email': 'bruno@example.com', 'Idade': 25},
        ]

        out = StringIO()
        call_command('import_from_sheets', stdout= out)

        output = out.getvalue()
        # mensagem final do comando: 'Importação concluída: ...'
        self.assertIn('Importação concluída', output)
        self.assertEqual(Pessoa.objects.count(), 2)


class ExportCommandTest(TestCase):
    @patch('core.management.commands.export_to_sheets._get_worksheet')
    def test_comando_export_to_sheets_sucesso(self, mock_get_worksheet):
        Pessoa.objects.create(nome ='Ana', email= 'ana@example.com', idade= 30)
        Pessoa.objects.create(nome= 'Bruno', email= 'bruno@example.com', idade= 25)

        ws = MagicMock()
        mock_get_worksheet.return_value = ws

        out = StringIO()
        call_command('export_to_sheets', stdout= out)

        output = out.getvalue()
        # mensagem final do comando contém 'registros exportados'
        self.assertIn('registros exportados', output)

        ws.clear.assert_called_once()
        ws.update.assert_called_once()