#!/usr/bin/env python3
"""Génère les pages statiques par thème, les données structurées et le sitemap.

Le moteur de recherche du site vit dans le navigateur : sans JavaScript, un robot
ne voit aucun outil. Ces pages donnent au catalogue une existence en HTML pur —
une page par thème, avec titre, description et liens réels — et servent d'entrées
de longue traîne pour la recherche.

    python3 tools/generer_pages.py
"""

import hashlib
import html
import json
import os
import posixpath
import re
import unicodedata
from datetime import date
from urllib.parse import urlparse

try:
    from translations import all_locales, published_locales
except ImportError:  # importé comme module depuis la racine du dépôt
    from tools.translations import all_locales, published_locales

HERE = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(HERE)
WWW = os.path.join(RACINE, "www")
DOMAINE = "https://sustainableit-tools.isit-europe.org"

LANGUES = {
    "fr": {
        "code": "fr",
        "dossier": "",
        "racine": "../",
        "dossier_theme": "themes",
        "titre_site": "Boîte à outils NR",
        "nav": [("../", "Outils"), ("../a-propos.html", "À propos"),
                ("https://institutnr.org", "Site de l'INR")],
        "autre_langue": ("../en/", "English", "en"),
        "intro": "{n} ressources du numérique responsable classées dans le thème « {theme} », "
                 "sélectionnées et vérifiées par l'Institut du Numérique Responsable.",
        "meta_accueil": "La Boîte à outils NR : {n} outils, guides et référentiels du numérique "
                        "responsable, sélectionnés par l'INR. Tous les liens sont vérifiés.",
        "intro_court": "{n} ressources du numérique responsable : {theme}. Sélection vérifiée "
                       "par l'INR.",
        "meta_fiche": "{description} Ressource « {theme} » sélectionnée par l'INR.",
        "og_accueil": "{n} outils du numérique responsable, filtrables par thème, public et type. "
                      "Liens vérifiés.",
        "retour": "Filtrer tout le catalogue sur ce thème",
        "tous": "Tous les thèmes",
        "verifie": "Lien vérifié le",
        "doute": "Lien à revérifier",
        "gratuit": "Gratuit",
        "payant": "Payant",
        "sommaire_titre": "Le catalogue par thème",
        "sommaire_intro": "Chaque thème rassemble les ressources d'un même domaine du numérique "
                          "responsable. La recherche complète, avec tous les filtres, reste sur "
                          "la page d'accueil.",
        "ressources": "ressources",
        "dossier_outil": "outils",
        "acceder": "Accéder à la ressource",
        "site_officiel": "Site officiel",
        "a_propos_ressource": "À propos de cette ressource",
        "voisines": "Dans le même thème",
        "accueil": "Accueil",
        "champ": {"theme": "Thème", "type": "Type", "profil": "Public visé",
                  "cout": "Accès", "domaine": "Domaine technique",
                  "tags": "Mots-clés", "verif": "Lien vérifié le"},
    },
    "en": {
        "code": "en",
        "dossier": "en",
        "racine": "../../",
        "dossier_theme": "topics",
        "titre_site": "Sustainable IT Toolbox",
        "nav": [("../", "Tools"), ("../../a-propos.html", "About"),
                ("https://institutnr.org", "ISIT website")],
        "autre_langue": ("../../", "Français", "fr"),
        "intro": "{n} sustainable IT resources filed under « {theme} », selected and checked by "
                 "the Institute for Sustainable IT (ISIT).",
        "intro_court": "{n} sustainable IT resources: {theme}. Selected and checked by ISIT.",
        "meta_fiche": "{description} A « {theme} » resource selected by ISIT.",
        "meta_accueil": "The Sustainable IT Toolbox: {n} sustainable IT tools, guides and frameworks "
                        "curated by the Institute for Sustainable IT (ISIT). Every link is checked.",
        "og_accueil": "{n} sustainable IT tools, filterable by topic, audience and type. "
                      "Links checked.",
        "retour": "Filter the whole catalogue on this topic",
        "tous": "All topics",
        "verifie": "Link checked on",
        "doute": "Link needs rechecking",
        "gratuit": "Free",
        "payant": "Paid",
        "sommaire_titre": "The catalogue by topic",
        "sommaire_intro": "Each topic gathers the resources of one area of sustainable IT. The "
                          "full search, with every filter, stays on the home page.",
        "ressources": "resources",
        "dossier_outil": "tools",
        "acceder": "Open the resource",
        "site_officiel": "Official website",
        "a_propos_ressource": "About this resource",
        "voisines": "Same topic",
        "accueil": "Home",
        "champ": {"theme": "Topic", "type": "Type", "profil": "Audience",
                  "cout": "Access", "domaine": "Technical area",
                  "tags": "Keywords", "verif": "Link checked on"},
    },
}

for _code, _name, _folder, _topics in (
    ("nl", "Nederlands", "nl", "topics"),
    ("es", "Español", "es", "topics"),
    ("de", "Deutsch", "de", "topics"),
):
    LANGUES[_code] = {**LANGUES["en"], "code": _code, "published": False,
                      "dossier": _folder, "dossier_theme": _topics,
                      "dossier_outil": "tools", "titre_site": f"Sustainable IT Toolbox — {_name}"}

# Interface néerlandaise : le catalogue reste masqué jusqu'à validation éditoriale.
LANGUES["nl"].update({
    "titre_site": "Duurzame IT-toolbox",
    "nav": [("../", "Hulpmiddelen"), ("../../a-propos.html", "Over ons"),
            ("https://institutnr.org", "ISIT-website")],
    "autre_langue": ("../../", "Français", "fr"),
    "intro": "{n} hulpmiddelen voor duurzame IT binnen het thema « {theme} », geselecteerd en "
             "gecontroleerd door het Institute for Sustainable IT (ISIT).",
    "meta_accueil": "De Duurzame IT-toolbox: {n} duurzame IT-hulpmiddelen, gidsen en "
                    "referentiekaders, samengesteld door ISIT. Alle links zijn gecontroleerd.",
    "intro_court": "{n} hulpmiddelen voor duurzame IT: {theme}. Geselecteerd door ISIT.",
    "meta_fiche": "{description} Hulpmiddel « {theme} », geselecteerd door ISIT.",
    "og_accueil": "{n} duurzame IT-hulpmiddelen, filterbaar op thema, doelgroep en type. "
                  "Links gecontroleerd.",
    "retour": "De volledige catalogus op dit thema filteren",
    "tous": "Alle thema's",
    "verifie": "Link gecontroleerd op",
    "doute": "Link opnieuw controleren",
    "gratuit": "Gratis",
    "payant": "Betaald",
    "sommaire_titre": "De catalogus per thema",
    "sommaire_intro": "Elk thema bundelt hulpmiddelen over één domein van duurzame IT. De volledige "
                      "zoekfunctie, met alle filters, staat op de startpagina.",
    "ressources": "hulpmiddelen",
    "acceder": "Naar de bron",
    "site_officiel": "Officiële website",
    "a_propos_ressource": "Over deze bron",
    "voisines": "Binnen hetzelfde thema",
    "accueil": "Home",
    "champ": {"theme": "Thema", "type": "Type", "profil": "Doelgroep",
              "cout": "Toegang", "domaine": "Technisch domein",
              "tags": "Trefwoorden", "verif": "Link gecontroleerd op"},
})
# Interface allemande.
LANGUES["de"].update({
    "titre_site": "Toolbox für nachhaltige IT",
    "nav": [("../", "Werkzeuge"), ("../../a-propos.html", "Über uns"),
            ("https://institutnr.org", "ISIT-Website")],
    "autre_langue": ("../../", "Français", "fr"),
    "intro": "{n} Ressourcen für nachhaltige IT zum Thema « {theme} », ausgewählt und "
             "geprüft vom Institute for Sustainable IT (ISIT).",
    "meta_accueil": "Die Toolbox für nachhaltige IT: {n} Werkzeuge, Leitfäden und Referenzrahmen "
                    "für nachhaltige IT, ausgewählt vom ISIT. Alle Links sind geprüft.",
    "intro_court": "{n} Ressourcen für nachhaltige IT: {theme}. Ausgewählt vom ISIT.",
    "meta_fiche": "{description} Ressource « {theme} », ausgewählt vom ISIT.",
    "og_accueil": "{n} Werkzeuge für nachhaltige IT, filterbar nach Thema, Zielgruppe und Typ. "
                  "Links geprüft.",
    "retour": "Den gesamten Katalog nach diesem Thema filtern",
    "tous": "Alle Themen",
    "verifie": "Link geprüft am",
    "doute": "Link erneut prüfen",
    "gratuit": "Kostenlos",
    "payant": "Kostenpflichtig",
    "sommaire_titre": "Der Katalog nach Themen",
    "sommaire_intro": "Jedes Thema bündelt Ressourcen aus einem Bereich der nachhaltigen IT. Die "
                      "vollständige Suche mit allen Filtern finden Sie auf der Startseite.",
    "ressources": "Ressourcen",
    "acceder": "Zur Ressource",
    "site_officiel": "Offizielle Website",
    "a_propos_ressource": "Über diese Ressource",
    "voisines": "Im selben Thema",
    "accueil": "Startseite",
    "champ": {"theme": "Thema", "type": "Typ", "profil": "Zielgruppe",
              "cout": "Zugang", "domaine": "Technischer Bereich",
              "tags": "Schlagwörter", "verif": "Link geprüft am"},
})
LANGUES["fr"]["published"] = True
LANGUES["en"]["published"] = True
LANGUES["nl"]["published"] = True
LANGUES["de"]["published"] = True


