import json
from pathlib import Path

import pytest

from automat import entwurf as E, lauf
from automat.config import Settings
from automat.meta import MetaFehler
from automat.status import Status

ORIGINAL_VERALTET = lauf._veraltet


@pytest.fixture(autouse=True)
def nie_veraltet(monkeypatch):
    # Ablauftests sollen nicht vom heutigen Datum abhaengen
    monkeypatch.setattr(lauf, "_veraltet", lambda pid, heute=None: False)


BEISPIEL = {
    "id": "2026-11-12-christkindlmarkt-landshut",
    "thema": "Christkindlmarkt Landshut öffnet",
    "ernst": False,
    "hook": "🎄 Servus Landshut, da Christkindlmarkt sperrt auf!",
    "text": "📅 Ab 24. November auf der Freyung.\n🕯️ Täglich ab 11 Uhr.",
    "aufforderung": "👉 Wer geht hin? Schreibt's uns!",
    "bildtext": "Christkindlmarkt Landshut ab 24. November",
    "bild": "05_text-oben.jpg",
    "quelle": {"name": "Stadt Landshut", "url": "https://www.landshut.de/pm"},
    "hashtags": ["Landshut", "#Christkindlmarkt"],
    "recherche": "Ausloeser BR, Primaerquelle PM der Stadt.",
}


def test_caption_raster():
    c = E.caption(BEISPIEL)
    assert c.startswith("🎄 Servus Landshut")
    assert "Quelle: Stadt Landshut, https://www.landshut.de/pm" in c
    assert "Radio Boarisch · Klingt nach Dahoam." in c
    assert "#RadioBoarisch #KlingtNachDahoam #Landshut #Christkindlmarkt" in c
    assert c.endswith("Bild: KI-generiert.")
    assert E.pruefen(BEISPIEL).ok


def test_ernst_ohne_emoji_dialekt_hashtags():
    e = dict(BEISPIEL, ernst=True, hashtags=[], aufforderung="",
             hook="Der Volksmusikant X ist gestorben.", text="Er wurde 80 Jahre alt.")
    assert E.pruefen(e).ok
    c = E.caption(e)
    assert "#" not in c and not E.EMOJI_RE.search(c)
    e2 = dict(e, hook="Servus, traurige Nachricht 😢")
    f = E.pruefen(e2).fehler
    assert any("Emojis" in x for x in f) and any("Dialekt" in x for x in f)


@pytest.mark.parametrize("url", ["https://www.br.de/nachrichten/x", "https://dpa.de/y",
                                  "https://www.antenne.de/z"])
def test_ausloeser_nie_quelle(url):
    e = dict(BEISPIEL, quelle={"name": "x", "url": url})
    assert not E.pruefen(e).ok


def test_bild_nicht_wiederholen_und_existiert():
    assert not E.pruefen(BEISPIEL, ["05_text-oben.jpg"]).ok
    assert not E.pruefen(dict(BEISPIEL, bild="99_gibts-nicht.jpg")).ok


def test_keine_zusage_und_keine_eigene_quellenzeile():
    assert not E.pruefen(dict(BEISPIEL, text="Der Titel ist in unserer Rotation.")).ok
    assert not E.pruefen(dict(BEISPIEL, text="Quelle: irgendwas")).ok


# ------------------------------------------------------------ Ablauf mit Attrappen

class FakeTG:
    def __init__(self):
        self.gesendet, self.queue, self.msg_id, self.entfernt, self.acks = [], [], 100, [], []

    def updates(self, offset, warten=0):
        self.acks.append(offset)
        return [u for u in self.queue if offset is None or u["update_id"] >= offset]

    def foto(self, chat, pfad, caption=""):
        assert Path(pfad).is_file()
        self.msg_id += 1
        self.gesendet.append(("foto", chat, caption))
        return {"message_id": self.msg_id}

    def text(self, chat, text, knoepfe=None, antwort_auf=None):
        self.msg_id += 1
        self.gesendet.append(("text", chat, text, knoepfe))
        return {"message_id": self.msg_id}

    def knoepfe_weg(self, chat, mid):
        self.entfernt.append(mid)

    def callback_antwort(self, cid, text=""):
        pass

    def klick(self, uid, data, chat="42", msg=102):
        self.queue.append({"update_id": uid, "callback_query": {
            "id": f"cb{uid}", "data": data, "from": {"id": int(chat)},
            "message": {"message_id": msg, "chat": {"id": int(chat)}}}})


class FakeMeta:
    def __init__(self, fehler_fb=False):
        self.calls, self.fehler_fb = [], fehler_fb

    def instagram(self, ig, url, cap):
        self.calls.append(("ig", ig, url, cap))
        return {"id": "ig1", "link": "https://instagram.com/p/x"}

    def facebook(self, page, url, cap):
        self.calls.append(("fb", page, url, cap))
        if self.fehler_fb:
            raise MetaFehler("kaputt")
        return {"id": "1_2", "link": "https://facebook.com/1_2"}


def settings(meta=True):
    return Settings("tok", "42", "mt" if meta else "", "page" if meta else "",
                    "igu" if meta else "", "v27.0", "https://raw.example/redaktion")


def einmal(st, tg, meta, s, entwuerfe=()):
    lauf.importieren(st, [("claude/x", f"entwuerfe/{e['id']}.json", e) for e in entwuerfe], tg, s.telegram_chat_id)
    lauf.senden(st, tg, s.telegram_chat_id)
    lauf.antworten(st, tg, s.telegram_chat_id)
    lauf.posten(st, s, tg, meta, lambda m: None)


