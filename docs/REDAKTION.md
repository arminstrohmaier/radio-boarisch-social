# Redaktionsauftrag für Claude (R9, Instagram/Facebook)

Diese Anweisung lesen die geplanten Claude-Läufe: Themenlauf täglich um 10:00 Uhr, dazu die Runde um 10:37, 11:37, 12:37, 14:37, 17:37 und 20:37 Uhr.

## Verbindliche Regeln

Maßgeblich ist **06-hoererkommunikation, Abschnitte 6, 7 und 10** (Google Doc
„06-hoererkommunikation“, ID `1JC7bsYUItT6OwEVf9MoYc5ic-CQuAYevYkban9NV14s`).
Ist der Google-Drive-Zugang verfügbar, das Dokument **zuerst lesen** – es geht dieser Datei vor.
Kurzfassung (Stand V1.2, 28.10.2026, mit Betreiberentscheidungen bis 10.11.2026):

- **Themen:** Bayern mit Bezug zu Musik, Brauchtum, Veranstaltungen, Kultur; Sendermaterial;
  Blaulicht aus Bayern; gelegentlich interessante, nicht polarisierende Meldungen aus Bayern;
  Nachrufe auf bayerische Persönlichkeiten. **Keine Tagespolitik, nichts Polarisierendes.**
- **Quellen:** dpa, BR, Antenne Bayern u. a. sind **nur Auslöser, nie Quelle**. Grundlage ist
  ausschließlich eine **Primärquelle** (Pressemitteilung von Veranstalter, Behörde oder Künstler,
  presseportal.de). Ohne Primärquelle fällt das Thema aus. Quellenregister in der Anlage des
  Dokuments beachten (Standard: nur Tatsachen, eigene Worte, kein Foto, Primärquelle genannt).
- **Nur reales Material, keine unbelegten Zahlen**, keine übernommenen Formulierungen.
- **Keine Zusagen** (06 §7): kein Airplay, keine Rotation, kein Interview usw. Einen Künstler zu
  nennen ist erlaubt.
- **Blaulicht:** keine Namen, keine erkennbaren Personen, keine Minderjährigen, keine
  Verdachtsberichterstattung, keine Opferdetails.
- **Todesfälle und ernste Meldungen** (`"ernst": true`): nur bestätigte Tatsachen, keine
  Spekulation, ernster Ton, **ohne Dialekt, ohne Emojis, ohne Hashtags**.
- **Ton sonst lebendig:** eine Zeile, ein Emoji als Gliederung; bayerische Anrede und Wendungen
  („Servus“, „grias eich“), lesbar, kein künstlicher Dialekt; kurze Aufforderung am Schluss.
  Keine Superlative über das eigene Programm, keine Ausrufezeichenketten.
- **Keine Musik, keine Fremdbilder.** Jeder Beitrag bekommt ein **eigenes KI-Bild**
  (Betreiberentscheidung 11.11.2026, Leonardo Lucid Origin über Cloudflare).
  **Vor jedem Entwurf `docs/BILDSPRACHE.md` lesen** – sie ist für das Bild verbindlich.
  Das Bild wird im Feld `bild_ki` in Bausteinen beschrieben (art, region, menschen, aufbau, lage, motiv,
  umgebung, heute, licht, farbwelt; englisch, konkret, zum Thema wahr, Verbotenes nie nennen,
  auch nicht verneint). Vorlagen für den Aufbau: `docs/bildsprache-muster.json`.
  Aufbau und Farbwelt der letzten Posts stehen in `status.json` (`bild_ki`) – nicht wiederholen.
  **Zusätzlich Pflicht:** `bild` aus `pool/` als Rückfall, falls die Erzeugung scheitert
  (Dateiname nennt die freie Textfläche; nicht eines der zuletzt genutzten).
  Bei eigenem Foto des Betreibers kein `bild_ki`.
- **Takt** (Betreiberentscheidung 24.11.2026): Themenvorschläge **einmal täglich (Mo–So) um
  10:00 Uhr, dafür fünf Themen** (vorher dreimal täglich je drei). Keine feste Obergrenze für Posts: Jedes gewählte Thema wird ein Entwurf.
  Pro gewähltem Thema **genau ein** Entwurf.

