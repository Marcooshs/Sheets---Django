from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from unittest.mock import patch

from core.models import Pessoa, Sincronizacao

import copy as _copy
from django.template.context import BaseContext

_original_copy = _copy.copy


def _safe_copy(obj):
    if isinstance(obj, BaseContext):
        return obj
    return _original_copy(obj)


_copy.copy = _safe_copy

User = get_user_model()


class IndexViewTest(TestCase):
    def setUp(self):
        self.url = reverse('core:index')
        self.user = User.objects.create_user(
            username= 'user',
            email= 'user@example.com',
            password= 'senha123',
        )

    def test_index_redireciona_para_login_quando_nao_autentucado(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])

    def test_index_renderiza_para_usuario_autenticado_com_dados(self):
        Pessoa.objects.create(
            nome= 'Ana',
            email= 'ana@example.com',
            idade= 30,
        )
        Sincronizacao.objects.create(
            tipo= 'import',
            sucesso= True,
            mensagem= 'ok',
        )

        self.client.force_login(self.user)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/index.html')
        self.assertIn('pessoas', response.context)
        self.assertIn('ultimas_syncs', response.context)
        self.assertIn('total_pessoas', response.context)
        self.assertEqual(response.context['total_pessoas'], 1)
        self.assertEqual(list(response.context['pessoas'])[0].nome, 'Ana')


class ImportaViewTest(TestCase):
    def setUp(self):
        self.url = reverse('core:importar')
        self.user = User.objects.create_user(
            username= 'user',
            email= 'user@example.com',
            password= 'senha123',
        )
        self.client.force_login(self.user)

    @patch('core.views.import_from_sheets')
    def test_importar_view_sucesso(self, mock_import):
        mock_import.return_value = (True, '3 criados, 1 atualizado')

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, reverse('core:index'))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('Importação concluída', messages[0].message)
        self.assertIn('3 criados', messages[0].message)
        mock_import.assert_called_once()

    @patch('core.views.import_from_sheets')
    def test_importar_view_falha(self, mock_import):
        mock_import.return_value = (False, 'erro qualquer')

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, reverse('core:index'))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('Falha na importação', messages[0].message)
        mock_import.assert_called_once()


class ExportarViewTest(TestCase):
    def setUp(self):
        self.url = reverse('core:exportar')
        self.user = User.objects.create_user(
            username= 'user',
            email= 'user@example.com',
            password= 'senha123',
        )
        self.client.force_login(self.user)

    @patch('core.views.export_to_sheets')
    def test_exportar_view_sucesso(self, mock_export):
        mock_export.return_value = (True, '10 registros exportados')

        response = self.client.post(self.url, follow= True)

        self.assertRedirects(response, reverse('core:index'))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('Exportação concluída', messages[0].message)
        self.assertIn('10 registros', messages[0].message)
        mock_export.assert_called_once()

    @patch('core.views.export_to_sheets')
    def test_exportar_view_falha(self, mock_export):
        mock_export.return_value = (False, 'erro na planilha')

        response = self.client.post(self.url, follow= True)

        self.assertRedirects(response, reverse('core:index'))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('Falha na exportação', messages[0].message)
        mock_export.assert_called_once()