# Libellés des catalogues fr, en, nl et de : un libellé oublié ici prive les fiches
# de cette langue du type SoftwareApplication ou de leur offre gratuite.
TYPES_OUTIL = ("Outil", "Tool", "Hulpmiddel", "Werkzeug")
COUTS_GRATUITS = ("Gratuit", "Free", "Gratis", "Kostenlos")

def selecteur_langues(lang, profondeur, page_url=None):
    """Sélecteur de langue replié par défaut.

    Un <details>/<summary> natif plutôt qu'une liste de liens à plat : la
    même bascule fonctionne au clavier et au lecteur d'écran sans une ligne
    de JavaScript, et une liste à plat n'aurait pas tenu une fois le
    catalogue étendu à l'espagnol et à l'allemand.
    """
    liens = []
    equivalents = (ALTERNATES.get(page_url) or PAGE_ALTERNATES.get(page_url)
                   if page_url else None)
    page_path = posixpath.dirname(urlparse(page_url).path) if page_url else ""
    for locale in published_locales():
        code = locale["code"]
        conf = LANGUES[code]
        prefixe = conf["dossier"] + "/" if conf["dossier"] else ""
        cible = equivalents.get(code) if equivalents else None
        if cible and page_url:
            href = posixpath.relpath(urlparse(cible).path, start=page_path)
        else:
            href = profondeur + prefixe
        courant_attr = ' aria-current="true"' if code == lang else ""
        liens.append(
            f'          <li><a href="{e(href)}" lang="{code}" hreflang="{code}"{courant_attr}>'
            f'{e(locale["native_name"])}</a></li>'
        )
    # Le code (FR/EN/NL) plutôt que le nom traduit : « Français » resterait
    # affiché une fois la page passée en anglais puisque c'est la langue
    # actuelle qui parle d'elle-même dans sa propre langue — un code à deux
    # lettres, lui, ne dépend d'aucune langue et ne trompe personne.
    etiquette = {"fr": "Choisir la langue", "nl": "Kies een taal", "de": "Sprache wählen"}.get(lang, "Choose language")
    return (f'      <details class="entete__langues">\n'
            f'        <summary aria-label="{e(etiquette)}">'
            f'<span aria-hidden="true">\U0001F310</span> {lang.upper()}</summary>\n'
            f'        <ul>\n' + "\n".join(liens) + "\n        </ul>\n"
            f'      </details>')


def empreinte(chemin_relatif):
    """Huit caractères de hachage, ajoutés en paramètre d'URL.

    Le cache navigateur est réglé sur un an pour le CSS et le JS : sans cette
    empreinte, un visiteur garderait l'ancienne version pendant douze mois après
    une correction. Elle change à chaque modification du fichier, et seulement là.
    """
    chemin = os.path.join(WWW, chemin_relatif)
    with open(chemin, "rb") as fichier:
        return hashlib.sha256(fichier.read()).hexdigest()[:8]


VERSIONS = {}


def slug(valeur):
    valeur = unicodedata.normalize("NFKD", str(valeur))
    valeur = "".join(c for c in valeur if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "-", valeur).strip("-").lower()


def e(texte):
    return html.escape(str(texte or ""), quote=True)


def date_lisible(iso, lang):
    if lang == "en" or not iso or iso.count("-") != 2:
        return iso
    a, m, j = iso.split("-")
    return f"{j}.{m}.{a}" if lang == "de" else f"{j}/{m}/{a}"


def entete(lang, conf, titre, description, canonique, profondeur, og_type="website"):
    """profondeur = préfixe relatif vers la racine du site."""
    def lien_nav(url, libelle):
        cible = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
        return f'      <a href="{e(url)}"{cible}>{e(libelle)}</a>'

    nav = "\n".join(
        lien_nav(url, libelle)
        for url, libelle in conf["nav"]
    )
    logo = "inr-logo-horizontal-couleur.svg" if lang == "fr" else "logo-isit.png"
    logo_alt = ""
    nom_institut = ("Institut du Numérique Responsable" if lang == "fr"
                    else "Institute for Sustainable IT")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
<link rel="canonical" href="{e(canonique)}">{liens_alternes(canonique)}
<link rel="icon" href="{profondeur}favicon.ico">
<link rel="stylesheet" href="{profondeur}assets/style.css?v={VERSIONS['css']}">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{e(canonique)}">
<meta property="og:site_name" content="{e(conf['titre_site'])}">
<meta property="og:locale" content="{ {'fr': 'fr_FR', 'nl': 'nl_NL', 'de': 'de_DE'}.get(lang, 'en_US') }">
<meta property="og:image" content="{DOMAINE}/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(conf['titre_site'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(titre)}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{DOMAINE}/assets/og-image.png">
</head>
<body>

<a class="lien-evitement" href="#contenu">{ {"fr": "Aller au contenu", "nl": "Ga naar de inhoud", "de": "Zum Inhalt springen"}.get(lang, "Skip to content") }</a>

<header class="entete">
  <div class="entete__inner">
    <a class="entete__marque" href="{profondeur}{conf['dossier'] + '/' if conf['dossier'] else ''}">
      <img class="entete__logo" src="{profondeur}assets/{logo}" alt="{logo_alt}" width="118" height="36" decoding="async">
      <span class="entete__titre">
        <span class="entete__sur-titre">{e(nom_institut)}</span>
        {e(conf['titre_site'])}
      </span>
    </a>
    <nav class="entete__nav" aria-label="{ {"fr": "Navigation principale", "nl": "Hoofdnavigatie", "de": "Hauptnavigation"}.get(lang, "Main navigation") }">
{nav}
{selecteur_langues(lang, profondeur, canonique)}
    </nav>
  </div>
</header>
"""


def pied(lang, profondeur):
    conf = LANGUES[lang]
    # « en/topics/ » écrit en dur ici, avant l'ajout du néerlandais, envoyait
    # aussi les pages nl vers le sommaire anglais — lien faux, silencieux.
    topics = f"{profondeur}{conf['dossier'] + '/' if conf['dossier'] else ''}{conf['dossier_theme']}/"
    if lang == "fr":
        corps = f"""      <p>
        Boîte à outils du Numérique Responsable, maintenue par l'
        <a href="https://institutnr.org" target="_blank" rel="noopener">Institut du Numérique Responsable</a>.
      </p>
    </div>
    <div>
      <p><a href="{profondeur}mentions-legales.html">Mentions légales</a> · <a href="{profondeur}a-propos.html">À propos</a> · <a href="{topics}">Tous les thèmes</a></p>
      <p>Site statique. <a href="{profondeur}mentions-legales.html">Mesure d'audience sans cookie</a>.</p>"""
    elif lang == "nl":
        corps = f"""      <p>
        Duurzame IT-toolbox, onderhouden door het
        <a href="https://institutnr.org" target="_blank" rel="noopener">Institute for Sustainable IT (ISIT)</a>.
      </p>
    </div>
    <div>
      <p><a href="{profondeur}mentions-legales.html" lang="fr" hreflang="fr">Legal notice</a> · <a href="{topics}">Alle thema's</a></p>
      <p>Statische site. Cookievrije meting.</p>"""
    elif lang == "de":
        corps = f"""      <p>
        Toolbox für nachhaltige IT, betreut vom
        <a href="https://institutnr.org" target="_blank" rel="noopener">Institute for Sustainable IT (ISIT)</a>.
      </p>
    </div>
    <div>
      <p><a href="{profondeur}mentions-legales.html" lang="fr" hreflang="fr">Impressum (französisch)</a> · <a href="{topics}">Alle Themen</a></p>
      <p>Statische Website. Reichweitenmessung ohne Cookies.</p>"""
    else:
        corps = f"""      <p>
        Sustainable IT Toolbox, maintained by the
        <a href="https://institutnr.org" target="_blank" rel="noopener">Institute for Sustainable IT (ISIT)</a>.
      </p>
    </div>
    <div>
      <p><a href="{profondeur}mentions-legales.html" lang="fr" hreflang="fr">Legal notice</a> · <a href="{topics}">All topics</a></p>
      <p>Static site. Cookieless analytics.</p>"""
    return f"""
<footer class="pied">
  <div class="pied__inner">
    <div>
{corps}
    </div>
  </div>
</footer>

<script src="{profondeur}assets/matomo.js?v={VERSIONS['matomo']}" defer></script>

</body>
</html>
"""