def test_ja_veroeffentlicht(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [BEISPIEL])
    pid = BEISPIEL["id"]
    p = st.posts[pid]
    assert p["status"] == "gesendet" and st.bild(pid).is_file()
    knoepfe = tg.gesendet[1][3]
    assert knoepfe[0][0]["callback_data"] == f"ja:{p['key']}"
    assert not meta.calls  # ohne Antwort passiert nichts
    einmal(st, tg, meta, s, [BEISPIEL])  # erneuter Lauf: nichts doppelt
    assert sum(1 for g in tg.gesendet if g[0] == "foto") == 1 and not meta.calls

    tg.klick(1, f"ja:{p['key']}")
    einmal(st, tg, meta, s, [BEISPIEL])
    assert p["status"] == "veroeffentlicht"
    assert [c[0] for c in meta.calls] == ["ig", "fb"]
    assert meta.calls[0][2] == f"https://raw.example/redaktion/posts/{pid}/bild.jpg"
    assert meta.calls[0][3] == E.caption(BEISPIEL)
    # doppelter Klick / naechster Lauf veroeffentlicht nicht nochmal
    tg.klick(2, f"ja:{p['key']}")
    einmal(st, tg, meta, s)
    assert len(meta.calls) == 2


def test_nein_verwirft(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [BEISPIEL])
    tg.klick(1, f"nein:{st.posts[BEISPIEL['id']]['key']}")
    einmal(st, tg, meta, s)
    assert st.posts[BEISPIEL["id"]]["status"] == "verworfen" and not meta.calls


def test_fremder_chat_wird_ignoriert(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [BEISPIEL])
    tg.klick(1, f"ja:{st.posts[BEISPIEL['id']]['key']}", chat="999")
    einmal(st, tg, meta, s)
    assert st.posts[BEISPIEL["id"]]["status"] == "gesendet" and not meta.calls


def test_ohne_meta_manuell(tmp_path):
    st, tg, s = Status(tmp_path), FakeTG(), settings(meta=False)
    einmal(st, tg, None, s, [BEISPIEL])
    tg.klick(1, f"ja:{st.posts[BEISPIEL['id']]['key']}")
    einmal(st, tg, None, s)
    assert st.posts[BEISPIEL["id"]]["status"] == "freigegeben_manuell"


