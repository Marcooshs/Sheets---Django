from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from core.models import Pessoa

try:
    from core.models import Sincronizacao
    HAS_SYNC_MODEL = True
except Exception:
    HAS_SYNC_MODEL = False

import gspread
from oauth2client.service_account import ServiceAccountCredentials


SCOPE = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive',
]


def _get_worksheet(spreadsheet_name: str, worksheet_name: str, credentials_path: str):
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_path, SCOPE)
    client = gspread.authorize(creds)
    sh = client.open(spreadsheet_name)
    ws = sh.worksheet(worksheet_name)
    return ws


def _log_sync(sucesso: bool, mensagem: str) -> None:
    if HAS_SYNC_MODEL:
        try:
            Sincronizacao.objects.create(tipo= 'export', sucesso= sucesso, mensagem= mensagem)
        except Exception:
            pass


def export_to_sheets(
    sheet_name: str | None = None,
    worksheet_name: str | None = None,
    credentials_path: str | None = None,
    write_header: bool = True,
    append_mode: bool = False,
    user_entered: bool = False,
) -> tuple[bool, str]:
    sheet_name = sheet_name or getattr(settings, 'SHEETS_SPREADSHEET_NAME', 'MinhaPlanilha')
    worksheet_name = worksheet_name or getattr(settings, 'SHEETS_WORKSHEET_NAME', 'Página1')
    credentials_path = credentials_path or getattr(
        settings,
        'GOOGLE_CREDENTIALS_PATH',
        'credentials.json',
    )
    value_input_option = 'USER_ENTERED' if user_entered else 'RAW'

    header = ['Nome', 'Email', 'Idade']

    pessoas_qs = Pessoa.objects.order_by('nome').only('nome', 'email', 'idade')
    rows = [[p.nome, p.email, p.idade] for p in pessoas_qs]
    total = len(rows)

    if total == 0 and not write_header and not append_mode:
        msg = 'Nenhum dado para exportar (0 linhas) e cabeçalho desativado.'
        _log_sync(True, msg)
        return True, msg

    try:
        ws = _get_worksheet(sheet_name, worksheet_name, credentials_path)
    except Exception as e:
        msg = f'Falha ao autenticar/abrir planilha/aba: {e}'
        _log_sync(False, msg)
        return False, msg

    try:
        if append_mode:
            if write_header:
                current = ws.get_all_values()
                if len(current) == 0:
                    data = [header] + rows
                    if data:
                        ws.update('A1', data, value_input_option= value_input_option)
                        msg = (
                            f'{total} registros exportados (com cabeçalho) para '
                            f'"{sheet_name}" → "{worksheet_name}" (append inicial).'
                        )
                        _log_sync(True, msg)
                        return True, msg

            if rows:
                ws.append_rows(rows, value_input_option= value_input_option)

            msg = f'{total} registros anexados a "{sheet_name}" → "{worksheet_name}".'
            _log_sync(True, msg)
            return True, msg

        ws.clear()
        data = [header] + rows if write_header else rows
        if data:
            ws.update('A1', data, value_input_option= value_input_option)

        msg = f'{total} registros exportados para "{sheet_name}" → "{worksheet_name}".'
        _log_sync(True, msg)
        return True, msg

    except Exception as e:
        msg = f'Falha ao exportar para o Sheets: {e}'
        _log_sync(False, msg)
        return False, msg


class Command(BaseCommand):
    help = 'Exporta dados do modelo Pessoa para o Google Sheets (rápido, com batch update).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--sheet',
            dest= 'sheet',
            default= getattr(settings, 'SHEETS_SPREADSHEET_NAME', 'MinhaPlanilha'),
            help= (
                'Nome da planilha (Spreadsheet). '
                'Default: settings.SHEETS_SPREADSHEET_NAME ou "MinhaPlanilha".'
            ),
        )
        parser.add_argument(
            '--worksheet',
            dest= 'worksheet',
            default= getattr(settings, 'SHEETS_WORKSHEET_NAME', 'Página1'),
            help= (
                'Nome da aba (Worksheet). '
                'Default: settings.SHEETS_WORKSHEET_NAME ou "Página1".'
            ),
        )
        parser.add_argument(
            '--credentials',
            dest= 'credentials',
            default= getattr(settings, 'GOOGLE_CREDENTIALS_PATH', 'credentials.json'),
            help= (
                'Caminho para o JSON da Service Account. '
                'Default: settings.GOOGLE_CREDENTIALS_PATH ou "credentials.json".'
            ),
        )
        parser.add_argument(
            '--no-header',
            action= 'store_true',
            dest= 'no_header',
            help= 'Não escreve a linha de cabeçalho.',
        )
        parser.add_argument(
            '--append',
            action= 'store_true',
            dest= 'append',
            help= 'Em vez de limpar, apenas anexa as linhas no final.',
        )
        parser.add_argument(
            '--user-entered',
            action= 'store_true',
            dest= 'user_entered',
            help= (
                'Escrever com USER_ENTERED (aplica formatação/conversões do Sheets). '
                'Default: RAW.'
            ),
        )

    def handle(self, *args, **options):
        ok, msg = export_to_sheets(
            sheet_name= options['sheet'],
            worksheet_name= options['worksheet'],
            credentials_path= options['credentials'],
            write_header= not options['no_header'],
            append_mode= options['append'],
            user_entered= options['user_entered'],
        )

        if ok:
            self.stdout.write(self.style.SUCCESS(msg))
        else:
            raise CommandError(msg)