def carte_html(outil, conf, lang):
    """Une fiche, en HTML pur : c'est ce que voit un robot d'indexation."""
    morceaux = [f'      <p class="carte__theme">{e(outil["theme"])}</p>']

    # Le titre mène à la fiche interne : c'est elle qui donne à la ressource une
    # adresse citable, par un moteur comme par un modèle de langage.
    lien = (f'<a href="../{conf["dossier_outil"]}/{e(outil["id"])}.html">'
            f'{e(outil["nom"])}</a>')
    morceaux.append(f'      <h3 class="carte__titre">{lien}</h3>')

    if outil.get("description"):
        texte = outil["description"]
        if len(texte) > 260:
            texte = texte[:260].rsplit(" ", 1)[0] + "…"
        morceaux.append(f'      <p class="carte__desc">{e(texte)}</p>')

    etiquettes = []
    if outil.get("type"):
        etiquettes.append(f'<span class="etiquette">{e(outil["type"])}</span>')
    if outil.get("cout") in ("Gratuit", "Free"):
        etiquettes.append(f'<span class="etiquette etiquette--gratuit">{e(conf["gratuit"])}</span>')
    elif outil.get("cout") in ("Payant", "Paid"):
        etiquettes.append(f'<span class="etiquette etiquette--payant">{e(conf["payant"])}</span>')
    if outil.get("profil"):
        etiquettes.append(f'<span class="etiquette">{e(outil["profil"])}</span>')
    if etiquettes:
        morceaux.append('      <div class="carte__meta">' + "".join(etiquettes) + "</div>")

    if outil.get("lien_ok") != "interne":
        doute = outil.get("lien_ok") == "a-verifier"
        libelle = conf["doute"] if doute else f'{conf["verifie"]} {date_lisible(outil.get("verifie_le"), lang)}'
        classe = "verif verif--doute" if doute else "verif"
        morceaux.append(f'      <p class="{classe}">{e(libelle)}</p>')

    return '    <li class="carte">\n' + "\n".join(morceaux) + "\n    </li>"


def titre_court(complet, nom, conf):
    """Google coupe vers 60 caractères : on retire le détail, puis la marque."""
    for titre in (f"{complet} | {conf['titre_site']}", f"{nom} | {conf['titre_site']}"):
        if len(titre) <= 60:
            return titre
    return nom


def page_outil(outil, voisines, conf, lang, url_page, url_theme):
    """Une fiche par ressource : l'unité que Google indexe et qu'un modèle cite."""
    profondeur = conf["racine"]
    nom = outil["nom"]
    description = outil.get("description") or f"{nom} — ressource du numérique responsable."
    resume = description if len(description) <= 155 else description[:152].rsplit(" ", 1)[0] + "…"
    # Google coupe vers 60 caractères : le thème ne figure que s'il tient.
    titre = titre_court(f"{nom} — {outil['theme']}", nom, conf)
    # Une description trop courte ne décrit rien dans les résultats : on la situe.
    if len(resume) < 70:
        complement = conf["meta_fiche"].format(description=resume.rstrip(". ") + ".",
                                               theme=outil["theme"])
        if len(complement) <= 160:
            resume = complement

    # --- fil d'Ariane, repris en données structurées plus bas ---------------
    accueil = f"{profondeur}{conf['dossier'] + '/' if conf['dossier'] else ''}"
    fil = (f'<p class="chapeau"><a href="{accueil}">{e(conf["accueil"])}</a> · '
           f'<a href="../{conf["dossier_theme"]}/{slug(outil["theme"])}.html">'
           f'{e(outil["theme"])}</a></p>')

    lignes = []
    for cle, libelle in (("theme", conf["champ"]["theme"]), ("type", conf["champ"]["type"]),
                         ("profil", conf["champ"]["profil"]), ("domaine", conf["champ"]["domaine"])):
        if outil.get(cle):
            valeur = outil[cle]
            if cle == "theme":
                valeur = (f'<a href="../{conf["dossier_theme"]}/{slug(valeur)}.html">'
                          f'{e(valeur)}</a>')
            else:
                valeur = e(valeur)
            lignes.append(f"      <tr><th scope=\"row\">{e(libelle)}</th><td>{valeur}</td></tr>")
    if outil.get("cout"):
        cout = conf["gratuit"] if outil["cout"] in ("Gratuit", "Free") else (
            conf["payant"] if outil["cout"] in ("Payant", "Paid") else outil["cout"])
        lignes.append(f'      <tr><th scope="row">{e(conf["champ"]["cout"])}</th>'
                      f"<td>{e(cout)}</td></tr>")
    if outil.get("tags"):
        jetons = ", ".join(e(t) for t in outil["tags"])
        lignes.append(f'      <tr><th scope="row">{e(conf["champ"]["tags"])}</th>'
                      f"<td>{jetons}</td></tr>")
    if outil.get("lien_ok") != "interne":
        etat = (conf["doute"] if outil.get("lien_ok") == "a-verifier"
                else date_lisible(outil.get("verifie_le"), lang))
        lignes.append(f'      <tr><th scope="row">{e(conf["champ"]["verif"])}</th>'
                      f"<td>{e(etat)}</td></tr>")

    if outil.get("url"):
        action = (f'  <p><a class="plus" style="display:inline-block;margin:0" '
                  f'href="{e(outil["url"])}" target="_blank" rel="noopener">'
                  f'{e(conf["acceder"])} →</a></p>\n'
                  f'  <p><small>{e(conf["site_officiel"])} : '
                  f'<a href="{e(outil["url"])}" target="_blank" rel="noopener">'
                  f'{e(outil["url"])}</a></small></p>')
    else:
        action = (f'  <p><a class="plus" style="display:inline-block;margin:0" '
                  f'href="{accueil}?fiche={e(outil["id"])}">'
                  f'{e(conf["acceder"])} →</a></p>')

    # --- contenu de la fiche juridique, s'il y en a un ----------------------
    loi = ""
    if outil.get("loi"):
        blocs = []
        concernes_lbl = {"fr": "Qui est concerné", "nl": "Wie is betrokken", "de": "Wer ist betroffen"}.get(lang, "Who is concerned")
        depuis_lbl = {"fr": "En vigueur depuis", "nl": "Van kracht sinds", "de": "In Kraft seit"}.get(lang, "In force since")
        contenu_lbl = {"fr": "Contenu de la loi", "nl": "Inhoud van de wet", "de": "Inhalt des Gesetzes"}.get(lang, "Content")
        sanctions_lbl = {"fr": "Sanctions", "nl": "Sancties", "de": "Sanktionen"}.get(lang, "Penalties")
        for titre_bloc, valeur in ((concernes_lbl, outil["loi"].get("concernes")),
                                   (depuis_lbl, outil["loi"].get("depuis"))):
            if valeur:
                blocs.append(f"  <h2>{e(titre_bloc)}</h2>\n  <p>{e(valeur)}</p>")
        if outil["loi"].get("contenu"):
            blocs.append(f"  <h2>{e(contenu_lbl)}</h2>")
            for partie in outil["loi"]["contenu"]:
                if partie.get("type") == "liste":
                    items = "".join(f"<li>{e(i)}</li>" for i in partie.get("items", []))
                    blocs.append(f"  <ul>{items}</ul>")
                else:
                    blocs.append(f'  <p>{e(partie.get("texte"))}</p>')
        if outil["loi"].get("sanctions"):
            blocs.append(f"  <h2>{e(sanctions_lbl)}</h2>\n"
                         f'  <p>{e(outil["loi"]["sanctions"])}</p>')
        loi = "\n" + "\n".join(blocs) + "\n"

    voisines_html = ""
    if voisines:
        elements = "\n".join(
            f'    <li><a href="{e(v["id"])}.html">{e(v["nom"])}</a></li>' for v in voisines)
        voisines_html = (f'\n  <h2>{e(conf["voisines"])}</h2>\n  <ul>\n{elements}\n  </ul>\n'
                         f'  <p><a href="../{conf["dossier_theme"]}/{slug(outil["theme"])}.html">'
                         f'{e(outil["theme"])} →</a></p>\n')

    page = entete(lang, conf, titre, resume, url_page, profondeur, og_type="article")
    page += jsonld_outil(outil, url_page, url_theme, conf, lang)
    page += f"""

<main class="page" id="contenu">
  {fil}
  <h1>{e(nom)}</h1>
  <p class="chapeau">{e(description)}</p>
{action}

  <h2>{e(conf['a_propos_ressource'])}</h2>
  <table>
    <tbody>
{chr(10).join(lignes)}
    </tbody>
  </table>
{loi}{voisines_html}</main>
"""
    return page + pied(lang, profondeur)


