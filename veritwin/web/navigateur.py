"""Le navigateur piloté : ouvre Chrome, lit la page, agit, prend des captures et détecte les anomalies.

Détections automatiques (sans IA) :
- erreurs JavaScript de la page ;
- réponses HTTP en erreur (4xx, 5xx) du site testé, sauf 401 et 403 (identification demandée, accès refusé : voulus) ;
- images cassées ;
- champ de saisie qui ne garde pas le texte tapé.
"""
import base64
import io
from urllib.parse import urlparse

from PIL import Image

from playwright.sync_api import Error as ErreurPlaywright
from playwright.sync_api import sync_playwright

# 401 (identification demandée) et 403 (accès refusé) : réponses normales d'une page protégée, pas des pannes
HTTP_VOULUS = {401, 403}

# Script exécuté dans la page : liste les éléments avec lesquels on peut interagir et les numérote.
JS_OBSERVER = r"""
() => {
  const visible = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  document.querySelectorAll('[data-vt]').forEach((e) => e.removeAttribute('data-vt'));
  const sel = 'a[href], button, input:not([type=hidden]), select, textarea, [role=button], [onclick]';
  const elements = []; let n = 0;
  for (const e of document.querySelectorAll(sel)) {
    if (!visible(e) || n >= 80) continue;
    n += 1; e.setAttribute('data-vt', String(n));
    const tag = e.tagName.toLowerCase(), type = (e.getAttribute('type') || '').toLowerCase();
    let label = (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 60) || e.getAttribute('aria-label')
      || e.getAttribute('placeholder') || e.getAttribute('name') || e.getAttribute('value') || e.getAttribute('title') || '';
    if (!label && e.querySelector('img')) label = e.querySelector('img').getAttribute('alt') || 'image';
    let selecteur = null;
    if (e.getAttribute('data-test')) selecteur = `[data-test="${e.getAttribute('data-test')}"]`;
    else if (e.getAttribute('data-testid')) selecteur = `[data-testid="${e.getAttribute('data-testid')}"]`;
    else if (e.id) selecteur = `#${CSS.escape(e.id)}`;
    else if (e.getAttribute('name')) selecteur = `${tag}[name="${e.getAttribute('name')}"]`;
    else if (label && (tag === 'a' || tag === 'button')) selecteur = `${tag}:has-text("${label.replace(/"/g, '')}")`;
    const item = { id: n, tag, type, label, selecteur };
    if (tag === 'input' || tag === 'textarea') item.valeur = e.value;
    if (tag === 'select') { item.options = [...e.options].map((o) => o.text).slice(0, 12); item.valeur = e.options[e.selectedIndex]?.text; }
    if (type === 'checkbox' || type === 'radio') item.coche = e.checked;
    elements.push(item);
  }
  const imgs = [...document.images].filter(visible);
  return {
    titre: document.title, url: location.href,
    texte: (document.body ? document.body.innerText : '').replace(/\n{2,}/g, '\n').slice(0, 2500),
    elements,
    images: { total: imgs.length, distinctes: new Set(imgs.map((i) => i.currentSrc || i.src)).size,
              cassees: imgs.filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.currentSrc || i.src).slice(0, 5) },
  };
}
"""