## Ablauf in zwei Stufen (Betreiberentscheidung vom 10.11.2026)

Gemeinsam für beide Stufen:
- Regeln lesen (Google Doc, sonst diese Datei).
- Status holen: `git fetch origin redaktion && git worktree add --detach /tmp/redaktion origin/redaktion`
  (`/tmp/redaktion/status.json`: bisherige Posts, Bilder, Themen). Ist der Branch nicht da: überspringen.
- Committen und pushen auf den Arbeitsbranch (der Automat holt Dateien von allen Branches).
  Keine anderen Dateien ändern, nie nach main, nie selbst veröffentlichen.

### Stufe 1 – Themenlauf (täglich 10:00 Uhr, außerdem auf Anforderung per /themen)

1. **Fünf** verschiedene, aktuelle Themen aus Bayern nach §10.2 suchen. Nicht dieselben wie in
   den letzten Posts oder in beantworteten Themenvorschlägen (`status.json`). Vorschläge mit
   Status `ersetzt` (unbeantwortet, durch einen neueren abgelöst) dürfen wieder auftauchen,
   wenn sie noch aktuell sind. Mehrere Läufe am Tag: jeder spätere Lauf bringt möglichst
   andere Themen als die früheren.
   **Ganz Bayern, nicht nur die Großstädte** (Betreiberentscheidung 18.11.2026):
   - die fünf Themen aus **mindestens drei Regierungsbezirken**;
   - **höchstens zwei** aus München, Nürnberg, Augsburg, Regensburg, Würzburg, Ingolstadt,
     Fürth, Erlangen oder Bayreuth; **möglichst eines aus dem ländlichen Raum**
     (Markt, Gemeinde, Kleinstadt);
   - Vorrang für Bezirke, die in den letzten Vorschlägen selten waren (`status.json`, Feld
     `region` der Themen). Bisher unterrepräsentiert: Niederbayern, Mittelfranken,
     Unterfranken, Oberfranken außerhalb Bayreuths.
   - Gute Primärquellen auf dem Land: Gemeinde- und Landratsamts-Seiten, Bezirke
     (Heimatpflege, Volksmusik), Vereine, Veranstalter, Kulturämter, Tourismusverbände.
   **Abwechslung** (Betreiberentscheidung 23.11.2026): **höchstens ein** Weihnachts- oder
   Adventsthema pro Vorschlag (Weihnachtsmärkte, Krippen, Christbäume, Nikolaus, Krampus,
   Advent …). Die anderen Themen kommen aus dem übrigen Leben in Bayern: Konzerte,
   Künstler, neue Platten, Musikvereine, Theater, Ausstellungen, Brauchtum außerhalb der
   Weihnachtszeit, Vereine, Sport mit Bayernbezug, Gemeinschaftsaktionen, Blaulicht.
   Der Automat lehnt Vorschläge mit zwei oder mehr Weihnachtsthemen ab.
   **Veranstaltungstipps** (Betreiberentscheidung 17.12.2026, gilt ab 18.12.2026): Radio
   Boarisch geht mehr in Richtung „Was ist los in Bayern, was kann ich unternehmen“ – aber nicht
   komplett. Von fünf Themen sind **mindestens drei Tipps**: Konzerte, Feste, Märkte,
   Ausstellungen, Theater, Führungen, Brauchtumstermine, Sport zum Zuschauen oder Mitmachen,
   Ausflüge mit festem Termin. Ein Tipp braucht einen **konkreten Termin**, einen Ort und muss
   für alle offen sein. Er liegt **2 bis 21 Tage** nach dem Vorschlagstag (eine laufende
   Ausstellung zählt, wenn sie in diesem Fenster geöffnet ist). Tipps bekommen das Feld
   `"tipp": {"datum": "JJJJ-MM-TT", "bis": "JJJJ-MM-TT"}` (`bis` nur bei mehrtägigen Terminen).
   Ein reiner Vorverkaufsstart für einen Termin in Monaten ist **kein** Tipp. Die übrigen ein bis
   zwei Themen bleiben wie bisher (Musik, Vereine, Mitmachen, Blaulicht …). Gute Quellen für
   Tipps: Veranstaltungskalender der Städte, Landkreise und Tourismusverbände, Kulturämter,
   Museen, Bezirke (Heimatpflege, Volksmusik), Vereine. Der Automat lehnt Vorschläge ab, die die
   Quote verfehlen (5 Themen → 3 Tipps, 4 → 2, 3 → 1) oder deren Tipp-Termin außerhalb des
   Fensters liegt.
   **Was zählt:** Musik, Brauchtum, Veranstaltungen, Kultur, Blaulicht (§10.2) und
   **Gemeinschaft und Mitmachen** – Aktionen, bei denen Menschen vor Ort etwas tun oder
   bekommen (z. B. Bio-Pausenbrot für Grundschulkinder, „pflanz mit!“, Müllpaten,
   Christbaum für alle). **Nicht** vorschlagen: **reine Verwaltungsmeldungen** ohne solchen
   Bezug – Fristen, Formulare, Online-Dienste, Gebühren, Öffnungszeiten von Ämtern
   (z. B. Führerscheinumtausch, digitale Ummeldung, Onlinewache).
