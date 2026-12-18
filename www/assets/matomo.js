/* Mesure d'audience Matomo, auto-hébergée par l'INR.
   Configuré sans cookie : sous cette forme, la mesure relève de l'exemption
   de consentement CNIL et le site n'a pas besoin de bandeau. Voir
   mentions-legales.html. Toute réactivation des cookies impose de rétablir
   un bandeau de consentement avant le chargement de ce fichier. */

(function () {
  "use strict";

  // Refus de la mesure : un drapeau en stockage local, posé depuis les mentions
  // légales. Le stockage d'un refus est strictement nécessaire : il ne demande
  // pas de consentement.
  var CLE_REFUS = "inr-mesure-refusee";
  function refusee() {
    try { return window.localStorage.getItem(CLE_REFUS) === "1"; } catch (e) { return false; }
  }

  // Bouton des mentions légales : il n'existe que sur cette page.
  var bouton = document.getElementById("bascule-mesure");
  var etat = document.getElementById("etat-mesure");
  if (bouton && etat) {
    var afficher = function () {
      var oui = refusee();
      etat.textContent = oui
        ? "Vous avez refusé la mesure d'audience : aucune donnée n'est envoyée depuis ce navigateur."
        : "La mesure d'audience est active sur ce navigateur.";
      bouton.textContent = oui ? "Accepter la mesure d'audience" : "Refuser la mesure d'audience";
    };
    bouton.hidden = false;
    afficher();
    bouton.addEventListener("click", function () {
      try {
        if (refusee()) window.localStorage.removeItem(CLE_REFUS);
        else window.localStorage.setItem(CLE_REFUS, "1");
      } catch (e) { /* stockage indisponible : rien à mémoriser */ }
      if (refusee()) {
        // Les trackers du conteneur Tag Manager (clics, défilement) ne passent
        // pas par _paq : rien ne permet de les arrêter sur la page ouverte.
        // On bloque d'abord le tracker principal, puis on recharge : au
        // rechargement, ce script s'arrête avant de charger quoi que ce soit.
        if (window._paq) window._paq.push(["requireConsent"]);
        window.location.replace(window.location.pathname + "#refuser-la-mesure");
        window.location.reload();
        return;
      }
      afficher();
    });
  }

  if (refusee()) return;

  var _paq = (window._paq = window._paq || []);

  // Aucun cookie déposé : ni identifiant de visiteur, ni cookie de session.
  _paq.push(["disableCookies"]);
  // Respecte le signal « Do Not Track » du navigateur.
  _paq.push(["setDoNotTrack", true]);

  // Paramètres d'URL retirés avant enregistrement : ils identifient la
  // provenance ou la personne, pas la page. Les paramètres du moteur de
  // recherche interne (q, theme, tag…) sont conservés : ce sont eux qui
  // renseignent sur les besoins réels des visiteurs.
  _paq.push(["setExcludedQueryParams", [
    "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "utm_id",
    "gclid", "gbraid", "wbraid", "fbclid", "msclkid",
    "mc_cid", "mc_eid", "_ga", "igshid", "ref", "referrer"
  ]]);

  _paq.push(["trackPageView"]);
  // Compte les clics sortants : sur un annuaire, c'est la mesure qui compte.
  _paq.push(["enableLinkTracking"]);

  var hote = "https://analytic.institutnr.org:8443/";
  _paq.push(["setTrackerUrl", hote + "matomo.php"]);
  _paq.push(["setSiteId", "16"]);

  var script = document.createElement("script");
  var premier = document.getElementsByTagName("script")[0];
  script.async = true;
  script.src = hote + "matomo.js";
  premier.parentNode.insertBefore(script, premier);

  // Matomo Tag Manager INR : événements (lecture, formulaires, boutons clés),
  // sans page vue ni cookie. Conteneur partagé par les sites INR.
  (function () {
    var _mtm = window._mtm = window._mtm || [];
    _mtm.push({'mtm.startTime': (new Date().getTime()), 'event': 'mtm.Start'});
    var d = document, g = d.createElement('script'), s = d.getElementsByTagName('script')[0];
    g.async = true; g.src = 'https://analytic.institutnr.org:8443/js/container_6cIda3yV.js';
    s.parentNode.insertBefore(g, s);
  })();
})();
