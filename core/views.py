from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from .models import Pessoa, Sincronizacao
from .sheets import import_from_sheets, export_to_sheets


def _render_alert(success: bool, msg: str) -> HttpResponse:
    css = 'success' if success else 'danger'
    html = f"<div class='alert alert-{css} mb-3' role='alert'>{msg}</div>"
    return HttpResponse(html)


@method_decorator(login_required, name= 'dispatch')
class IndexView(TemplateView):
    template_name = 'core/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['pessoas'] = Pessoa.objects.order_by('nome')
        ctx['ultimas_syncs'] = Sincronizacao.objects.order_by('-data')[:10]
        ctx['total_pessoas'] = Pessoa.objects.count()
        return ctx


@require_POST
def importar_view(request):
    ok, msg = import_from_sheets()
    prefix = 'Importação concluída' if ok else 'Falha na importação'
    final_msg = f'{prefix}: {msg}'

    if request.headers.get('HX-Request') == 'true':
        return _render_alert(ok, final_msg)

    if ok:
        messages.success(request, final_msg)
    else:
        messages.error(request, final_msg)

    return redirect('core:index')


@require_POST
def exportar_view(request):
    ok, msg = export_to_sheets()
    prefix = 'Exportação concluída' if ok else 'Falha na exportação'
    final_msg = f'{prefix}: {msg}'

    if request.headers.get('HX-Request') == 'true':
        return _render_alert(ok, final_msg)

    if ok:
        messages.success(request, final_msg)
    else:
        messages.error(request, final_msg)

    return redirect('core:index')