def test_teilfehler_und_nochmal(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(fehler_fb=True), settings()
    einmal(st, tg, meta, s, [BEISPIEL])
    key = st.posts[BEISPIEL["id"]]["key"]
    tg.klick(1, f"ja:{key}")
    einmal(st, tg, meta, s)
    assert st.posts[BEISPIEL["id"]]["status"] == "teilweise"
    meta.fehler_fb = False
    tg.klick(2, f"nochmal:{key}")
    einmal(st, tg, meta, s)
    assert st.posts[BEISPIEL["id"]]["status"] == "veroeffentlicht"
    assert [c[0] for c in meta.calls] == ["ig", "fb", "fb"]  # Instagram nicht doppelt


def test_ungueltig_wird_nicht_gesendet(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [dict(BEISPIEL, quelle={"name": "BR", "url": "https://br.de/x"})])
    assert st.posts[BEISPIEL["id"]]["status"] == "ungueltig"
    assert not any(g[0] == "foto" for g in tg.gesendet)


def test_testentwurf_veroeffentlicht_nie(tmp_path):
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    pid = lauf.testentwurf(st)
    einmal(st, tg, meta, s)
    tg.klick(1, f"ja:{st.posts[pid]['key']}")
    einmal(st, tg, meta, s)
    assert st.posts[pid]["status"] == "test_ok" and not meta.calls


def test_veraltet(tmp_path):
    from datetime import date
    assert ORIGINAL_VERALTET("2026-11-01-x", date(2026, 11, 10))
    assert not ORIGINAL_VERALTET("2026-11-08-x", date(2026, 11, 10))
    lauf._veraltet = ORIGINAL_VERALTET
    st, tg = Status(tmp_path), FakeTG()
    lauf.importieren(st, [("b", "entwuerfe/a.json", dict(BEISPIEL, id="2020-01-01-alt"))], tg, "42")
    assert st.posts["2020-01-01-alt"]["status"] == "veraltet" and not tg.gesendet


def test_beispieldatei_ist_gueltig():
    e = json.loads((Path(__file__).parent.parent / "docs" / "beispiel-entwurf.json").read_text())
    assert E.pruefen(e).ok


def test_metacheck_mit_attrappe():
    from automat import metacheck

    class M:
        def _req(self, methode, pfad, **p):
            if pfad == "debug_token":
                return {"data": {"is_valid": True, "type": "PAGE", "expires_at": 0,
                                 "scopes": sorted(metacheck.NOETIG_IG | metacheck.NOETIG_FB)}}
            if pfad == "page":
                return {"name": "Radio Boarisch", "instagram_business_account": {"id": "igu"}}
            if pfad == "igu":
                return {"username": "radioboarisch"}
            if pfad.endswith("content_publishing_limit"):
                return {"data": [{"quota_usage": 0, "config": {"quota_total": 100}}]}
            raise AssertionError(pfad)

    ok, z = metacheck.pruefen(settings(), M())
    assert ok, z
    assert "mt" not in "\n".join(z)  # Token nie in der Ausgabe


def test_datum_bleibt_zusammen():
    from automat.render import _woerter
    assert _woerter("Markt ab 27. November") == ["Markt", "ab", "27. November"]


THEMEN = {
    "id": "2026-11-12-themen",
    "themen": [
        {"titel": "Christkindlmarkt Landshut", "worum": "Start am Donnerstag.",
         "quelle": {"name": "Stadt Landshut", "url": "https://www.landshut.de/pm"},
         "region": "niederbayern", "ort": "Landshut"},
        {"titel": "Volksmusiktag", "worum": "Programm steht.",
         "quelle": {"name": "Veranstalter", "url": "https://example.org/pm"},
         "region": "oberpfalz", "ort": "Neunburg vorm Wald"},
        {"titel": "Feuerwehr-Jubiläum", "worum": "150 Jahre.",
         "quelle": {"name": "Feuerwehr", "url": "https://example.org/ff"},
         "region": "unterfranken", "ort": "Hammelburg"},
    ],
}


def test_themen_wahl_und_entwurf(tmp_path):
    from automat import themen
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    t = st.themen[THEMEN["id"]]
    assert t["status"] == "gesendet"
    knoepfe = tg.gesendet[-1][3]
    assert [k["callback_data"] for k in knoepfe[0]] == [f"t:{t['key']}:{i}" for i in (1, 2, 3)]
    assert knoepfe[1][0]["callback_data"] == f"t:{t['key']}:0"
    assert themen.offen(st, lambda _: False) == []

    tg.klick(1, f"t:{t['key']}:2")
    lauf.antworten(st, tg, "42")
    assert t["status"] == "gewaehlt" and t["gewaehlt"] == 2
    offen = themen.offen(st, lambda _: False)
    assert offen[0]["art"] == "entwurf" and offen[0]["thema_ref"] == "2026-11-12-themen#2" and offen[0]["titel"] == "Volksmusiktag"
    tg.klick(2, f"t:{t['key']}:3")  # zweiter Klick aendert nichts
    lauf.antworten(st, tg, "42")
    assert t["gewaehlt"] == 2

    einmal(st, tg, meta, s, [dict(BEISPIEL, thema_ref="2026-11-12-themen#2")])
    assert t["status"] == "erledigt" and t["entwurf"] == BEISPIEL["id"]
    assert st.posts[BEISPIEL["id"]]["status"] == "gesendet"
    assert themen.offen(st, lambda _: False) == []


def test_neuer_themenvorschlag_ersetzt_alten(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    alt = st.themen[THEMEN["id"]]
    zweiter = dict(THEMEN, id="2026-11-12-themen-2")
    themen.importieren(st, [("b", "themen/y.json", zweiter)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    assert alt["status"] == "ersetzt" and alt["tg_msg"] in tg.entfernt
    assert st.themen["2026-11-12-themen-2"]["status"] == "gesendet"
    tg.klick(1, f"t:{alt['key']}:1", msg=alt["tg_msg"])  # Klick auf alten Vorschlag
    lauf.antworten(st, tg, "42")
    assert alt["status"] == "ersetzt" and themen.offen(st, lambda _: False) == []
    # ein schon gewaehltes Thema wird nicht ersetzt
    neu = st.themen["2026-11-12-themen-2"]
    tg.klick(2, f"t:{neu['key']}:3", msg=neu["tg_msg"])
    lauf.antworten(st, tg, "42")
    themen.importieren(st, [("b", "themen/z.json", dict(THEMEN, id="2026-11-12-themen-3"))], tg, "42",
                       lambda _: False)
    themen.senden(st, tg, "42")
    assert neu["status"] == "gewaehlt"


def test_tagesdatei_ueberschrieben_gilt_als_neuer_vorschlag(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    anders = dict(THEMEN, themen=[dict(THEMEN["themen"][0], titel="Ganz neues Thema")])
    assert themen.importieren(st, [("b", "themen/x.json", anders)], tg, "42", lambda _: False) == 1
    assert st.themen[THEMEN["id"] + "-2"]["themen"][0]["titel"] == "Ganz neues Thema"
    # gleicher Inhalt erneut: kein dritter Vorschlag
    assert themen.importieren(st, [("b", "themen/x.json", anders)], tg, "42", lambda _: False) == 0


def test_themen_keins_und_fremd(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    key = st.themen[THEMEN["id"]]["key"]
    tg.klick(1, f"t:{key}:1", chat="999")
    lauf.antworten(st, tg, "42")
    assert st.themen[THEMEN["id"]]["status"] == "gesendet"
    tg.klick(2, f"t:{key}:0")
    lauf.antworten(st, tg, "42")
    assert st.themen[THEMEN["id"]]["status"] == "verworfen"


def test_themen_pruefung():
    from automat import themen
    assert themen.pruefen(THEMEN) == []
    kaputt = {"id": "2026-11-12-themen", "themen": [
        {"titel": "x", "worum": "y", "quelle": {"name": "BR", "url": "https://www.br.de/x"}}]}
    assert themen.pruefen(kaputt)


def test_themen_anfordern(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    tg.queue.append({"update_id": 1, "message": {"text": "/themen", "chat": {"id": 42, "type": "private"}}})
    lauf.antworten(st, tg, "42")
    assert "Angefordert" in tg.gesendet[-1][2]
    tg.queue.append({"update_id": 2, "message": {"text": "/themen", "chat": {"id": 42, "type": "private"}}})
    lauf.antworten(st, tg, "42")
    assert "schon angefordert" in tg.gesendet[-1][2]
    assert themen.offen(st, lambda _: False)[0]["art"] == "themenlauf"
    # fremder Chat kann nichts anfordern
    st2 = Status(tmp_path / "b")
    tg.queue = [{"update_id": 3, "message": {"text": "/themen", "chat": {"id": 7, "type": "private"}}}]
    lauf.antworten(st2, tg, "42")
    assert themen.offen(st2, lambda _: False) == []
    # neue Themendatei erledigt die Anforderung
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    assert themen.offen(st, lambda _: False) == []


def test_erwaehnungen_instagram_mit_at_facebook_mit_name(tmp_path):
    e = dict(BEISPIEL, erwaehnungen=[{"name": "Stadt Landshut", "instagram": "@stadtlandshut",
                                     "beleg": "https://www.landshut.de/"}])
    assert E.pruefen(e).ok
    assert "Mehr bei: @stadtlandshut" in E.caption(e, "instagram")
    assert "Mehr bei: Stadt Landshut" in E.caption(e, "facebook")
    assert "@" not in E.caption(e, "facebook")
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [e])
    tg.klick(1, f"ja:{st.posts[e['id']]['key']}")
    einmal(st, tg, meta, s)
    ig, fb = meta.calls
    assert "@stadtlandshut" in ig[3] and "@stadtlandshut" not in fb[3]


def test_erwaehnungen_pruefung():
    ohne_beleg = dict(BEISPIEL, erwaehnungen=[{"name": "X", "instagram": "x_y"}])
    assert not E.pruefen(ohne_beleg).ok
    kaputt = dict(BEISPIEL, erwaehnungen=[{"name": "X", "instagram": "ungültig konto",
                                          "beleg": "https://x.de"}])
    assert not E.pruefen(kaputt).ok
    nur_name = dict(BEISPIEL, erwaehnungen=[{"name": "Trachtenverein X"}])
    assert E.pruefen(nur_name).ok


def test_hashtag_grenzen():
    viele = dict(BEISPIEL, hashtags=[f"Tag{i}" for i in range(11)])
    assert not E.pruefen(viele).ok
    zehn = dict(BEISPIEL, hashtags=[f"Tag{i}" for i in range(10)])
    assert E.pruefen(zehn).ok
    wenige = dict(BEISPIEL, hashtags=["Landshut"])
    assert any("zusaetzliche Hashtags" in h for h in E.pruefen(wenige).hinweise)


def _msg(uid, text, chat=42):
    return {"update_id": uid, "message": {"message_id": 500 + uid, "text": text,
                                          "chat": {"id": chat, "type": "private"}}}


def test_hinweis_wird_entwurf(tmp_path):
    from automat import themen
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    tg.queue.append(_msg(1, "Leonhardiritt Bad Tölz https://www.br.de/x"))
    lauf.antworten(st, tg, "42")
    assert "Notiert" in tg.gesendet[-1][2]
    offen = themen.offen(st, lambda _: False)
    assert offen[0]["art"] == "hinweis" and "Leonhardiritt" in offen[0]["text"]
    ref = offen[0]["hinweis_ref"]
    einmal(st, tg, meta, s, [dict(BEISPIEL, hinweis_ref=ref)])
    assert themen.offen(st, lambda _: False) == []
    assert st.posts[BEISPIEL["id"]]["status"] == "gesendet"


def test_hinweis_rueckmeldung_und_abbrechen(tmp_path):
    from automat import hinweise, themen
    st, tg = Status(tmp_path), FakeTG()
    tg.queue += [_msg(1, "Gerücht über irgendwas"), _msg(2, "danke")]
    lauf.antworten(st, tg, "42")
    a1, a2 = [a for a in st.daten["anforderungen"] if a["art"] == "hinweis"]
    hinweise.rueckmeldungen(st, [("b", "rueckmeldungen/x.json",
                                 {"id": "r1", "hinweis_ref": a1["id"], "text": "Keine Primärquelle."})], tg, "42")
    assert a1["status"] == "ohne_entwurf" and "Keine Primärquelle" in tg.gesendet[-1][2]
    hinweise.rueckmeldungen(st, [("b", "rueckmeldungen/x.json",
                                 {"id": "r1", "hinweis_ref": a1["id"], "text": "x"})], tg, "42")
    assert sum("Keine Primärquelle" in g[2] for g in tg.gesendet if g[0] == "text") == 1
    tg.klick(3, f"h:{a2['id']}")
    lauf.antworten(st, tg, "42")
    assert a2["status"] == "verworfen"
    assert themen.offen(st, lambda _: False) == []


def test_hinweis_nur_vom_betreiber(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    tg.queue.append(_msg(1, "fremder Hinweis", chat=999))
    lauf.antworten(st, tg, "42")
    assert themen.offen(st, lambda _: False) == [] and not tg.gesendet


def test_themenanforderung_und_hinweis_getrennt(tmp_path):
    from automat import themen
    st, tg = Status(tmp_path), FakeTG()
    tg.queue += [_msg(1, "Stichwort Kirta"), _msg(2, "/themen")]
    lauf.antworten(st, tg, "42")
    assert "Angefordert" in tg.gesendet[-1][2]
    themen.importieren(st, [("b", "themen/x.json", THEMEN)], tg, "42", lambda _: False)
    arten = [o["art"] for o in themen.offen(st, lambda _: False)]
    assert arten == ["hinweis"]  # Themenlauf erledigt, Hinweis bleibt offen


def _jpeg_mit_gps() -> bytes:
    import io
    from PIL import Image
    img = Image.new("RGB", (1600, 1200), (120, 90, 60))
    exif = Image.Exif()
    exif[0x010F] = "Handyhersteller"           # Make
    exif[0x8825] = {2: (48.0, 8.0, 0.0)}        # GPS-Block
    b = io.BytesIO()
    img.save(b, "JPEG", exif=exif.tobytes())
    return b.getvalue()


def test_foto_hinweis_ohne_metadaten_und_entwurf(tmp_path):
    from PIL import Image
    from automat import themen
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    tg.datei = lambda fid: _jpeg_mit_gps()
    tg.queue.append({"update_id": 1, "message": {
        "message_id": 7, "caption": "Kirta in Dachau", "chat": {"id": 42, "type": "private"},
        "photo": [{"file_id": "klein", "file_size": 10}, {"file_id": "gross", "file_size": 99}]}})
    lauf.antworten(st, tg, "42")
    h = themen.offen(st, lambda _: False)[0]
    assert h["art"] == "hinweis" and h["bild_feld"].startswith("eigen:")
    gespeichert = Image.open(h["eigenes_foto"])
    assert not gespeichert.getexif()            # Metadaten entfernt
    e = dict(BEISPIEL, bild=h["bild_feld"], bildtext_lage="unten", hinweis_ref=h["hinweis_ref"])
    assert E.pruefen(e).ok
    cap = E.caption(e)
    assert cap.endswith("Bild: Radio Boarisch.") and "KI-generiert" not in cap
    einmal(st, tg, meta, s, [e])
    p = st.posts[e["id"]]
    assert p["status"] == "gesendet" and Image.open(st.bild(e["id"])).size == (1080, 1350)


def test_foto_ohne_unterschrift_wird_nachgefragt(tmp_path):
    st, tg = Status(tmp_path), FakeTG()
    tg.queue.append({"update_id": 1, "message": {"message_id": 7, "chat": {"id": 42, "type": "private"},
                                                 "photo": [{"file_id": "x"}]}})
    lauf.antworten(st, tg, "42")
    assert "Bildunterschrift" in tg.gesendet[-1][2]
    assert not st.daten.get("anforderungen")


def test_eigenes_foto_fehlt(tmp_path):
    st, tg = Status(tmp_path), FakeTG()
    e = dict(BEISPIEL, bild="eigen:gibtsnicht", bildtext_lage="unten")
    lauf.importieren(st, [("b", "entwuerfe/x.json", e)], tg, "42")
    assert st.posts[e["id"]]["status"] == "ungueltig"


def test_eigenes_foto_ohne_bildtext():
    e = dict(BEISPIEL, bild="eigen:abc", bildtext="")
    assert E.pruefen(e).ok


def test_dauerlauf_wiederholt_und_endet(tmp_path, monkeypatch):
    uhr = iter([0, 0, 10, 10, 20, 20, 70, 70, 9999])
    monkeypatch.setattr(lauf.time, "monotonic", lambda: next(uhr))
    aufrufe = []
    monkeypatch.setattr(lauf, "zyklus", lambda *a, **k: aufrufe.append(k.get("warten")))
    monkeypatch.setattr(lauf, "_branches_holen", lambda repo: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    assert lauf.main(["--status", str(tmp_path), "--dauer", "1"]) == 0
    assert len(aufrufe) >= 2 and all(w is not None and w <= 25 for w in aufrufe)


def test_programm_startet_als_modul():
    """Schutz vor dem Fehler vom 11.11.: ohne __main__-Block lief der Automat stumm leer."""
    import os
    import subprocess
    import sys
    env = {k: v for k, v in os.environ.items() if not k.startswith(("TELEGRAM", "META"))}
    r = subprocess.run([sys.executable, "-m", "automat.lauf", "--status", "/nonexistent-xyz"],
                       capture_output=True, text=True, env=env,
                       cwd=Path(__file__).parent.parent)
    assert "TELEGRAM_BOT_TOKEN fehlt" in r.stdout


def test_bildgen_4_5_und_antwort(monkeypatch, tmp_path):
    import base64, io
    from PIL import Image
    from automat import bildgen

    buf = io.BytesIO()
    Image.new("RGB", (1024, 1024), (90, 120, 80)).save(buf, "JPEG")
    roh = base64.b64encode(buf.getvalue()).decode()

    class Antwort:
        ok, status_code, headers = True, 200, {"content-type": "application/json"}
        def json(self):
            return {"success": True, "result": {"image": roh}}

    gesendet = {}
    def post(url, json, timeout, headers):
        gesendet.update(url=url, body=json, auth=headers["Authorization"])
        return Antwort()
    monkeypatch.setattr(bildgen.requests, "post", post)
    ziel = tmp_path / "x.jpg"
    bildgen.erzeugen("A lake.", ziel, seed=1, zugangsdaten=("konto", "tok"))
    assert Image.open(ziel).size == (1080, 1350)
    assert "seed" not in gesendet["body"]
    assert gesendet["url"].endswith("/accounts/konto/ai/run/@cf/black-forest-labs/flux-1-schnell")
    assert gesendet["body"]["steps"] <= 8 and "lettering" in gesendet["body"]["prompt"]
    assert gesendet["auth"] == "Bearer tok"


def test_bildgen_ohne_secrets(monkeypatch):
    from automat import bildgen
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    with pytest.raises(bildgen.BildFehler, match="Secret fehlt"):
        bildgen.zugang()


def test_bildgen_probiert_aufrufformen(monkeypatch, tmp_path):
    import io
    from PIL import Image
    from automat import bildgen

    buf = io.BytesIO()
    Image.new("RGB", (896, 1120)).save(buf, "JPEG")

    class Antwort:
        def __init__(self, code, art, inhalt=b""):
            self.status_code, self.ok, self.content = code, code < 400, inhalt
            self.headers, self.text = {"content-type": art}, ""
        def json(self):
            return {"success": False, "errors": [{"message": "expects multipart"}]}

    aufrufe = []
    def post(url, timeout, headers, json=None, files=None):
        aufrufe.append("form" if files else "json")
        if files:
            return Antwort(200, "image/jpeg", buf.getvalue())
        return Antwort(400, "application/json")
    monkeypatch.setattr(bildgen.requests, "post", post)
    aufruf = bildgen.erzeugen("A lake.", tmp_path / "y.jpg", modell="@cf/x/flux-2-dev",
                              zugangsdaten=("k", "t"))
    assert aufrufe == ["json", "form"] and aufruf.startswith("form:width,height")
    assert Image.open(tmp_path / "y.jpg").size == (1080, 1350)


MOTIV = dict(BEISPIEL, bildmotiv="A Bavarian old town square in winter dusk, wide calm sky above.",
             bildtext_lage="oben")


def test_ki_bild_wird_verwendet(tmp_path, monkeypatch):
    from PIL import Image
    from automat import bildgen
    erzeugt = []
    def ki_bild(motiv, ziel):
        erzeugt.append(motiv)
        Image.new("RGB", (1080, 1350), (10, 20, 30)).save(ziel)
        return "json"
    monkeypatch.setattr(bildgen, "konfiguriert", lambda: True)
    monkeypatch.setattr(bildgen, "ki_bild", ki_bild)
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [MOTIV])
    p = st.posts[MOTIV["id"]]
    assert len(erzeugt) == 1 and erzeugt[0].startswith(MOTIV["bildmotiv"])
    assert "KI-Bild (lucid-origin)" in p["bildherkunft"]
    assert Image.open(st.bild(MOTIV["id"])).size == (1080, 1350)
    assert "lucid-origin" in tg.gesendet[0][2]
    assert E.caption(MOTIV).endswith("Bild: KI-generiert.")


def test_ki_bild_faellt_auf_pool_zurueck(tmp_path, monkeypatch):
    from automat import bildgen
    def kaputt(motiv, ziel):
        raise bildgen.BildFehler("HTTP 429: Kontingent")
    monkeypatch.setattr(bildgen, "konfiguriert", lambda: True)
    monkeypatch.setattr(bildgen, "ki_bild", kaputt)
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [MOTIV])
    p = st.posts[MOTIV["id"]]
    assert p["status"] == "gesendet" and st.bild(MOTIV["id"]).is_file()
    assert p["bildherkunft"].startswith("Bild: Pool 05_text-oben.jpg") and "429" in p["bildherkunft"]


def test_ki_bild_ohne_secrets_pool(tmp_path, monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [MOTIV])
    assert "Cloudflare-Secrets fehlen" in st.posts[MOTIV["id"]]["bildherkunft"]


def test_bildmotiv_pruefung():
    assert E.pruefen(MOTIV).ok
    assert not E.pruefen(dict(MOTIV, bildtext_lage="")).ok
    assert not E.pruefen(dict(MOTIV, bildmotiv="kurz")).ok
    assert not E.pruefen(dict(MOTIV, bild="gibtsnicht.jpg")).ok  # Pool-Rueckfall bleibt Pflicht


def test_bildsprache_muster_und_beispiel_gueltig():
    from automat import bildsprache as B
    muster = json.loads(Path("docs/bildsprache-muster.json").read_text(encoding="utf-8"))
    assert {m["bild_ki"]["art"] for m in muster} == set(B.ARTEN)
    for m in muster:
        assert B.pruefen(m["bild_ki"]) == ([], []), m["name"]
        assert len(B.prompt(m["bild_ki"])) <= B.PROMPT_MAX


def test_bildsprache_verbote_auch_verneint():
    from automat import bildsprache as B
    b = json.loads(Path("docs/beispiel-entwurf.json").read_text(encoding="utf-8"))["bild_ki"]
    for wort in ["a woman in a dirndl", "without any signs", "blue and white flags",
                 "people looking into the camera", "children playing", "a portrait of a woman", "picturesque postcard view", "no logos"]:
        f, _ = B.pruefen(dict(b, motiv=b["motiv"] + " " + wort))
        assert f, wort
    assert B.pruefen(dict(b, aufbau="schief"))[0]
    assert "golden hour" not in B.prompt(b) and B.HAUSSTIL in B.prompt(b)


def test_bildsprache_menschenleer_bei_blaulicht():
    from automat import bildsprache as B
    b = json.loads(Path("docs/beispiel-entwurf.json").read_text(encoding="utf-8"))["bild_ki"]
    assert B.MENSCHENLEER in B.prompt(dict(b, art="blaulicht"))
    assert B.MENSCHEN_STUFEN["belebt"] in B.prompt(b)
    assert B.MENSCHEN_STUFEN["wenige"] in B.prompt(dict(b, menschen="wenige"))
    assert B.MENSCHENLEER in B.prompt(dict(b, menschen="keine"))
    assert B.pruefen(dict(b, art="nachruf", menschen="wenige"))[0]  # ernst: immer menschenleer


def test_bildsprache_gesichter_und_kinder():
    from automat import bildsprache as B
    b = json.loads(Path("docs/beispiel-entwurf.json").read_text(encoding="utf-8"))["bild_ki"]
    b = dict(b, motiv="Vendors hanging fir branches over the counters of wooden market stalls.")
    assert B.pruefen(dict(b, motiv=b["motiv"] + " Happy faces everywhere."))[0]
    assert not B.pruefen(dict(b, motiv=b["motiv"] + " Faces in profile."))[0]
    assert B.pruefen(dict(b, motiv=b["motiv"] + " Children with balloons."))[0]
    assert not B.pruefen(dict(b, motiv=b["motiv"] + " Two children seen from behind."))[0]
    assert B.pruefen(dict(b, menschen="viele"))[0]


def test_bildsprache_kein_post_wie_der_vorige(tmp_path):
    e1 = json.loads(Path("docs/beispiel-entwurf.json").read_text(encoding="utf-8"))
    e1["id"] = "2026-11-12-eins"
    e2 = dict(e1, id="2026-11-12-zwei", bild="06_text-rechts.jpg")
    st, tg, meta, s = Status(tmp_path), FakeTG(), FakeMeta(), settings()
    einmal(st, tg, meta, s, [e1])
    einmal(st, tg, meta, s, [e2])
    f = st.posts["2026-11-12-zwei"]["fehler"]
    assert any("aufbau" in x for x in f) and any("farbwelt" in x for x in f)
    e3 = dict(e2, id="2026-11-12-drei", bild_ki=dict(e1["bild_ki"], aufbau="weite",
                                                      farbwelt="frost white, slate blue"))
    einmal(st, tg, meta, s, [e3])
    assert st.posts["2026-11-12-drei"]["status"] == "gesendet"


def test_facebook_seite_wird_klickbarer_link():
    e = dict(BEISPIEL, erwaehnungen=[
        {"name": "Stadt Passau", "instagram": "stadt.passau", "facebook": "StadtPassau",
         "beleg": "https://www.passau.de/"},
        {"name": "Trachtenverein X"}])
    p = E.pruefen(e)
    assert p.ok and any("Trachtenverein X" in h for h in p.hinweise)
    assert "Mehr bei: @stadt.passau, Trachtenverein X" in E.caption(e, "instagram")
    assert "Mehr bei: Stadt Passau (facebook.com/StadtPassau), Trachtenverein X" in E.caption(e, "facebook")
    assert not E.pruefen(dict(BEISPIEL, erwaehnungen=[{"name": "X", "facebook": "abc"}])).ok  # ohne Beleg


def test_bis_zu_zehn_erwaehnungen():
    zehn = [{"name": f"Ort {i}", "instagram": f"ort{i}", "beleg": "https://x.de"} for i in range(10)]
    assert E.pruefen(dict(BEISPIEL, erwaehnungen=zehn)).ok
    elf = zehn + [{"name": "Ort 10", "instagram": "ort10", "beleg": "https://x.de"}]
    assert not E.pruefen(dict(BEISPIEL, erwaehnungen=elf)).ok


def test_logo_in_ecke_gegenueber_bildtext(tmp_path, monkeypatch):
    from PIL import Image
    from automat import config, render
    assert render.logo_ecke("oben", "mitte") == ("unten", "rechts")
    assert render.logo_ecke("unten", "mitte") == ("oben", "rechts")
    assert render.logo_ecke("mitte", "rechts") == ("unten", "links")
    quelle = tmp_path / "grau.jpg"
    Image.new("RGB", (1080, 1350), (90, 90, 90)).save(quelle)
    mit = render.rendern("", "Test", tmp_path / "mit.jpg", quelle=quelle, lage="oben")
    ecke = (1080 - 260, 1350 - 120)
    assert Image.open(mit).getpixel(ecke) != (90, 90, 90)
    monkeypatch.setattr(config, "LOGO_HELL", tmp_path / "fehlt.png")
    ohne = render.rendern("", "Test", tmp_path / "ohne.jpg", quelle=quelle, lage="oben")
    px = Image.open(ohne).getpixel(ecke)
    assert all(abs(a - 90) <= 3 for a in px)


def test_naechster_themenlauf():
    from datetime import datetime
    from automat.themen import BERLIN, naechster_themenlauf as n
    assert n(datetime(2026, 11, 24, 3, 0, tzinfo=BERLIN)) == "heute 10:00 Uhr"
    assert n(datetime(2026, 11, 24, 10, 0, tzinfo=BERLIN)) == "morgen 10:00 Uhr"
    assert n(datetime(2026, 11, 28, 18, 0, tzinfo=BERLIN)) == "morgen 10:00 Uhr"    # Sa abends -> So


def test_dauerlauf_endet_bei_neuem_code_auf_main(tmp_path, monkeypatch):
    monkeypatch.setattr(lauf.time, "monotonic", lambda: 0)
    stand = iter(["aaa", "aaa", "bbb"])
    monkeypatch.setattr(lauf, "_main_stand", lambda repo: next(stand))
    monkeypatch.setattr(lauf, "_branches_holen", lambda repo: None)
    aufrufe = []
    monkeypatch.setattr(lauf, "zyklus", lambda *a, **k: aufrufe.append(1))
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    assert lauf.main(["--status", str(tmp_path), "--dauer", "300"]) == 0
    assert len(aufrufe) == 2   # zweiter Zyklus mit altem Stand, dann Ende


def test_gedankenstrich_nicht_allein():
    from automat import render
    assert render._woerter("230 Jahre Christkindlmarkt – ab 23. November") == [
        "230", "Jahre", "Christkindlmarkt\u00a0–", "ab", "23.\u00a0November"]


def test_bildtext_haupt_und_zusatzzeile():
    from automat import render
    assert render.teilen("230 Jahre Christkindlmarkt – ab 23. November") == ("230 Jahre Christkindlmarkt", "ab 23. November")
    assert render.teilen("Neues Album · ab Freitag") == ("Neues Album", "ab Freitag")
    assert render.teilen("Grüße aus Regensburg") == ("Grüße aus Regensburg", "")
    assert render.teilen("Rock-Festival in Passau") == ("Rock-Festival in Passau", "")


def test_offen_entwurf_im_branch_gilt_als_erledigt(tmp_path):
    from automat import offen as O, themen
    st = Status(tmp_path / "r")
    st.themen["2026-11-13-themen"] = {"status": "gewaehlt", "gewaehlt": 2,
                                       "themen": [{"titel": "a"}, {"titel": "b"}]}
    assert len(themen.offen(st, lambda _: False)) == 1
    ent = tmp_path / "entwuerfe"
    ent.mkdir()
    (ent / "x.json").write_text(json.dumps({"id": "x", "thema_ref": "2026-11-13-themen#2"}))
    (ent / "kaputt.json").write_text("{")
    refs = O.erledigte_refs(ent, tmp_path / "fehlt")
    assert refs == {"2026-11-13-themen#2"}
    assert themen.offen(st, lambda _: False, refs) == []


def test_themen_streuung():
    from automat import themen
    import copy
    assert themen.pruefen(THEMEN) == []
    ohne = copy.deepcopy(THEMEN); del ohne["themen"][0]["region"]
    assert any("region" in f for f in themen.pruefen(ohne))
    gleich = copy.deepcopy(THEMEN)
    for th in gleich["themen"]:
        th["region"] = "schwaben"
    assert any("mindestens 2 Regierungsbezirke" in f for f in themen.pruefen(gleich))
    gross = copy.deepcopy(THEMEN)
    gross["themen"][0]["ort"] = "München"; gross["themen"][1]["ort"] = "Augsburg"
    assert any("Grossstadt" in f for f in themen.pruefen(gross))
    landesweit = copy.deepcopy(THEMEN); landesweit["themen"][2].update(region="bayern", ort="Bayern")
    assert themen.pruefen(landesweit) == []


def test_hoechstens_ein_weihnachtsthema():
    from automat import themen
    import copy
    eins = copy.deepcopy(THEMEN)
    eins["themen"][0]["titel"] = "Landshuter Christkindlmarkt startet"
    assert themen.pruefen(eins) == []
    zwei = copy.deepcopy(eins)
    zwei["themen"][1].update(titel="Krippenausstellung in Dingolfing")
    assert any("Weihnachts" in f for f in themen.pruefen(zwei))
    assert not themen.ist_weihnachtlich({"titel": "Westernstadt öffnet", "worum": "Sternstunde?"})
    assert themen.ist_weihnachtlich({"titel": "Weihnachtssterne aus dem Christbaum", "worum": ""})


def test_fuenf_themenvorschlaege(tmp_path):
    from automat import themen
    import copy
    fuenf = copy.deepcopy(THEMEN)
    fuenf["themen"] += [
        {"titel": "Blasmusik-Wertungsspiel", "worum": "x.", "quelle": {"name": "Verband", "url": "https://example.org/a"},
         "region": "schwaben", "ort": "Kempten"},
        {"titel": "Theaterpremiere", "worum": "y.", "quelle": {"name": "Theater", "url": "https://example.org/b"},
         "region": "mittelfranken", "ort": "Nürnberg"}]
    assert themen.pruefen(fuenf) == []
    sechs = copy.deepcopy(fuenf); sechs["themen"].append(copy.deepcopy(fuenf["themen"][0]))
    assert any("ein bis 5" in f for f in themen.pruefen(sechs))
    zwei_bezirke = copy.deepcopy(fuenf)
    for k, th in enumerate(zwei_bezirke["themen"]):
        th["region"] = "schwaben" if k % 2 else "oberbayern"
    assert any("mindestens 3 Regierungsbezirke" in f for f in themen.pruefen(zwei_bezirke))
    drei_gross = copy.deepcopy(fuenf)
    for k, ort in enumerate(["München", "Augsburg", "Würzburg"]):
        drei_gross["themen"][k]["ort"] = ort
    assert any("Grossstadt" in f for f in themen.pruefen(drei_gross))
    st, tg = Status(tmp_path), FakeTG()
    themen.importieren(st, [("b", "themen/x.json", fuenf)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    knoepfe = tg.gesendet[-1][3]
    assert len(knoepfe[0]) == 5 and knoepfe[0][4]["text"] == "5️⃣"
    tg.klick(1, f"t:{st.themen[fuenf['id']]['key']}:5")
    lauf.antworten(st, tg, "42")
    assert st.themen[fuenf["id"]]["gewaehlt"] == 5


def test_naechste_runde():
    from datetime import datetime
    from automat.themen import BERLIN, naechste_runde as n
    assert n(datetime(2026, 11, 30, 9, 0, tzinfo=BERLIN)) == "heute 10:37 Uhr"
    assert n(datetime(2026, 11, 30, 12, 40, tzinfo=BERLIN)) == "heute 14:37 Uhr"
    assert n(datetime(2026, 11, 30, 21, 0, tzinfo=BERLIN)) == "morgen 10:37 Uhr"


def test_veranstaltungstipps_quote_und_fenster():
    from automat import themen
    import copy
    basis = {"id": "2026-12-20-themen", "themen": []}
    orte = [("oberbayern", "Dachau"), ("niederbayern", "Kelheim"), ("oberpfalz", "Amberg"),
            ("unterfranken", "Lohr a.Main"), ("schwaben", "Kempten")]
    for n, (r, o) in enumerate(orte, 1):
        basis["themen"].append({"titel": f"Thema {n}", "worum": "x.",
                                "quelle": {"name": "Stadt", "url": "https://example.org/a"},
                                "region": r, "ort": o})
    # ohne Tipps: Quote verfehlt
    assert any("Veranstaltungstipps" in f for f in themen.pruefen(basis))
    ok = copy.deepcopy(basis)
    ok["themen"][0]["tipp"] = {"datum": "2026-12-22"}
    ok["themen"][1]["tipp"] = {"datum": "2027-01-10"}
    ok["themen"][2]["tipp"] = {"datum": "2026-12-01", "bis": "2027-02-28"}   # laufende Ausstellung
    assert themen.pruefen(ok) == []
    zu_frueh = copy.deepcopy(ok); zu_frueh["themen"][0]["tipp"] = {"datum": "2026-12-21"}
    assert any("Tage nach dem Vorschlagstag" in f for f in themen.pruefen(zu_frueh))
    zu_spaet = copy.deepcopy(ok); zu_spaet["themen"][1]["tipp"] = {"datum": "2027-01-11"}
    assert any("Tage nach dem Vorschlagstag" in f for f in themen.pruefen(zu_spaet))
    kaputt = copy.deepcopy(ok); kaputt["themen"][0]["tipp"] = {"datum": "22.12.2026"}
    assert any("JJJJ-MM-TT" in f for f in themen.pruefen(kaputt))
    # alte Vorschlaege (vor 18.12.2026) brauchen keine Tipps
    alt = copy.deepcopy(basis); alt["id"] = "2026-12-17-themen"
    assert themen.pruefen(alt) == []
    assert [themen.tipp_min(n) for n in (5, 4, 3, 2, 1)] == [3, 2, 1, 1, 0]


def test_tipp_in_telegram_anzeige(tmp_path):
    from automat import themen
    import copy
    st, tg = Status(tmp_path), FakeTG()
    t = copy.deepcopy(THEMEN)
    t["themen"][0]["tipp"] = {"datum": "2026-11-20", "bis": "2026-12-23"}
    themen.importieren(st, [("b", "themen/x.json", t)], tg, "42", lambda _: False)
    themen.senden(st, tg, "42")
    text = tg.gesendet[-1][2]
    assert "🎟️ Tipp · 20.11.–23.12." in text


def test_sammelpost_mehrere_quellen():
    import copy
    from automat import entwurf as E
    e = copy.deepcopy(BEISPIEL)
    e["quellen"] = [{"name": "Stadt Lohr", "url": "https://www.lohr.de/a"}]
    cap = E.caption(e)
    assert "Quellen:\n" in cap and "Stadt Lohr, https://www.lohr.de/a" in cap
    assert "Quelle: " not in cap
    e["quellen"] = [{"name": "BR", "url": "https://www.br.de/x"}]
    assert any("Ausloeser" in f for f in E.pruefen(e).fehler)