class Navigateur:
    def __init__(self, url_depart, visible=False):
        self.url_depart = url_depart
        self.hote = urlparse(url_depart).netloc
        self.visible = visible
        self._pw = self._nav = self._ctx = self.page = None
        self.anomalies = []          # détections automatiques, vidées par l'agent
        self.alertes = []            # fenêtres d'alerte (alert, confirm) affichées par le site
        self.derniere_observation = None

    # ------------------------------------------------------------ cycle de vie
    def demarrer(self):
        self._pw = sync_playwright().start()
        for canal in ("chrome", "msedge", None):
            try:
                self._nav = self._pw.chromium.launch(channel=canal, headless=not self.visible,
                                                     args=["--window-size=1280,860"])
                break
            except ErreurPlaywright:
                continue
        if self._nav is None:
            raise RuntimeError("Aucun navigateur trouvé : installez Chrome ou lancez « python -m playwright install chromium ».")
        return self

    def nouvelle_session(self):
        """Repart d'un état propre (cookies et panier vidés) et ouvre la page de départ."""
        if self._ctx:
            self._ctx.close()
        self._ctx = self._nav.new_context(viewport={"width": 1280, "height": 800}, locale="fr-FR")
        self.page = self._ctx.new_page()
        self.page.on("pageerror", lambda e: self._anomalie("erreur_js", f"Erreur JavaScript : {str(e)[:160]}"))
        # « Failed to load resource » est déjà couvert par la surveillance HTTP (limitée au site testé)
        self.page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                     and self._anomalie("erreur_js", f"Erreur dans la console : {m.text[:160]}"))
        self.page.on("response", self._reponse)
        self.page.on("dialog", self._alerte)
        self.alertes = []
        self.aller(self.url_depart)

    def _alerte(self, dialogue):
        """Les fenêtres d'alerte du site sont lues (l'IA les verra), puis fermées pour continuer."""
        self.alertes.append(dialogue.message[:200])
        try:
            dialogue.accept()
        except ErreurPlaywright:
            pass

    def fermer(self):
        for objet in (self._ctx, self._nav):
            try:
                if objet:
                    objet.close()
            except Exception:  # noqa: BLE001 - fermeture best effort
                pass
        if self._pw:
            self._pw.stop()

    # ------------------------------------------------------------ détections automatiques
    def _anomalie(self, genre, message):
        if not any(a["message"] == message for a in self.anomalies):
            self.anomalies.append({"genre": genre, "message": message, "url": self.page.url if self.page else ""})

    def _reponse(self, r):
        try:
            if r.status >= 400 and r.status not in HTTP_VOULUS and urlparse(r.url).netloc == self.hote and not r.url.endswith("favicon.ico"):
                self._anomalie("http", f"Réponse HTTP {r.status} pour {r.url[:120]}")
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------ observation
    def observer(self):
        obs = self.page.evaluate(JS_OBSERVER)
        for src in obs["images"]["cassees"]:
            self._anomalie("image", f"Image cassée : {src[:120]}")
        self.derniere_observation = obs
        return obs

    def capture(self):
        """Capture pour l'interface (pleine taille)."""
        return base64.b64encode(self.page.screenshot(type="jpeg", quality=62)).decode("ascii")

    def capture_ia(self):
        """Capture réduite pour l'IA : moins de données à analyser, donc des réponses plus rapides."""
        img = Image.open(io.BytesIO(self.page.screenshot(type="png"))).convert("RGB")
        img.thumbnail((900, 900))
        tampon = io.BytesIO()
        img.save(tampon, "JPEG", quality=70)
        return base64.b64encode(tampon.getvalue()).decode("ascii")

    def rejouer(self, traces):
        """Rejoue des actions enregistrées (par exemple la connexion) sans demander à l'IA."""
        for t in traces:
            sel = t.get("selecteur")
            try:
                if t["type"] == "fill" and sel:
                    self.page.fill(sel, t["valeur"], timeout=5000)
                elif t["type"] == "select" and sel:
                    self.page.select_option(sel, label=t["valeur"], timeout=5000)
                elif t["type"] == "click" and sel:
                    self.page.click(sel, timeout=5000)
            except ErreurPlaywright:
                return False
        self._attendre()
        return True

    def surligner(self, element_id):
        try:
            self.page.eval_on_selector(f'[data-vt="{element_id}"]',
                                       "e => { e.style.outline = '3px solid #ff5b5b'; e.style.outlineOffset = '2px'; }")
        except ErreurPlaywright:
            pass

    # ------------------------------------------------------------ actions
    def element(self, element_id):
        for e in (self.derniere_observation or {}).get("elements", []):
            if e["id"] == element_id:
                return e
        return None

    def aller(self, url):
        self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
        self._attendre()

    def _attendre(self):
        """Attend la fin du chargement, y compris les données chargées après l'affichage (au plus 4 s)."""
        for etat, delai in (("domcontentloaded", 8000), ("networkidle", 4000)):
            try:
                self.page.wait_for_load_state(etat, timeout=delai)
            except ErreurPlaywright:
                pass
        self.page.wait_for_timeout(400)

    def executer(self, action):
        """Exécute une action de l'agent. Renvoie (description, enregistrement pour le script, erreur éventuelle)."""
        t = action.get("type")
        try:
            if t == "goto":
                url = action.get("url") or self.url_depart
                self.aller(url)
                return f"Ouvre {url}", {"type": "goto", "url": url}, None
            if t == "back":
                self.page.go_back()
                self._attendre()
                return "Revient à la page précédente", {"type": "back"}, None
            eid = int(action.get("element", 0))
            e = self.element(eid)
            if e is None:
                return f"Élément {eid}", None, f"l'élément [{eid}] n'existe pas sur la page"
            cible = f'[data-vt="{eid}"]'
            nom = e["label"] or e["tag"]
            if t == "fill":
                texte = str(action.get("texte", ""))
                self.page.fill(cible, texte, timeout=5000)
                garde = self.page.input_value(cible, timeout=3000)
                if garde != texte:
                    self._anomalie("saisie", f"Le champ « {nom} » ne garde pas le texte saisi : tapé « {texte} », affiché « {garde} »")
                self._attendre()
                return f"Saisit « {texte} » dans « {nom} »", {"type": "fill", "selecteur": e["selecteur"], "valeur": texte, "nom": nom}, None
            if t == "select":
                valeur = str(action.get("texte", ""))
                self.page.select_option(cible, label=valeur, timeout=5000)
                self._attendre()
                return f"Choisit « {valeur} » dans « {nom} »", {"type": "select", "selecteur": e["selecteur"], "valeur": valeur, "nom": nom}, None
            # par défaut : clic
            self.page.click(cible, timeout=5000)
            self._attendre()
            return f"Clique sur « {nom} »", {"type": "click", "selecteur": e["selecteur"], "nom": nom}, None
        except ErreurPlaywright as err:
            return f"Action {t}", None, str(err).splitlines()[0][:160]


