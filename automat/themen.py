"""Stufe 1: Themenvorschlaege. Claude legt themen/<JJJJ-MM-TT>-themen[-N].json mit
bis zu fuenf Themen an (geplant taeglich 10:00 Uhr, dazu /themen); der Betreiber waehlt per Telegram 1 bis 5 oder keins.
Erst danach schreibt Claude den vollstaendigen Entwurf (Stufe 2, entwuerfe/),
der wie bisher mit Ja/Nein freigegeben wird.

Format:
  {
    "id": "2026-11-11-themen",
    "themen": [
      {"titel": "Nürnberger Christkindlesmarkt öffnet",
       "worum": "ein bis zwei Sätze, worum es geht",
       "quelle": {"name": "Stadt Nürnberg", "url": "https://..."},
       "region": "mittelfranken", "ort": "Nürnberg",
       "ernst": false,
       "tipp": {"datum": "2026-11-27", "bis": "2026-12-23"}},   # nur bei Veranstaltungstipps
      ...
    ]
  }

Veranstaltungstipps (Betreiberentscheidung 17.12.2026, gilt fuer Vorschlaege ab 18.12.2026):
mindestens drei von fuenf Themen sind Tipps "was ist los in Bayern, was kann ich unternehmen"
mit Feld "tipp": {"datum": erster Tag, "bis": letzter Tag (optional, z. B. Ausstellungen)}.
Der Termin muss im Fenster 2 bis 21 Tage nach dem Vorschlagstag liegen (laufende
Ausstellungen zaehlen, wenn sie in diesem Fenster offen sind).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from . import entwurf as E
from .status import jetzt, schluessel

NUMMERN = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
MAX_THEMEN = 5   # Betreiberentscheidung 24.11.2026: einmal taeglich fuenf Vorschlaege

# Geplante Themenlaeufe (Betreiberentscheidung 17.11.2026, abends geaendert): taeglich
# 4:30, 10:00 und 17:00 Uhr. Muss zu den Routinen "Radio Boarisch – Themenlauf ..." passen.
TERMINE = [(10, 0)]
WERKTAGE = range(0, 7)   # Mo=0 .. So=6 – jeden Tag
BERLIN = ZoneInfo("Europe/Berlin")
WOCHENTAG = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def naechster_themenlauf(jetzt_: datetime | None = None) -> str:
    """z. B. 'heute 10:00 Uhr', 'morgen 4:30 Uhr', 'Mo 4:30 Uhr'."""
    jetzt_ = (jetzt_ or datetime.now(BERLIN)).astimezone(BERLIN)
    for tage in range(8):
        tag = (jetzt_ + timedelta(days=tage)).date()
        if tag.weekday() not in WERKTAGE:
            continue
        for h, m in TERMINE:
            t = datetime(tag.year, tag.month, tag.day, h, m, tzinfo=BERLIN)
            if t > jetzt_:
                wann = "heute" if tage == 0 else "morgen" if tage == 1 else WOCHENTAG[tag.weekday()]
                return f"{wann} {h}:{m:02d} Uhr"
    return "demnächst"


ZEITPLAN = "täglich um 10:00 Uhr"

# Claude-Runde (Entwuerfe, /themen, Hinweise) seit 30.11.2026 nur noch zu diesen Zeiten
# statt stuendlich; muss zum Zeitplan der Routine passen. Den Automaten haelt seither der
# GitHub-Workflow "Waechter" am Leben.
RUNDEN = [(10, 37), (11, 37), (12, 37), (14, 37), (17, 37), (20, 37)]
RUNDEN_TEXT = "10:37, 11:37, 12:37, 14:37, 17:37 oder 20:37 Uhr"


def _naechster(termine, tage_ok, jetzt_: datetime | None) -> str:
    jetzt_ = (jetzt_ or datetime.now(BERLIN)).astimezone(BERLIN)
    for tage in range(8):
        tag = (jetzt_ + timedelta(days=tage)).date()
        if tag.weekday() not in tage_ok:
            continue
        for h, m in termine:
            t = datetime(tag.year, tag.month, tag.day, h, m, tzinfo=BERLIN)
            if t > jetzt_:
                wann = "heute" if tage == 0 else "morgen" if tage == 1 else WOCHENTAG[tag.weekday()]
                return f"{wann} {h}:{m:02d} Uhr"
    return "demnächst"


def naechste_runde(jetzt_: datetime | None = None) -> str:
    """Wann Claude das naechste Mal Entwuerfe, /themen und Hinweise bearbeitet."""
    return _naechster(RUNDEN, range(0, 7), jetzt_)


# Streuung (Betreiberentscheidung 18.11.2026): Themen aus ganz Bayern, nicht nur aus den
# grossen Staedten. region = Regierungsbezirk des Themas, "bayern" fuer landesweite Themen.
REGIONEN = ["oberbayern", "niederbayern", "oberpfalz", "oberfranken", "mittelfranken",
            "unterfranken", "schwaben", "bayern"]
REGION_NAME = {"oberbayern": "Oberbayern", "niederbayern": "Niederbayern", "oberpfalz": "Oberpfalz",
               "oberfranken": "Oberfranken", "mittelfranken": "Mittelfranken",
               "unterfranken": "Unterfranken", "schwaben": "Schwaben", "bayern": "ganz Bayern"}
# Abwechslung (Betreiberentscheidung 23.11.2026): hoechstens ein Weihnachts-/Adventsthema
# pro Vorschlag. Vom 18. bis 23.11. waren 30 von 39 Themen weihnachtlich.
WEIHNACHTLICH = re.compile(
    r"weihnacht|christkind|advent|nikolaus|krippe|glühwein|lebkuchen|christbaum|"
    r"krampus|\bstern(e|en)?\b|rorate|plätzchen|bescherung|heilig(er|e) abend", re.I)
WEIHNACHT_MAX = 1


def ist_weihnachtlich(th: dict) -> bool:
    return bool(WEIHNACHTLICH.search(f"{th.get('titel', '')} {th.get('worum', '')}"))


TIPP_AB = "2026-12-18"       # ab diesem Vorschlagstag gilt die Tipp-Quote
TIPP_FENSTER = (2, 21)       # Tage nach dem Vorschlagstag


def tipp_min(anzahl: int) -> int:
    """5 Themen -> 3 Tipps, 4 -> 2, 3 -> 1, 2 -> 1, 1 -> 0."""
    return anzahl * 3 // 5


def _datum(s) -> "datetime | None":
    try:
        return datetime.strptime(str(s), "%Y-%m-%d")
    except ValueError:
        return None


def tipp_fehler(i: int, th: dict, tag: datetime) -> list[str]:
    tp = th.get("tipp")
    if not isinstance(tp, dict):
        return [f"Thema {i}: tipp muss {{\"datum\": \"JJJJ-MM-TT\", \"bis\": ...}} sein"]
    von = _datum(tp.get("datum"))
    bis = _datum(tp["bis"]) if tp.get("bis") else von
    if not von or not bis or bis < von:
        return [f"Thema {i}: tipp.datum/tipp.bis als JJJJ-MM-TT (bis nicht vor datum)"]
    a, b = tag + timedelta(days=TIPP_FENSTER[0]), tag + timedelta(days=TIPP_FENSTER[1])
    if von > b or bis < a:
        return [f"Thema {i}: Tipp-Termin {tp.get('datum')}{' bis ' + tp['bis'] if tp.get('bis') else ''} "
                f"liegt nicht {TIPP_FENSTER[0]} bis {TIPP_FENSTER[1]} Tage nach dem Vorschlagstag"]
    return []


GROSSSTAEDTE = {"münchen", "nürnberg", "augsburg", "regensburg", "würzburg", "ingolstadt",
                "fürth", "erlangen", "bayreuth"}


def pruefen(t: dict) -> list[str]:
    fehler = []
    if not t.get("id") or not E.ID_RE.match(t["id"]):
        fehler.append("id muss 'JJJJ-MM-TT-themen' o. ae. sein")
    liste = t.get("themen")
    if not isinstance(liste, list) or not 1 <= len(liste) <= MAX_THEMEN:
        fehler.append(f"themen: ein bis {MAX_THEMEN} Eintraege")
        return fehler
    for i, th in enumerate(liste, 1):
        if not (th.get("titel") or "").strip():
            fehler.append(f"Thema {i}: titel fehlt")
        if not (th.get("worum") or "").strip():
            fehler.append(f"Thema {i}: worum fehlt")
        q = th.get("quelle") or {}
        u = urlparse(q.get("url") or "")
        if not q.get("name") or u.scheme not in ("http", "https"):
            fehler.append(f"Thema {i}: quelle braucht name und http(s)-url")
        host = u.netloc.lower().split(":")[0]
        if any(host == d or host.endswith("." + d) for d in E.AUSLOESER_DOMAINS):
            fehler.append(f"Thema {i}: {host} ist nur Ausloeser, nie Quelle")
        if th.get("region") not in REGIONEN:
            fehler.append(f"Thema {i}: region muss einer von {', '.join(REGIONEN)} sein")
        if not (th.get("ort") or "").strip():
            fehler.append(f"Thema {i}: ort fehlt (Gemeinde/Stadt, bei landesweiten Themen 'Bayern')")
    if fehler:
        return fehler
    weihnacht = [th["titel"] for th in liste if ist_weihnachtlich(th)]
    if len(weihnacht) > WEIHNACHT_MAX:
        fehler.append(f"Abwechslung: hoechstens {WEIHNACHT_MAX} Weihnachts-/Adventsthema pro Vorschlag ("
                      + "; ".join(weihnacht) + ")")
    bezirke = {th["region"] for th in liste if th["region"] != "bayern"}
    min_bezirke = 3 if len(liste) >= 5 else 2 if len(liste) >= 3 else 1
    if len(bezirke) < min_bezirke and len(liste) >= 3:
        fehler.append(f"Streuung: {len(liste)} Themen brauchen mindestens {min_bezirke} Regierungsbezirke")
    tag_s = t["id"][:10]
    tag = _datum(tag_s)
    tipps = [(i, th) for i, th in enumerate(liste, 1) if th.get("tipp") is not None]
    for i, th in tipps:
        if tag:
            fehler += tipp_fehler(i, th, tag)
    if tag and tag_s >= TIPP_AB and len(tipps) < tipp_min(len(liste)):
        fehler.append(f"Veranstaltungstipps: {len(liste)} Themen brauchen mindestens "
                      f"{tipp_min(len(liste))} mit Feld 'tipp' (Termin in {TIPP_FENSTER[0]} bis "
                      f"{TIPP_FENSTER[1]} Tagen), es sind {len(tipps)}")
    gross = [th for th in liste if th["ort"].strip().lower() in GROSSSTAEDTE]
    max_gross = 1 if len(liste) <= 3 else 2
    if len(liste) >= 3 and len(gross) > max_gross:
        fehler.append(f"Streuung: hoechstens {max_gross} Thema/Themen aus einer Grossstadt ("
                      + ", ".join(th["ort"] for th in gross) + ")")
    return fehler


def anfordern(st) -> str:
    """/themen im Telegram-Chat: zusaetzlichen Themenlauf anfordern."""
    offen = [a for a in st.daten.setdefault("anforderungen", [])
             if a.get("status") == "offen" and a.get("art") == "themenlauf"]
    if offen:
        return (f"⏳ Ist schon angefordert – die Vorschläge kommen mit der nächsten Runde "
                f"({naechste_runde()}).")
    st.daten["anforderungen"].append({"art": "themenlauf", "zeit": jetzt(), "status": "offen"})
    return (f"👍 Angefordert. Zusätzliche Themenvorschläge kommen mit der nächsten Runde "
            f"({naechste_runde()}).\n"
            f"Die regulären Vorschläge kommen {ZEITPLAN}, der nächste {naechster_themenlauf()}.")


def importieren(st, kandidaten, tg, chat_id, veraltet) -> int:
    neu = 0
    for herkunft, pfad, t in kandidaten:
        tid = t.get("id") or pfad
        if tid in st.themen:
            # Zwei Laeufe am Tag: hat ein Lauf die Tagesdatei mit gleicher id neu beschrieben
            # statt -2 anzulegen, gelten neue Themen trotzdem als neuer Vorschlag.
            if t.get("_kaputt") or any(x.get("themen") == t.get("themen") for x in st.themen.values()):
                continue
            k = 2
            while f"{tid}-{k}" in st.themen:
                k += 1
            tid = f"{tid}-{k}"
        if t.get("_kaputt"):
            fehler = ["Datei ist kein gueltiges JSON"]
        else:
            fehler = pruefen(t)
        if not fehler and veraltet(tid):
            st.themen[tid] = {"status": "veraltet", "importiert": jetzt()}
            continue
        st.themen[tid] = {"status": "neu" if not fehler else "ungueltig", "key": schluessel(tid),
                          "herkunft": f"{herkunft}:{pfad}", "importiert": jetzt(),
                          "themen": t.get("themen", []), "fehler": fehler}
        if not fehler:
            for a in st.daten.get("anforderungen", []):
                if a.get("status") == "offen" and a.get("art") == "themenlauf":
                    a.update(status="erledigt", themen=tid)
        if fehler:
            if tg and chat_id:
                tg.text(chat_id, f"⚠️ Themenvorschlag abgelehnt (Regelpruefung): {tid}\n\n"
                        + "\n".join(f"• {f}" for f in fehler))
        else:
            neu += 1
    return neu


def ersetzen(st, tg, chat_id, neuer_tid: str) -> int:
    """Neuer Vorschlag ersetzt aeltere unbeantwortete (Betreiberentscheidung 17.11.2026):
    deren Knoepfe verschwinden, ihre Themen duerfen in spaeteren Laeufen wieder auftauchen."""
    n = 0
    for tid, t in st.themen.items():
        if tid != neuer_tid and t.get("status") == "gesendet":
            t.update(status="ersetzt", entschieden=jetzt(), ersetzt_durch=neuer_tid)
            if t.get("tg_msg"):
                tg.knoepfe_weg(chat_id, t["tg_msg"])
            n += 1
    return n


def senden(st, tg, chat_id) -> int:
    n = 0
    for tid, t in st.themen.items():
        if t.get("status") != "neu":
            continue
        ersetzen(st, tg, chat_id, tid)
        zeilen = [f"🗂️ Themen für den nächsten Post ({tid[8:10]}.{tid[5:7]}.)",
                  "Wähl eins aus – dann schreib ich den Entwurf und schick ihn dir zum Freigeben."]
        for i, th in enumerate(t["themen"]):
            ernst = " (ernste Meldung)" if th.get("ernst") else ""
            wo = f"📍 {th['ort']} · {REGION_NAME.get(th.get('region'), '')}\n" if th.get("ort") else ""
            tp = th.get("tipp") if isinstance(th.get("tipp"), dict) else None
            if tp:
                von, bis = _datum(tp.get("datum")), _datum(tp.get("bis") or "")
                wann = von.strftime("%d.%m.") if von else str(tp.get("datum"))
                if bis and von and bis > von:
                    wann += bis.strftime("–%d.%m.")
                wo += f"🎟️ Tipp · {wann}\n"
            zeilen.append(f"{NUMMERN[i]} {th['titel']}{ernst}\n{wo}{th['worum']}\n"
                          f"Quelle: {th['quelle']['name']}, {th['quelle']['url']}")
        knoepfe = [[{"text": NUMMERN[i], "callback_data": f"t:{t['key']}:{i + 1}"}
                    for i in range(len(t["themen"]))],
                   [{"text": "❌ Keins davon", "callback_data": f"t:{t['key']}:0"}]]
        msg = tg.text(chat_id, "\n\n".join(zeilen), knoepfe)
        t.update(status="gesendet", gesendet=jetzt(), tg_msg=msg["message_id"])
        n += 1
    return n


def knopf(st, tg, chat_id, cq, key_nr: str) -> int:
    key, _, nr = key_nr.partition(":")
    msg_id = cq.get("message", {}).get("message_id")
    tid = next((i for i, t in st.themen.items() if t.get("key") == key), None)
    if not tid:
        print(f"  -> Themenvorschlag unbekannt", flush=True)
        tg.callback_antwort(cq["id"], "Themenvorschlag unbekannt.")
        return 0
    t = st.themen[tid]
    if t.get("status") != "gesendet":
        print(f"  -> {tid} schon entschieden ({t.get('status')})", flush=True)
        tg.callback_antwort(cq["id"], "Durch neuere Vorschläge ersetzt." if t.get("status") == "ersetzt"
                            else f"Schon entschieden: {t.get('status')}")
        tg.knoepfe_weg(chat_id, msg_id)
        return 0
    try:
        n = int(nr)
    except ValueError:
        return 0
    tg.knoepfe_weg(chat_id, msg_id)
    if n == 0:
        t.update(status="verworfen", entschieden=jetzt())
        tg.callback_antwort(cq["id"], "Keins – verworfen.")
        tg.text(chat_id, f"❌ Keins davon. Die nächsten Vorschläge kommen {naechster_themenlauf()} "
                "(oder sofort mit /themen).",
                antwort_auf=msg_id)
        return 1
    if not 1 <= n <= len(t["themen"]):
        return 0
    print(f"  -> {tid}: Thema {n} gewaehlt", flush=True)
    t.update(status="gewaehlt", gewaehlt=n, entschieden=jetzt())
    tg.callback_antwort(cq["id"], f"Thema {n} gewählt.")
    tg.text(chat_id, f"👍 Thema {n} gewählt: {t['themen'][n - 1]['titel']}\n"
            f"Den Entwurf schreib ich in der nächsten Runde ({naechste_runde()}), "
            "kurz danach kommt er zum Freigeben.", antwort_auf=msg_id)
    return 1


def entwurf_verknuepfen(st, entwurf: dict, pid: str):
    """Ein Entwurf mit "thema_ref": "<themen-id>#<nr>" erledigt das gewaehlte Thema."""
    ref = entwurf.get("thema_ref") or ""
    tid, _, _ = ref.partition("#")
    t = st.themen.get(tid)
    if t and t.get("status") == "gewaehlt":
        t.update(status="erledigt", entwurf=pid)


def offen(st, veraltet, erledigt=frozenset()) -> list[dict]:
    """Was Claude jetzt tun muss: angeforderte Themenlaeufe (/themen) und
    gewaehlte Themen, zu denen noch kein Entwurf existiert.

    erledigt: thema_ref/hinweis_ref-Werte, zu denen im Arbeitsbranch schon ein
    Entwurf oder eine Rueckmeldung liegt (auch wenn der Automat sie noch nicht
    abgeholt hat) – verhindert doppelte Arbeit."""
    anf = [a for a in st.daten.get("anforderungen", []) if a.get("status") == "offen"]
    aus = [{"art": "themenlauf", "angefordert": a["zeit"]}
           for a in anf if a.get("art") == "themenlauf"][:1]
    for a in anf:
        if a.get("art") == "hinweis" and a["id"] not in erledigt:
            h = {"art": "hinweis", "hinweis_ref": a["id"], "text": a["text"], "angefordert": a["zeit"]}
            if a.get("bild"):
                h["eigenes_foto"] = str(st.ordner / a["bild"])
                h["bild_feld"] = f"eigen:{a['id']}"
            aus.append(h)
    for tid, t in st.themen.items():
        if t.get("status") == "gewaehlt" and not veraltet(tid):
            n = t["gewaehlt"]
            if f"{tid}#{n}" in erledigt:
                continue
            aus.append({"art": "entwurf", "thema_ref": f"{tid}#{n}", **t["themen"][n - 1]})
    return aus
