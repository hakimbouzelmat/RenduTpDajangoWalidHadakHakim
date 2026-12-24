import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import IdeeForm
from .models import Idee, Vote

logger = logging.getLogger(__name__)


def liste(request):
    idees = (
        Idee.objects.exclude(statut=Idee.Statut.ECARTEE)
        .select_related("auteur")
        .annotate(nb_votes=Count("votes"))
        .order_by("-nb_votes", "-creee_le")
    )
    return render(request, "idees/liste.html", {"idees": idees})


def detail(request, pk):
    idee = get_object_or_404(
        Idee.objects.select_related("auteur").annotate(nb_votes=Count("votes")),
        pk=pk,
    )
    return render(request, "idees/detail.html", {"idee": idee})


@login_required
def proposer(request):
    if request.method == "POST":
        form = IdeeForm(request.POST)
        if form.is_valid():
            idee = form.save(commit=False)
            idee.auteur = request.user
            idee.save()
            messages.success(request, "Votre idée a bien été proposée.")
            return redirect("idees:detail", pk=idee.pk)
    else:
        form = IdeeForm()
    return render(request, "idees/formulaire.html", {"form": form})


@require_POST
@login_required
def voter(request, pk):
    idee = get_object_or_404(Idee, pk=pk)
    if idee.auteur == request.user:
        raise PermissionDenied
    _, cree = Vote.objects.get_or_create(idee=idee, votant=request.user)
    if cree:
        messages.success(request, "Votre vote a été enregistré.")
    else:
        messages.info(request, "Vous avez déjà voté pour cette idée.")
    return redirect("idees:detail", pk=idee.pk)


@permission_required("idees.moderer_idee", raise_exception=True)
def moderation(request):
    idees = Idee.objects.filter(statut=Idee.Statut.PROPOSEE).select_related("auteur")
    return render(request, "idees/moderation.html", {"idees": idees})


@require_POST
@permission_required("idees.moderer_idee", raise_exception=True)
def changer_statut(request, pk):
    idee = get_object_or_404(Idee, pk=pk)
    statut = request.POST.get("statut")
    if statut not in (Idee.Statut.RETENUE, Idee.Statut.ECARTEE):
        return HttpResponseBadRequest("Statut inconnu")
    idee.statut = statut
    idee.save(update_fields=["statut"])
    logger.info(
        "moderation : idee %s passee en %s par %s", idee.pk, statut, request.user.username
    )
    return redirect("idees:moderation")
