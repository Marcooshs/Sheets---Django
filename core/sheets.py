import gspread
from oauth2client.service_account import ServiceAccountCredentials
from django.conf import settings
from django.db import transaction

from .models import Pessoa, Sincronizacao


SCOPE = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive',
]


def _client():
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        settings.GOOGLE_CREDENTIALS_PATH,
        SCOPE,
    )
    return gspread.authorize(creds)


def _worksheet():
    client = _client()
    spreadsheet_name = getattr(settings, 'SHEETS_SPREADSHEET_NAME', 'MinhaPlanilha')
    worksheet_name = getattr(settings, 'SHEETS_WORKSHEET_NAME', 'Página1')
    sh = client.open(spreadsheet_name)
    ws = sh.worksheet(worksheet_name)
    return ws


def import_from_sheets():
    try:
        ws = _worksheet()
        records = ws.get_all_records()

        created = 0
        updated = 0

        with transaction.atomic():
            for row in records:
                email = row.get('Email') or row.get('email')
                if not email:
                    continue

                obj, is_created = Pessoa.objects.update_or_create(
                    email= email,
                    defaults={
                        'nome': row.get('Nome') or row.get('nome') or '',
                        'idade': int(row.get('Idade') or row.get('idade') or 0),
                    },
                )
                if is_created:
                    created += 1
                else:
                    updated += 1

        msg = f'{created} criados, {updated} atualizados'

        Sincronizacao.objects.create(
            tipo= 'import',
            sucesso= True,
            mensagem= msg,
        )
        return True, msg

    except Exception as e:
        Sincronizacao.objects.create(
            tipo= 'import',
            sucesso= False,
            mensagem= str(e),
        )
        return False, str(e)


def export_to_sheets():
    try:
        ws = _worksheet()
        data = [['Nome', 'Email', 'Idade']]

        for p in Pessoa.objects.order_by('nome'):
            data.append([p.nome, p.email, p.idade])

        # limpa a planilha toda
        ws.clear()
        # escreve o header + linhas a partir de A1
        ws.update('A1', data)

        msg = f'{len(data) - 1} registros exportados'

        Sincronizacao.objects.create(
            tipo= 'export',
            sucesso= True,
            mensagem= msg,
        )
        return True, msg

    except Exception as e:
        Sincronizacao.objects.create(
            tipo= 'export',
            sucesso= False,
            mensagem= str(e),
        )
        return False, str(e)