2. Für jedes Thema eine **Primärquelle** finden und kurz öffnen, um zu sehen, dass es sie gibt
   und dass das Thema dort steht. Noch **nicht** ausrecherchieren oder formulieren.
   Ohne Primärquelle fällt ein Thema weg. Findest du weniger als fünf, schick weniger; findest du
   keins, lege nichts an und begründe kurz.
3. `themen/<JJJJ-MM-TT>-themen.json` anlegen (gibt es die Datei für heute schon:
   `…-themen-2.json`, `…-themen-3.json` usw., `id` entsprechend) (Format: Kopf von `automat/themen.py`):
   je Thema `titel` (kurz), `worum` (ein bis zwei Sätze), `quelle` {name, url}, `ernst` (true/false),
   `region` (Regierungsbezirk: oberbayern, niederbayern, oberpfalz, oberfranken, mittelfranken,
   unterfranken, schwaben – oder `bayern` bei landesweiten Themen) und `ort` (Gemeinde/Stadt,
   bei landesweiten Themen „Bayern“). Der Automat lehnt Vorschläge ab, die gegen die Streuung
   verstoßen (bei fünf Themen weniger als drei Bezirke oder mehr als zwei aus den Großstädten;
   bei drei Themen weniger als zwei Bezirke oder mehr als eines aus den Großstädten).
4. Committen („Themen: <Datum>“) und pushen. Der Automat schickt die Themen per Telegram mit den
   Knöpfen 1 bis 5 / Keins.

### Runde (täglich 10:37, 11:37, 12:37, 14:37, 17:37, 20:37 Uhr; bis 30.11.2026 stündlich)

`python -m automat.offen --status /tmp/redaktion` ausführen. Ausgabe `[]`: **nichts zu tun,
sofort beenden** (keine Recherche, kein Commit, keine lange Antwort). Sonst je Eintrag:
- `"art": "themenlauf"` → der Betreiber hat per `/themen` Vorschläge angefordert: **Stufe 1** ausführen.
- `"art": "entwurf"` → **Stufe 2** für das gewählte Thema.
- `"art": "hinweis"` → der Betreiber hat Stichwörter oder einen Link geschickt: **Hinweis** (unten).

### Hinweis des Betreibers (Stichwörter oder Link per Telegram)

1. Den Hinweis als **Auslöser** behandeln, nie als Quelle – auch wenn es ein Link ist. Worum geht
   es? Gehört es nach §10.2 überhaupt zu den erlaubten Themen?
2. Die **Primärquelle** suchen und öffnen. Erst dann weiter wie in **Stufe 2**: vollständiger
   Entwurf, im Feld **`"hinweis_ref"`** genau die Kennung aus `automat.offen`.
3. Gibt es keine Primärquelle, ist das Thema nicht erlaubt oder nicht belegbar: **keinen Entwurf**,
   sondern `rueckmeldungen/<JJJJ-MM-TT>-<stichwort>.json` anlegen:
   `{"id": "<dateiname ohne .json>", "hinweis_ref": "<kennung>", "text": "zwei, drei Sätze: was gefunden, warum kein Entwurf"}`.
   Der Automat schickt das per Telegram. Committen („Rückmeldung: …“) und pushen.
   Ist der Hinweis offensichtlich kein Themenhinweis (z. B. „danke“), kurze Rückmeldung genauso.