def resumer(obs, alertes=()):
    """Description textuelle de la page, pour l'IA."""
    lignes = [f"URL : {obs['url']}", f"Titre : {obs['titre']}"]
    if alertes:
        lignes.append("Fenêtres d'alerte affichées par le site depuis la dernière action (déjà fermées) : "
                      + " | ".join(f"« {a} »" for a in alertes))
    lignes.append("Éléments interactifs (numéro, type, libellé) :")
    for e in obs["elements"]:
        genre = {"a": "lien", "button": "bouton", "select": "liste", "textarea": "zone de texte"}.get(e["tag"], e["tag"])
        if e["tag"] == "input":
            genre = {"checkbox": "case à cocher", "radio": "bouton radio", "submit": "bouton", "password": "champ mot de passe"}.get(e["type"], "champ texte")
        extra = ""
        if "valeur" in e and e["tag"] != "select" and e["type"] not in ("submit", "button"):
            extra = f" (valeur actuelle : « {e['valeur']} »)"
        if e["tag"] == "select":
            extra = f" (choix : {', '.join(e.get('options', []))} ; actuel : {e.get('valeur')})"
        if "coche" in e:
            extra = " (coché)" if e["coche"] else " (non coché)"
        lignes.append(f"[{e['id']}] {genre} « {e['label']} »{extra}")
    im = obs["images"]
    if im["total"]:
        lignes.append(f"Images visibles : {im['total']} ({im['distinctes']} fichier(s) d'image distinct(s))")
    lignes += ["Texte visible de la page :", obs["texte"][:1800]]
    return "\n".join(lignes)