def categorie_schema(outil):
    """applicationCategory attend une valeur de schema.org, pas un thème du site."""
    domaine = (outil.get("domaine") or "").lower()
    return "DeveloperApplication" if domaine in ("back-end", "front-end") else "UtilitiesApplication"


def jsonld_outil(outil, url_page, url_theme, conf, lang):
    type_schema = "SoftwareApplication" if outil.get("type") in TYPES_OUTIL else "CreativeWork"
    fiche = {
        "@type": type_schema,
        "name": outil["nom"],
        "url": url_page,
        "inLanguage": lang,
    }
    if type_schema == "SoftwareApplication":
        fiche["applicationCategory"] = categorie_schema(outil)
    if outil.get("description"):
        fiche["description"] = outil["description"]
    if outil.get("url"):
        fiche["sameAs"] = outil["url"]
        fiche["installUrl" if type_schema == "SoftwareApplication" else "mainEntityOfPage"] = outil["url"]
    if outil.get("cout") in COUTS_GRATUITS:
        fiche["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}
    if outil.get("tags"):
        fiche["keywords"] = ", ".join(outil["tags"])
    if outil.get("profil"):
        fiche["audience"] = {"@type": "Audience", "audienceType": outil["profil"]}
    if outil.get("verifie_le"):
        fiche["dateModified"] = outil["verifie_le"]

    nom_institut = ("Institut du Numérique Responsable" if lang == "fr"
                    else "Institute for Sustainable IT")
    donnees = {
        "@context": "https://schema.org",
        "@graph": [
            fiche,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": conf["accueil"],
                     "item": DOMAINE + "/" + (conf["dossier"] + "/" if conf["dossier"] else "")},
                    {"@type": "ListItem", "position": 2, "name": outil["theme"],
                     "item": url_theme},
                    {"@type": "ListItem", "position": 3, "name": outil["nom"], "item": url_page},
                ],
            },
        ],
    }
    return ('<script type="application/ld+json">'
            + json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


def jsonld_theme(theme, outils, url_page, lang):
    elements = []
    for rang, outil in enumerate(outils, 1):
        element = {
            "@type": "ListItem",
            "position": rang,
            "item": {
                "@type": "SoftwareApplication" if outil.get("type") in TYPES_OUTIL else "CreativeWork",
                "name": outil["nom"],
            },
        }
        if outil.get("type") in TYPES_OUTIL:
            element["item"]["applicationCategory"] = categorie_schema(outil)
        if outil.get("description"):
            element["item"]["description"] = outil["description"][:300]
        if outil.get("url"):
            element["item"]["url"] = outil["url"]
        if outil.get("cout") in COUTS_GRATUITS:
            element["item"]["offers"] = {"@type": "Offer", "price": "0",
                                         "priceCurrency": "EUR"}
        elements.append(element)

    nom_institut = ("Institut du Numérique Responsable" if lang == "fr"
                    else "Institute for Sustainable IT")
    donnees = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": theme,
        "url": url_page,
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": LANGUES[lang]["titre_site"],
                     "url": DOMAINE + "/" + (LANGUES[lang]["dossier"] + "/" if LANGUES[lang]["dossier"] else "")},
        "publisher": {"@type": "Organization", "name": nom_institut,
                      "url": "https://institutnr.org",
                      "sameAs": ["https://github.com/Institut-du-Numerique-Responsable"]},
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(outils),
                       "itemListElement": elements},
    }
    return ('<script type="application/ld+json">'
            + json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


def jsonld_accueil(nombre, lang, url):
    nom_institut = ("Institut du Numérique Responsable" if lang == "fr"
                    else "Institute for Sustainable IT")
    donnees = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": LANGUES[lang]["titre_site"],
        "url": url,
        "inLanguage": lang,
        "description": LANGUES[lang]["meta_accueil"].format(n=nombre),
        "publisher": {"@type": "Organization", "name": nom_institut,
                      "url": "https://institutnr.org",
                      "sameAs": ["https://github.com/Institut-du-Numerique-Responsable"],
                        "logo": DOMAINE + "/assets/" + ("inr-logo-horizontal-couleur.svg" if lang == "fr" else "logo-isit.png")},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint", "urlTemplate": url + "?q={search_term_string}"},
            "query-input": "required name=search_term_string",
        },
    }
    if lang == "fr":
        donnees["alternateName"] = "Boîte à outils du Numérique Responsable"
    return ('<script type="application/ld+json">'
            + json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


def injecter(chemin, marqueur, contenu):
    """Remplace le bloc entre <!-- marqueur --> et <!-- /marqueur -->."""
    with open(chemin, encoding="utf-8") as fichier:
        page = fichier.read()
    debut, fin = f"<!-- {marqueur} -->", f"<!-- /{marqueur} -->"
    bloc = f"{debut}\n{contenu}\n{fin}"
    if debut in page:
        page = re.sub(re.escape(debut) + r".*?" + re.escape(fin), lambda _: bloc, page, flags=re.S)
    else:
        page = page.replace("</head>", bloc + "\n</head>", 1)
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write(page)


ALTERNATES = {}
PAGE_ALTERNATES = {}
# Date de dernière modification réelle de chaque page, pour le sitemap.
DATES_PAGES = {}


def date_outil(outil):
    return max(filter(None, (outil.get("verifie_le"), outil.get("ajoute_le"))), default=None)

THEME_EQUIVALENTS = {
    "Accessibilité & inclusivité": {"en": "Accessibility & inclusion", "nl": "Toegankelijkheid & inclusie", "de": "Barrierefreiheit & Inklusion"},
    "Conception web": {"en": "Web design", "nl": "Webdesign", "de": "Webdesign"},
    "DEEEE et Equipements": {"en": "WEEE & hardware", "nl": "WEEE & hardware", "de": "Elektroschrott & Hardware"},
    "Démarche pour les organisations / entreprises": {"en": "Organisational roadmap", "nl": "Organisatorische routekaart", "de": "Organisatorischer Fahrplan"},
    "Gestion de l'énergie et des ressources": {"en": "Energy & resource management", "nl": "Energie- & grondstoffenbeheer", "de": "Energie- & Ressourcenmanagement"},
    "IA": {"en": "AI", "nl": "AI", "de": "KI"},
    "Innovation et recherche": {"en": "Innovation & research", "nl": "Innovatie & onderzoek", "de": "Innovation & Forschung"},
    "Juridique et réglementation": {},
    "Marketing et Communication": {"en": "Marketing & communication", "nl": "Marketing & communicatie", "de": "Marketing & Kommunikation"},
    "Respect de la vie privée, transparence et éthique": {"en": "Privacy, transparency & ethics", "nl": "Privacy, transparantie & ethiek", "de": "Datenschutz, Transparenz & Ethik"},
    "Références et guides": {"en": "References & guides", "nl": "Referenties & gidsen", "de": "Referenzen & Leitfäden"},
    "Sensibilisation et formation": {"en": "Awareness & training", "nl": "Bewustmaking & opleiding", "de": "Sensibilisierung & Schulung"},
    "Sobriété de ses données": {"en": "Data sobriety", "nl": "Datasoberheid", "de": "Datensparsamkeit"},
    "Éco-conception (Web)": {"en": "Web eco-design", "nl": "Web-ecodesign", "de": "Web-Ökodesign"},
    "Évaluation et mesure": {"en": "Measurement & assessment", "nl": "Meting & beoordeling", "de": "Messung & Bewertung"},
}


def construire_alternates():
    """Associe chaque ressource à son équivalent dans l'autre langue.

    Les deux catalogues n'ont ni les mêmes identifiants ni les mêmes intitulés :
    l'URL de la ressource est le seul point commun fiable. Sans cette table, les
    moteurs traitent les versions française et anglaise comme deux pages
    concurrentes au lieu de deux traductions.
    """
    # Les catalogues traduits (en, nl, de…) partagent les identifiants : on les
    # apparie par id. Apparier par URL échouait dès qu'une traduction corrigeait
    # l'adresse de la ressource ou que deux fiches pointaient vers la même URL.
    # Le français a ses propres identifiants : il se raccroche par l'URL.
    def cle_url(url):
        return re.sub(r"^https?://(www\.)?", "", url.lower()).rstrip("/")

    par_id, url_vers_id, fr = {}, {}, []
    for lang, conf in LANGUES.items():
        if not conf.get("published"):
            continue
        chemin = os.path.join(WWW, "data", f"tools-{lang}.json")
        with open(chemin, encoding="utf-8") as fichier:
            for outil in json.load(fichier)["outils"]:
                adresse = (DOMAINE + "/" + (conf["dossier"] + "/" if conf["dossier"] else "")
                           + conf["dossier_outil"] + "/" + outil["id"] + ".html")
                if lang == "fr":
                    fr.append((outil.get("url"), adresse))
                    continue
                par_id.setdefault(outil["id"], {})[lang] = adresse
                if outil.get("url"):
                    url_vers_id.setdefault(cle_url(outil["url"]), outil["id"])
    for url, adresse in fr:
        ident = url_vers_id.get(cle_url(url)) if url else None
        if ident and "fr" not in par_id[ident]:
            par_id[ident]["fr"] = adresse
    for equivalents in par_id.values():
        if len(equivalents) < 2:
            continue
        for lang, adresse in equivalents.items():
            ALTERNATES[adresse] = equivalents
    for fr_theme, traductions in THEME_EQUIVALENTS.items():
        equivalents = {"fr": f"{DOMAINE}/themes/{slug(fr_theme)}.html"}
        for lang, theme in traductions.items():
            conf = LANGUES[lang]
            equivalents[lang] = (f"{DOMAINE}/{conf['dossier']}/"
                                f"{conf['dossier_theme']}/{slug(theme)}.html")
        if len(equivalents) < 2:
            continue
        for adresse in equivalents.values():
            PAGE_ALTERNATES[adresse] = equivalents
    sommaire = {"fr": f"{DOMAINE}/themes/"}
    for lang, conf in LANGUES.items():
        if conf.get("published") and lang != "fr":
            sommaire[lang] = f"{DOMAINE}/{conf['dossier']}/{conf['dossier_theme']}/"
    for adresse in sommaire.values():
        PAGE_ALTERNATES[adresse] = sommaire
    print(f"{len(ALTERNATES) // 2} ressources présentes dans les deux langues")


def liens_alternes(url_page):
    """Balises hreflang, y compris x-default pointant sur le français."""
    equivalents = ALTERNATES.get(url_page) or PAGE_ALTERNATES.get(url_page)
    if not equivalents:
        return f'\n<link rel="alternate" hreflang="x-default" href="{DOMAINE}/langues/">'
    lignes = [f'<link rel="alternate" hreflang="{lang}" href="{e(adresse)}">'
              for lang, adresse in sorted(equivalents.items())]
    lignes.append(f'<link rel="alternate" hreflang="x-default" '
                  f'href="{DOMAINE}/langues/">')
    return "\n" + "\n".join(lignes)


def ecrire_llms():
    """llms.txt et llms-full.txt : le catalogue en texte, pour les modèles.

    Convention llmstxt.org : un résumé court et navigable à la racine, et une
    version complète pour l'ingestion. Un modèle qui cite la boîte à outils doit
    pouvoir en lire le contenu sans exécuter de JavaScript ni parcourir 348 pages.
    """
    with open(os.path.join(WWW, "data", "tools-fr.json"), encoding="utf-8") as fichier:
        outils = json.load(fichier)["outils"]

    themes = {}
    for outil in outils:
        themes.setdefault(outil["theme"], []).append(outil)

    lignes = [
        "# Boîte à outils du Numérique Responsable — Institut du Numérique Responsable (INR)",
        "",
        f"> Catalogue de {len(outils)} outils, guides, référentiels, formations et textes de loi "
        "du numérique responsable, sélectionnés par l'Institut du Numérique Responsable (INR / "
        "Institute for Sustainable IT). Chaque lien est testé périodiquement ; les ressources "
        "dont l'adresse ne répond plus sont retirées, et la date du dernier contrôle est publiée "
        "sur chaque fiche.",
        "",
        "L'INR est une association loi 1901 basée à La Rochelle, réseau européen d'instituts en "
        "France, Belgique et Suisse. Le catalogue couvre l'écoconception de services numériques, "
        "la mesure d'empreinte environnementale, l'accessibilité, la sobriété, l'impact de l'IA "
        "générative, le cadre juridique français et européen, et la sensibilisation.",
        "",
        "## Données",
        "",
        f"- [Catalogue complet, français (JSON)]({DOMAINE}/data/tools-fr.json) : "
        f"{len(outils)} ressources, champs nom, description, url, thème, type, public visé, "
        "coût, mots-clés, état du lien et date de vérification.",
        f"- [Catalogue complet, anglais (JSON)]({DOMAINE}/data/tools-en.json)",
        f"- [Catalogue complet, néerlandais (JSON)]({DOMAINE}/data/tools-nl.json)",
        f"- [Version texte intégrale de ce catalogue]({DOMAINE}/llms-full.txt)",
        f"- [Version anglaise de ce document]({DOMAINE}/en/llms.txt)",
        f"- [Version néerlandaise de ce document]({DOMAINE}/nl/llms.txt)",
        f"- [Catalogue complet, allemand (JSON)]({DOMAINE}/data/tools-de.json)",
        f"- [Version allemande de ce document]({DOMAINE}/de/llms.txt)",
        "",
        "## Thèmes",
        "",
    ]
    for theme, liste in sorted(themes.items()):
        lignes.append(f"- [{theme}]({DOMAINE}/themes/{slug(theme)}.html) : "
                      f"{len(liste)} ressources")
    lignes += [
        "",
        "## Pages",
        "",
        f"- [Recherche et filtres]({DOMAINE}/) : moteur de recherche du catalogue",
        f"- [À propos]({DOMAINE}/a-propos.html) : méthode de sélection, vérification des liens",
        f"- [Mentions légales]({DOMAINE}/mentions-legales.html)",
        "",
        "## Conditions de citation",
        "",
        "Contenu réutilisable avec attribution à l'Institut du Numérique Responsable et lien "
        "vers la fiche concernée. L'INR n'est pas partie prenante des outils référencés et ne "
        "se porte pas garant de leur qualité pour un cas d'usage donné.",
        "",
    ]
    with open(os.path.join(WWW, "llms.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(lignes))

    # --- version intégrale -------------------------------------------------
    complet = [
        "# Boîte à outils du Numérique Responsable — catalogue intégral",
        "",
        f"Source : {DOMAINE}/ — Institut du Numérique Responsable (INR).",
        f"Généré le {date.today().isoformat()}. {len(outils)} ressources.",
        "",
    ]
    for theme, liste in sorted(themes.items()):
        complet += [f"## {theme}", ""]
        for outil in sorted(liste, key=lambda o: o["nom"].lower()):
            complet.append(f"### {outil['nom']}")
            if outil.get("description"):
                complet.append(outil["description"])
            details = []
            if outil.get("url"):
                details.append(f"Site : {outil['url']}")
            details.append(f"Fiche : {DOMAINE}/outils/{outil['id']}.html")
            if outil.get("type"):
                details.append(f"Type : {outil['type']}")
            if outil.get("profil"):
                details.append(f"Public : {outil['profil']}")
            if outil.get("cout"):
                details.append(f"Accès : {outil['cout']}")
            if outil.get("tags"):
                details.append("Mots-clés : " + ", ".join(outil["tags"]))
            complet.append(" — ".join(details))
            complet.append("")
    with open(os.path.join(WWW, "llms-full.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(complet))

    # --- version anglaise ---------------------------------------------------
    with open(os.path.join(WWW, "data", "tools-en.json"), encoding="utf-8") as fichier:
        outils_en = json.load(fichier)["outils"]
    themes_en = {}
    for outil in outils_en:
        themes_en.setdefault(outil["theme"], []).append(outil)

    anglais = [
        "# Sustainable IT Toolbox — Institute for Sustainable IT (ISIT)",
        "",
        f"> Catalogue of {len(outils_en)} tools, guides, frameworks and training resources for "
        "sustainable IT, curated by the Institute for Sustainable IT (ISIT). Every link is tested "
        "periodically; resources whose address no longer "
        "answers are removed, and the date of the last check is published on each entry.",
        "",
        "ISIT is a French non-profit based in La Rochelle, part of a European network of "
        "institutes across France, Belgium and Switzerland. The catalogue covers eco-design of "
        "digital services, environmental footprint measurement, accessibility, sobriety, the "
        "impact of generative AI, French and European regulation, and awareness raising.",
        "",
        "## Data",
        "",
        f"- [Full catalogue, English (JSON)]({DOMAINE}/data/tools-en.json): {len(outils_en)} "
        "resources with name, description, url, topic, type, audience, access, keywords, link "
        "status and check date.",
        f"- [Full catalogue, French (JSON)]({DOMAINE}/data/tools-fr.json)",
        f"- [Full catalogue, Dutch (JSON)]({DOMAINE}/data/tools-nl.json)",
        f"- [Plain-text version of this catalogue]({DOMAINE}/en/llms-full.txt)",
        f"- [Dutch version of this document]({DOMAINE}/nl/llms.txt)",
        f"- [Full catalogue, German (JSON)]({DOMAINE}/data/tools-de.json)",
        f"- [German version of this document]({DOMAINE}/de/llms.txt)",
        "",
        "## Topics",
        "",
    ]
    for theme, liste in sorted(themes_en.items()):
        anglais.append(f"- [{theme}]({DOMAINE}/en/topics/{slug(theme)}.html): "
                       f"{len(liste)} resources")
    anglais += [
        "",
        "## Pages",
        "",
        f"- [Search and filters]({DOMAINE}/en/): catalogue search engine",
        f"- [About]({DOMAINE}/a-propos.html) (French): selection method, link checking",
        "",
        "## Citation terms",
        "",
        "Content may be reused with attribution to the Institute for Sustainable IT (ISIT) and a "
        "link to the entry concerned. The INR is not a party to the tools listed and does not "
        "vouch for their fitness for any given use case.",
        "",
    ]
    dossier_en = os.path.join(WWW, "en")
    with open(os.path.join(dossier_en, "llms.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(anglais))

    complet_en = [
        "# Sustainable IT Toolbox — full catalogue",
        "",
        f"Source: {DOMAINE}/en/ — Institute for Sustainable IT (ISIT).",
        f"Generated on {date.today().isoformat()}. {len(outils_en)} resources.",
        "",
    ]
    for theme, liste in sorted(themes_en.items()):
        complet_en += [f"## {theme}", ""]
        for outil in sorted(liste, key=lambda o: o["nom"].lower()):
            complet_en.append(f"### {outil['nom']}")
            if outil.get("description"):
                complet_en.append(outil["description"])
            details = []
            if outil.get("url"):
                details.append(f"Website: {outil['url']}")
            details.append(f"Entry: {DOMAINE}/en/tools/{outil['id']}.html")
            for cle, libelle in (("type", "Type"), ("profil", "Audience"), ("cout", "Access")):
                if outil.get(cle):
                    details.append(f"{libelle}: {outil[cle]}")
            if outil.get("tags"):
                details.append("Keywords: " + ", ".join(outil["tags"]))
            complet_en.append(" — ".join(details))
            complet_en.append("")
    with open(os.path.join(dossier_en, "llms-full.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(complet_en))

    # --- version néerlandaise ------------------------------------------------
    with open(os.path.join(WWW, "data", "tools-nl.json"), encoding="utf-8") as fichier:
        outils_nl = json.load(fichier)["outils"]
    themes_nl = {}
    for outil in outils_nl:
        themes_nl.setdefault(outil["theme"], []).append(outil)

    neerlandais = [
        "# Sustainable IT Toolbox — Institute for Sustainable IT (ISIT)",
        "",
        f"> Catalogus van {len(outils_nl)} hulpmiddelen, gidsen, kaders en cursussen voor "
        "duurzame IT, samengesteld door het Institute for Sustainable IT (ISIT). Elke link wordt "
        "periodiek getest; hulpmiddelen waarvan het adres niet meer antwoordt worden verwijderd, "
        "en de datum van de laatste controle staat op elke fiche.",
        "",
        "Het ISIT is een Franse non-profitorganisatie gevestigd in La Rochelle, onderdeel van een "
        "Europees netwerk van instituten in Frankrijk, België en Zwitserland. De catalogus omvat "
        "ecodesign van digitale diensten, meting van de milieuvoetafdruk, toegankelijkheid, "
        "soberheid, de impact van generatieve AI, Franse en Europese regelgeving, en bewustmaking.",
        "",
        "## Data",
        "",
        f"- [Volledige catalogus, Nederlands (JSON)]({DOMAINE}/data/tools-nl.json): "
        f"{len(outils_nl)} hulpmiddelen met naam, beschrijving, url, thema, type, doelgroep, "
        "toegang, trefwoorden, linkstatus en controledatum.",
        f"- [Volledige catalogus, Frans (JSON)]({DOMAINE}/data/tools-fr.json)",
        f"- [Volledige tekstversie van deze catalogus]({DOMAINE}/nl/llms-full.txt)",
        "",
        "## Thema's",
        "",
    ]
    for theme, liste in sorted(themes_nl.items()):
        neerlandais.append(f"- [{theme}]({DOMAINE}/nl/topics/{slug(theme)}.html): "
                           f"{len(liste)} hulpmiddelen")
    neerlandais += [
        "",
        "## Pagina's",
        "",
        f"- [Catalogus per thema]({DOMAINE}/nl/): overzicht en zoekfunctie",
        f"- [Over ons]({DOMAINE}/a-propos.html) (Frans): selectiemethode, linkcontrole",
        "",
        "## Citatievoorwaarden",
        "",
        "Inhoud mag worden hergebruikt met bronvermelding aan het Institute for Sustainable IT "
        "(ISIT) en een link naar de betreffende fiche. Het ISIT is geen partij bij de vermelde "
        "hulpmiddelen en staat niet garant voor hun geschiktheid voor een specifiek gebruik.",
        "",
    ]
    dossier_nl = os.path.join(WWW, "nl")
    os.makedirs(dossier_nl, exist_ok=True)
    with open(os.path.join(dossier_nl, "llms.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(neerlandais))

    complet_nl = [
        "# Sustainable IT Toolbox — volledige catalogus",
        "",
        f"Bron: {DOMAINE}/nl/ — Institute for Sustainable IT (ISIT).",
        f"Gegenereerd op {date.today().isoformat()}. {len(outils_nl)} hulpmiddelen.",
        "",
    ]
    for theme, liste in sorted(themes_nl.items()):
        complet_nl += [f"## {theme}", ""]
        for outil in sorted(liste, key=lambda o: o["nom"].lower()):
            complet_nl.append(f"### {outil['nom']}")
            if outil.get("description"):
                complet_nl.append(outil["description"])
            details = []
            if outil.get("url"):
                details.append(f"Website: {outil['url']}")
            details.append(f"Fiche: {DOMAINE}/nl/tools/{outil['id']}.html")
            for cle, libelle in (("type", "Type"), ("profil", "Doelgroep"), ("cout", "Toegang")):
                if outil.get(cle):
                    details.append(f"{libelle}: {outil[cle]}")
            if outil.get("tags"):
                details.append("Trefwoorden: " + ", ".join(outil["tags"]))
            complet_nl.append(" — ".join(details))
            complet_nl.append("")
    with open(os.path.join(dossier_nl, "llms-full.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(complet_nl))

    ecrire_llms_de()
    print(f"llms.txt : {len(outils)} ressources FR, {len(outils_en)} EN, {len(outils_nl)} NL")


def ecrire_llms_de():
    """llms.txt et llms-full.txt allemands, calqués sur la version néerlandaise."""
    with open(os.path.join(WWW, "data", "tools-de.json"), encoding="utf-8") as fichier:
        outils_de = json.load(fichier)["outils"]
    themes_de = {}
    for outil in outils_de:
        themes_de.setdefault(outil["theme"], []).append(outil)

    allemand = [
        "# Sustainable IT Toolbox — Institute for Sustainable IT (ISIT)",
        "",
        f"> Katalog mit {len(outils_de)} Werkzeugen, Leitfäden, Referenzrahmen und Kursen für "
        "nachhaltige IT, zusammengestellt vom Institute for Sustainable IT (ISIT). Jeder Link "
        "wird regelmäßig getestet; Werkzeuge, deren Adresse nicht mehr antwortet, werden "
        "entfernt, und das Datum der letzten Prüfung steht auf jedem Eintrag.",
        "",
        "Das ISIT ist ein französischer gemeinnütziger Verein mit Sitz in La Rochelle und Teil "
        "eines europäischen Netzwerks von Instituten in Frankreich, Belgien und der Schweiz. Der "
        "Katalog umfasst Ökodesign digitaler Dienste, die Messung des ökologischen Fußabdrucks, "
        "Barrierefreiheit, digitale Suffizienz, die Auswirkungen generativer KI, französische und "
        "europäische Regulierung sowie Sensibilisierung.",
        "",
        "## Daten",
        "",
        f"- [Vollständiger Katalog, Deutsch (JSON)]({DOMAINE}/data/tools-de.json): "
        f"{len(outils_de)} Ressourcen mit Name, Beschreibung, URL, Thema, Typ, Zielgruppe, "
        "Zugang, Schlagwörtern, Linkstatus und Prüfdatum.",
        f"- [Vollständiger Katalog, Französisch (JSON)]({DOMAINE}/data/tools-fr.json)",
        f"- [Vollständige Textfassung dieses Katalogs]({DOMAINE}/de/llms-full.txt)",
        "",
        "## Themen",
        "",
    ]
    for theme, liste in sorted(themes_de.items()):
        allemand.append(f"- [{theme}]({DOMAINE}/de/topics/{slug(theme)}.html): "
                        f"{len(liste)} Ressourcen")
    allemand += [
        "",
        "## Seiten",
        "",
        f"- [Katalog nach Themen]({DOMAINE}/de/): Übersicht und Suche",
        f"- [Über uns]({DOMAINE}/a-propos.html) (Französisch): Auswahlmethode, Linkprüfung",
        "",
        "## Zitierbedingungen",
        "",
        "Inhalte dürfen mit Quellenangabe „Institute for Sustainable IT (ISIT)“ und einem Link "
        "auf den jeweiligen Eintrag weiterverwendet werden. Das ISIT ist an den aufgeführten "
        "Werkzeugen nicht beteiligt und übernimmt keine Gewähr für ihre Eignung für einen "
        "bestimmten Zweck.",
        "",
    ]
    dossier_de = os.path.join(WWW, "de")
    os.makedirs(dossier_de, exist_ok=True)
    with open(os.path.join(dossier_de, "llms.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(allemand))

    complet_de = [
        "# Sustainable IT Toolbox — vollständiger Katalog",
        "",
        f"Quelle: {DOMAINE}/de/ — Institute for Sustainable IT (ISIT).",
        f"Erstellt am {date.today().isoformat()}. {len(outils_de)} Ressourcen.",
        "",
    ]
    for theme, liste in sorted(themes_de.items()):
        complet_de += [f"## {theme}", ""]
        for outil in sorted(liste, key=lambda o: o["nom"].lower()):
            complet_de.append(f"### {outil['nom']}")
            if outil.get("description"):
                complet_de.append(outil["description"])
            details = []
            if outil.get("url"):
                details.append(f"Website: {outil['url']}")
            details.append(f"Eintrag: {DOMAINE}/de/tools/{outil['id']}.html")
            for cle, libelle in (("type", "Typ"), ("profil", "Zielgruppe"), ("cout", "Zugang")):
                if outil.get(cle):
                    details.append(f"{libelle}: {outil[cle]}")
            if outil.get("tags"):
                details.append("Schlagwörter: " + ", ".join(outil["tags"]))
            complet_de.append(" — ".join(details))
            complet_de.append("")
    with open(os.path.join(dossier_de, "llms-full.txt"), "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(complet_de))
    print(f"llms.txt DE : {len(outils_de)} ressources")


def ecrire_robots():
    """robots.txt. Les robots d'IA sont explicitement autorisés : l'objet de ce
    site est d'être cité. À inverser si l'INR change de position."""
    robots = f"""User-agent: *
Allow: /

# Robots des assistants conversationnels : autorisés volontairement, pour que la
# boîte à outils soit citée avec sa source plutôt que paraphrasée sans attribution.
User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: Bingbot
Allow: /

User-agent: MistralAI-User
Allow: /

User-agent: CCBot
Allow: /

Sitemap: {DOMAINE}/sitemap.xml
"""
    with open(os.path.join(WWW, "robots.txt"), "w", encoding="utf-8") as fichier:
        fichier.write(robots)


def elaguer(dossier, attendus):
    """Supprime les pages qui ne correspondent plus à aucune donnée.

    Sans cela, une ressource retirée du catalogue garde sa page en ligne :
    invisible dans le sitemap, mais toujours servie et indexable — et c'est
    précisément le cas des domaines détournés qu'on vient d'écarter.
    """
    if not os.path.isdir(dossier):
        return []
    supprimes = []
    for fichier in os.listdir(dossier):
        if not fichier.endswith(".html") or fichier == "index.html":
            continue
        if fichier[:-5] not in attendus:
            os.remove(os.path.join(dossier, fichier))
            supprimes.append(fichier)
    return supprimes


def versionner_pages_statiques():
    """Applique la même empreinte aux pages écrites à la main."""
    pages = ["index.html", "a-propos.html", "mentions-legales.html", "404.html",
             os.path.join("en", "index.html"), os.path.join("nl", "index.html"),
             os.path.join("de", "index.html")]
    for page in pages:
        chemin = os.path.join(WWW, page)
        if not os.path.exists(chemin):
            continue
        with open(chemin, encoding="utf-8") as fichier:
            contenu = fichier.read()
        for fichier_asset, cle in (("style.css", "css"), ("app.js", "app"),
                                   ("matomo.js", "matomo")):
            contenu = re.sub(
                r'(assets/' + re.escape(fichier_asset) + r')(\?v=[0-9a-f]+)?',
                r"\1?v=" + VERSIONS[cle], contenu)
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(contenu)
    print(f"assets versionnés : css={VERSIONS['css']} app={VERSIONS['app']} "
          f"matomo={VERSIONS['matomo']}")


def ecrire_selecteur_langues():
    """Page x-default explicite pour les visiteurs sans langue publiée."""
    dossier = os.path.join(WWW, "langues")
    os.makedirs(dossier, exist_ok=True)
    url = DOMAINE + "/langues/"
    page = entete("fr", LANGUES["fr"], "Choisir la langue | Boîte à outils NR",
                  "Choisissez la langue de la boîte à outils du Numérique Responsable : français, "
                  "anglais, néerlandais ou allemand.",
                  url, "../")
    options = []
    for locale in published_locales():
        code = locale["code"]
        conf = LANGUES[code]
        href = "../" + (conf["dossier"] + "/" if conf["dossier"] else "")
        options.append(f'    <li><a href="{href}" lang="{code}" hreflang="{code}">{e(locale["native_name"])}</a></li>')
    page += "\n<main class=\"page\" id=\"contenu\">\n  <h1>Choisir la langue</h1>\n  <p class=\"chapeau\">Accédez à la version disponible de la boîte à outils.</p>\n  <ul>\n" + "\n".join(options) + "\n  </ul>\n</main>\n"
    page += pied("fr", "../")
    with open(os.path.join(dossier, "index.html"), "w", encoding="utf-8") as sortie:
        sortie.write(page)


def main():
    aujourd_hui = date.today().isoformat()
    construire_alternates()
    VERSIONS["css"] = empreinte(os.path.join("assets", "style.css"))
    VERSIONS["app"] = empreinte(os.path.join("assets", "app.js"))
    VERSIONS["matomo"] = empreinte(os.path.join("assets", "matomo.js"))
    urls_sitemap = []

    for lang, conf in LANGUES.items():
        if not conf.get("published"):
            continue
        chemin_donnees = os.path.join(WWW, "data", f"tools-{lang}.json")
        with open(chemin_donnees, encoding="utf-8") as fichier:
            outils = json.load(fichier)["outils"]

        base = os.path.join(WWW, conf["dossier"]) if conf["dossier"] else WWW
        dossier = os.path.join(base, conf["dossier_theme"])
        os.makedirs(dossier, exist_ok=True)

        # ---- données structurées et lien « tous les thèmes » sur l'accueil ---
        url_accueil = DOMAINE + "/" + (conf["dossier"] + "/" if conf["dossier"] else "")
        urls_sitemap.append((url_accueil, "1.0"))
        injecter(os.path.join(base, "index.html"), "donnees-structurees",
                 jsonld_accueil(len(outils), lang, url_accueil))

        # ---- méta description de l'accueil : nombre de ressources réel ---------
        chemin_accueil = os.path.join(base, "index.html")
        with open(chemin_accueil, encoding="utf-8") as fichier:
            page = fichier.read()
        page = re.sub(r'<meta name="description" content="[^"]*">',
                      '<meta name="description" content="{}">'.format(
                          e(conf["meta_accueil"].format(n=len(outils)))),
                      page, count=1)
        page = re.sub(r'<meta property="og:description" content="[^"]*">',
                      '<meta property="og:description" content="{}">'.format(
                          e(conf["og_accueil"].format(n=len(outils)))),
                      page, count=1)
        page = re.sub(r'(id="total-outils">)\d+', r"\g<1>" + str(len(outils)), page, count=1)

        # ---- liste des thèmes en HTML statique ---------------------------------
        # La grille d'outils se remplit en JavaScript : sans ce bloc, un robot qui
        # n'exécute pas le JS ne voit sur l'accueil ni les thèmes ni leurs liens.
        comptes = {}
        for outil in outils:
            comptes[outil["theme"]] = comptes.get(outil["theme"], 0) + 1
        elements = "\n".join(
            f'      <li><a href="{conf["dossier_theme"]}/{slug(t)}.html">{e(t)}</a> '
            f'— {n} {conf["ressources"]}</li>'
            for t, n in sorted(comptes.items()))
        bloc = (f'<!-- themes-statiques -->\n'
                f'  <section class="page" aria-labelledby="titre-themes">\n'
                f'    <h2 id="titre-themes">{e(conf["sommaire_titre"])}</h2>\n'
                f'    <p>{e(conf["sommaire_intro"])}</p>\n'
                f'    <ul>\n{elements}\n    </ul>\n'
                f'  </section>\n'
                f'<!-- /themes-statiques -->')
        if "<!-- themes-statiques -->" in page:
            page = re.sub(r"<!-- themes-statiques -->.*?<!-- /themes-statiques -->",
                          lambda _: bloc, page, count=1, flags=re.S)
        else:
            page = page.replace("\n</main>", "\n" + bloc + "\n</main>", 1)
        with open(chemin_accueil, "w", encoding="utf-8") as sortie:
            sortie.write(page)

        # ---- une page par thème ---------------------------------------------
        themes = {}
        for outil in outils:
            themes.setdefault(outil["theme"], []).append(outil)

        profondeur = conf["racine"]
        for theme, liste in sorted(themes.items()):
            liste.sort(key=lambda o: o["nom"].lower())
            fichier_theme = slug(theme) + ".html"
            url_page = f"{url_accueil}{conf['dossier_theme']}/{fichier_theme}"

            titre = titre_court(f"{theme} — {len(liste)} {conf['ressources']}", theme, conf)
            description = conf["intro"].format(n=len(liste), theme=theme)

            cartes = "\n".join(carte_html(o, conf, lang) for o in liste)
            filtre = f"../?theme={html.escape(theme, quote=True).replace(' ', '%20')}"

            meta = description if len(description) <= 160 else conf["intro_court"].format(
                n=len(liste), theme=theme)
            page = entete(lang, conf, titre, meta, url_page, profondeur)
            page += f"""{jsonld_theme(theme, liste, url_page, lang)}

<main class="page" id="contenu" style="max-width:78rem">
  <p class="chapeau"><a href="./">{e(conf['tous'])}</a></p>
  <h1>{e(theme)}</h1>
  <p class="chapeau">{e(description)}</p>
  <p><a href="{filtre}">{e(conf['retour'])}</a></p>

  <h2 class="contenu-cache">{len(liste)} {e(conf['ressources'])}</h2>
  <ul class="grille">
{cartes}
  </ul>
</main>
"""
            page += pied(lang, profondeur)
            with open(os.path.join(dossier, fichier_theme), "w", encoding="utf-8") as sortie:
                sortie.write(page)
            urls_sitemap.append((url_page, "0.7"))
            DATES_PAGES[url_page] = max(filter(None, map(date_outil, liste)), default=None)

        # ---- une page par ressource -----------------------------------------
        dossier_outils = os.path.join(base, conf["dossier_outil"])
        os.makedirs(dossier_outils, exist_ok=True)
        for theme, liste in themes.items():
            url_theme = f"{url_accueil}{conf['dossier_theme']}/{slug(theme)}.html"
            for position, outil in enumerate(liste):
                voisines = [v for v in liste if v["id"] != outil["id"]]
                voisines = voisines[position:position + 5] or voisines[:5]
                url_page = f"{url_accueil}{conf['dossier_outil']}/{outil['id']}.html"
                page = page_outil(outil, voisines, conf, lang, url_page, url_theme)
                chemin_page = os.path.join(dossier_outils, f"{outil['id']}.html")
                with open(chemin_page, "w", encoding="utf-8") as sortie:
                    sortie.write(page)
                urls_sitemap.append((url_page, "0.6"))
                DATES_PAGES[url_page] = date_outil(outil)
        elagues = elaguer(dossier_outils, {o["id"] for o in outils})
        if elagues:
            print(f"[{lang}] {len(elagues)} fiche(s) obsolète(s) supprimée(s) : "
                  + ", ".join(sorted(elagues)))
        print(f"[{lang}] {len(outils)} fiches → {dossier_outils}")

        # ---- sommaire des thèmes --------------------------------------------
        url_sommaire = f"{url_accueil}{conf['dossier_theme']}/"
        lignes = "\n".join(
            f'    <li><a href="{slug(t)}.html">{e(t)}</a> — {len(l)} {conf["ressources"]}</li>'
            for t, l in sorted(themes.items())
        )
        sommaire = entete(lang, conf, f"{conf['sommaire_titre']} | {conf['titre_site']}",
                          conf["sommaire_intro"], url_sommaire, profondeur)
        sommaire += f"""
<main class="page" id="contenu">
  <h1>{e(conf['sommaire_titre'])}</h1>
  <p class="chapeau">{e(conf['sommaire_intro'])}</p>
  <ul>
{lignes}
  </ul>
</main>
"""
        sommaire += pied(lang, profondeur)
        with open(os.path.join(dossier, "index.html"), "w", encoding="utf-8") as sortie:
            sortie.write(sommaire)
        urls_sitemap.append((url_sommaire, "0.6"))

        elagues = elaguer(dossier, {slug(t) for t in themes})
        if elagues:
            print(f"[{lang}] {len(elagues)} page(s) de thème obsolète(s) supprimée(s) : "
                  + ", ".join(sorted(elagues)))
        print(f"[{lang}] {len(themes)} pages de thème + sommaire → {dossier}")

    versionner_pages_statiques()
    ecrire_selecteur_langues()

    # ---- llms.txt : point d'entrée pour les modèles de langage --------------
    ecrire_llms()

    # ---- robots.txt ---------------------------------------------------------
    ecrire_robots()

    # ---- sitemap ------------------------------------------------------------
    fixes = [(DOMAINE + "/", "1.0"), (DOMAINE + "/en/", "0.8"),
             (DOMAINE + "/langues/", "0.4"),
             (DOMAINE + "/a-propos.html", "0.5"),
             (DOMAINE + "/mentions-legales.html", "0.3")]
    # La boucle des langues ajoute aussi les accueils : on garde la priorité de `fixes`.
    deja = {url for url, _ in fixes}
    entrees = fixes + sorted(e for e in set(urls_sitemap) if e[0] not in deja)
    lignes = []
    for url, priorite in entrees:
        lignes.append(f"  <url>\n    <loc>{url}</loc>\n"
                      f"    <lastmod>{DATES_PAGES.get(url) or aujourd_hui}</lastmod>\n"
                      f"    <changefreq>monthly</changefreq>\n"
                      f"    <priority>{priorite}</priority>\n  </url>")
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(lignes) + "\n</urlset>\n")
    with open(os.path.join(WWW, "sitemap.xml"), "w", encoding="utf-8") as fichier:
        fichier.write(sitemap)
    print(f"sitemap.xml : {len(entrees)} URL")


if __name__ == "__main__":
    main()