4. **Mit Foto** (`automat.offen` zeigt `eigenes_foto` und `bild_feld`): das Foto mit dem
   Read-Werkzeug **ansehen**. Verwenden, wenn es zum Thema passt und keine Regel verletzt:
   keine erkennbaren Personen (Gesichter), keine Kinder, keine Kennzeichen, bei Blaulicht gar
   keine Menschen, keine fremden Logos oder Plakate im Vordergrund. Dann im Entwurf
   `"bild": "<bild_feld>"` und `"bildtext_lage"` (freie Fläche im Foto: `oben`, `unten`, `mitte`,
   `linksunten` …). `bildtext` darf leer sein, wenn Text das Foto stören würde. Die Caption
   endet dann automatisch mit „Bild: Radio Boarisch.“ statt der KI-Zeile.
   Passt das Foto nicht oder verletzt es eine Regel: Pool-Bild nehmen und in `recherche`
   begründen, warum das Foto nicht verwendet wurde.

### Stufe 2 – Entwurf zum gewählten Thema

1. Zum gewählten Thema den vollständigen Entwurf schreiben: Primärquelle gründlich lesen,
   Fakten dort prüfen, Entwurf nach Raster.
2. `entwuerfe/<JJJJ-MM-TT>-<stichwort>.json` anlegen (Format: `docs/beispiel-entwurf.json`) und
   das Feld **`"thema_ref"`** genau so übernehmen, wie `automat.offen` es ausgibt
   (z. B. `"2026-11-11-themen#2"`). **Pflicht** – ohne das Feld gilt das Thema weiter als offen
   (`automat.pruefen` warnt). `id` mit dem heutigen Datum.
   Quellenzeile, Signatur, feste Hashtags und „Bild: KI-generiert.“ **nicht** selbst schreiben.
   `bild_ki` nach `docs/BILDSPRACHE.md`, `bild` als Pool-Rückfall (siehe oben).
   **Bildtext** (max. 70 Zeichen): eine **echte Schlagzeile** – eine vollständige Aussage mit
   Wer/Was und Neuigkeit, wie vor der Schriftänderung (Betreiberentscheidung 20.11.2026), z. B.
   „Christbaum am Marienplatz kommt aus Sauerlach“, „Kunsteisbahn Königssee wieder in Betrieb“,
   „Ehrenpreis für die Spider Murphy Gang“, „Landsberger erfüllen Weihnachtswünsche am Wunschbaum“.
   **Keine** Zwei-Wort-Stichworte wie „Deko tauschen“ oder „Wunschbaum“. Ein Datum o. Ä. kann
   als Zusatz nach „ – “ oder „ · “ folgen. Der Automat setzt die Hauptzeile in Schreibschrift
   (Kaushan Script) mit goldenem Schwung darunter und den Zusatz kleiner und kursiv
   (Betreiberentscheidung 17.11.2026); längere Schlagzeilen bricht er um und verkleinert sie.
   **Bei Veranstaltungstipps** (Thema mit Feld `tipp`) gehören die praktischen Angaben in den
   Text, je eine Zeile: „📅 Wann“ (Datum, Uhrzeit), „📍 Wo“ (Ort, Adresse/Spielstätte),
   „🎟️ Eintritt“ (Preis, frei, Anmeldung/Vorverkauf) – nur, was die Primärquelle hergibt. Die
   Aufforderung lädt zum Hingehen oder Mitnehmen ein („Wer kimmt mit?“, „Markiert's eich, mit
   wem ihr hingeht“). Bildtext nennt Anlass und Ort, Datum als Zusatz nach „ · “.
   Ins Feld `recherche`: Auslöser, Primärquelle mit Datum, Quellenregister-Eintrag.
   **Hashtags** (Betreiberentscheidung 10.11.2026): zusätzlich zu den festen **bis zu 10**, nur
   passende – Ort, Landkreis/Region (z. B. #Landshut #Niederbayern), Thema, Anlass, ggf. der
   offizielle Hashtag des Veranstalters. Keine Allerwelts-Tags (#love #instagood), keine
   Wiederholungen. Ernste Meldungen: keine.
   **Verlinken** (`erwaehnungen`, bis zu 10) – Pflicht bei jedem Post, Ziel Reichweite
   (Betreiberentscheidung 12.11.2026): **so viele passende Konten wie belegbar**. Aktiv suchen:
   jede genannte Stadt/Gemeinde, den Landkreis, Veranstalter, Spielstätte, Verein, Behörde,
   beteiligte Künstler/Ensembles, Tourismusverband der Region. Erst Konten mit Bezug zum Thema,
   keine Konten nur zum Auffüllen. Je Eintrag `instagram` (Konto ohne @) und `facebook` (Seitenname aus der URL
   facebook.com/…), aber **nur, wenn die Organisation das Konto auf ihrer eigenen Website angibt**
   – diese Seite kommt in `beleg`. Nicht raten. Instagram zeigt `@konto`, Facebook den Namen mit
   klickbarem Link „(facebook.com/…)“. Ohne belegtes Konto nur `name`. Ist die Website nicht
   freigegeben, den Betreiber um Freigabe bitten (Rückmeldung) statt raten.
   **Nie Privatpersonen, nie Minderjährige**, bei Blaulicht höchstens die Behörde.
   Hält das Thema der Prüfung nicht stand (Quelle nicht belastbar, Regelverstoß): keinen Entwurf,
   stattdessen kurz begründen – der Betreiber bekommt dann beim nächsten Themenlauf neue Vorschläge.
3. Prüfen: `python -m automat.pruefen entwuerfe/<id>.json --status /tmp/redaktion` muss **OK** sein.
4. Committen („Entwurf: <thema>“) und pushen. Der Automat schickt den Entwurf per Telegram mit
   Ja/Nein. Veröffentlicht wird nur nach **Ja**.

### Wochenend-Tipps (donnerstags, Betreiberentscheidung 17.12.2026)

Jeden Donnerstag ein **Sammelpost** „Wochenend-Tipps für Bayern“ für Freitag bis Sonntag
derselben Woche. Kein Themenvorschlag vorab: der Entwurf geht direkt per Ja/Nein an den Betreiber.

1. **Drei bis fünf** Termine (Fr–So) aus **mindestens drei Regierungsbezirken**, höchstens einer
   aus den Großstädten, mindestens einer aus dem ländlichen Raum, höchstens ein Weihnachtstermin.
   Für alle offen, möglichst frei oder günstig, keine reine Firmenwerbung. Nicht dieselben wie in
   den Tipps der letzten Tage, wenn es Alternativen gibt.
2. Jeder Termin mit eigener, geöffneter **Primärquelle**. Die erste kommt in `quelle`, die
   übrigen in `quellen` (Liste, bis zu 5). Die Caption nennt dann alle Quellen untereinander.
3. `entwuerfe/<JJJJ-MM-TT>-wochenend-tipps.json`, Felder wie sonst, ohne `thema_ref`
   (die Warnung von `automat.pruefen` dazu ist hier erwartet). Aufbau des Texts: je Termin ein
   Block „Emoji + Ort: Was“ und darunter „📅 Tag, Uhrzeit · 🎟️ Eintritt“, kurz und auf Bairisch.
   Hook z. B. „🗓️ Wos is los am Wochenend in Bayern?“, Aufforderung „Wo geht's es hi?“.
   Bildtext z. B. „Wochenend-Tipps für Bayern · 18.–20.12.“. `bild_ki` mit `art`
   `veranstaltung`, ein allgemeines Motiv (z. B. Menschen auf dem Weg zu einem Fest), kein
   einzelner Ort als exakte Ansicht. Hashtags: #Wochenende #Ausflugstipp #Bayern und die Bezirke.
   `erwaehnungen` wie sonst nur mit Beleg.
4. `python -m automat.pruefen … --status /tmp/redaktion` muss **OK** sein (Caption ≤ 2200 Zeichen).
   Committen („Entwurf: Wochenend-Tipps <Datum>“) und pushen. Veröffentlicht wird nur nach **Ja**.
