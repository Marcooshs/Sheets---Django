from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db import transaction

import gspread
from oauth2client.service_account import ServiceAccountCredentials

from core.models import Pessoa
try:
    from core.models import Sincronizacao
    HAS_SYNC_MODEL = True
except Exception:
    HAS_SYNC_MODEL = False


SCOPE = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive',
]


def _normalize_key(s: str) -> str:
    return (s or '').strip().lower()


def _get_ws(spreadsheet_name: str, worksheet_name: str, credentials_path: str):
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_path, SCOPE)
    client = gspread.authorize(creds)
    sh = client.open(spreadsheet_name)
    return sh.worksheet(worksheet_name)


def _log_sync(tipo: str, sucesso: bool, mensagem: str) -> None:
    if HAS_SYNC_MODEL:
        try:
            Sincronizacao.objects.create(tipo= tipo, sucesso= sucesso, mensagem= mensagem)
        except Exception:
            pass


def import_from_sheets(
    sheet: str | None = None,
    worksheet: str | None = None,
    credentials: str | None = None,
    header_row: int = 1,
    dry_run: bool = False,
    truncate: bool = False,
) -> tuple[bool, str]:

    sheet_name = sheet or getattr(settings, 'SHEETS_SPREADSHEET_NAME', 'MinhaPlanilha')
    worksheet_name = worksheet or getattr(settings, 'SHEETS_WORKSHEET_NAME', 'Página1')
    credentials_path = credentials or getattr(
        settings, 'GOOGLE_CREDENTIALS_PATH', 'credentials.json',
    )

    # 1) abre planilha/aba
    try:
        ws = _get_ws(sheet_name, worksheet_name, credentials_path)
    except Exception as e:
        msg = f'Não foi possível abrir a planilha/aba: {e}'
        _log_sync('import', False, msg)
        return False, msg

    # 2) lê os dados
    try:
        records = ws.get_all_records(head= header_row)
    except Exception as e:
        msg = f'Falha ao ler dados do Sheets: {e}'
        _log_sync('import', False, msg)
        return False, msg

    # 3) nenhum dado
    if not records:
        msg = 'Nenhum dado encontrado na planilha (após o cabeçalho).'
        _log_sync('import', True, msg)
        return True, msg

    # 4) valida cabeçalho
    norm_map = {_normalize_key(k): k for k in records[0].keys()}
    required = {'nome', 'email', 'idade'}
    missing = [col for col in required if col not in norm_map]
    if missing:
        msg = (
            'Cabeçalho inválido. Faltando colunas: '
            + ', '.join(missing)
            + '. As colunas obrigatórias são: Nome, Email, Idade.'
        )
        _log_sync('import', False, msg)
        return False, msg

    created = 0
    updated = 0
    skipped = 0
    errors = 0

    # 5) truncate opcional
    if truncate and not dry_run:
        try:
            Pessoa.objects.all().delete()
        except Exception as e:
            msg = f'Erro ao executar TRUNCATE de Pessoa: {e}'
            _log_sync('import', False, msg)
            return False, msg

    # 6) loop principal dentro de transação
    try:
        with transaction.atomic():
            for idx, row in enumerate(records, start= header_row + 1):
                try:
                    email = (row.get(norm_map['email']) or '').strip()
                    nome = (row.get(norm_map['nome']) or '').strip()
                    idade_raw = row.get(norm_map['idade'])

                    if not email:
                        skipped += 1
                        continue

                    idade = 0
                    if idade_raw not in (None, ''):
                        try:
                            idade = int(str(idade_raw).strip())
                        except Exception:
                            skipped += 1
                            continue

                    if dry_run:
                        if Pessoa.objects.filter(email= email).exists():
                            updated += 1
                        else:
                            created += 1
                        continue

                    obj, is_created = Pessoa.objects.update_or_create(
                        email= email,
                        defaults= {'nome': nome, 'idade': idade},
                    )
                    if is_created:
                        created += 1
                    else:
                        updated += 1
                except Exception:
                    errors += 1
                    continue
    except Exception as e:
        msg = f'Erro durante a importação (transação revertida): {e}'
        _log_sync('import', False, msg)
        return False, msg

    msg = (
        'Importação concluída: '
        f'{created} criados, {updated} atualizados, {skipped} pulados, {errors} erros.'
    )
    if truncate and not dry_run:
        msg += ' (TRUNCATE aplicado antes da importação.)'

    _log_sync('import', True, msg)
    return True, msg


class Command(BaseCommand):
    help = (
        'Importa dados do Google Sheets para o banco (modelo Pessoa). '
        'Requer colunas Nome, Email, Idade.'
    )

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
            '--header-row',
            dest= 'header_row',
            type= int,
            default= 1,
            help= 'Número da linha do cabeçalho na planilha. Default: 1.',
        )
        parser.add_argument(
            '--dry-run',
            action= 'store_true',
            dest= 'dry_run',
            help= 'Simula a importação sem salvar no banco.',
        )
        parser.add_argument(
            '--truncate',
            action= 'store_true',
            dest= 'truncate',
            help= 'APAGA TODOS os registros de Pessoa antes de importar (cuidado!).',
        )

    def handle(self, *args, **options):
        ok, msg = import_from_sheets(
            sheet= options['sheet'],
            worksheet= options['worksheet'],
            credentials= options['credentials'],
            header_row= options['header_row'],
            dry_run= options['dry_run'],
            truncate= options['truncate'],
        )

        if not ok:
            raise CommandError(msg)

        if msg.startswith('Nenhum dado encontrado na planilha'):
            self.stdout.write(self.style.WARNING(msg))
        else:
            self.stdout.write(self.style.SUCCESS(msg))
