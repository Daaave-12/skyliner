# Skyliner-Webseite

Scroll-Seite zum Meisterstück. Beim Scrollen fährt die Kamera die 13 Punkte der Blender-Kamerafahrt ab (vom geschlossenen Turm über das Öffnen bis zu den drei Laden, am Schluss zurück zur offenen Frontansicht), zu jedem Punkt blendet ein Text ein. Darunter folgen die Mechanik (Draufsicht mit Regler: die Türen öffnen sich, Hebel und Schlitten bewegen sich mit), die technischen Daten und die Entstehung (1:10-Modell).

## Dateien

| Datei | Inhalt |
| --- | --- |
| `index.html` | Seite mit allen Texten. Die Texte stehen in den `<article class="cap">`-Blöcken und lassen sich direkt ändern. |
| `style.css` | Gestaltung |
| `main.js` | Scroll-Logik der Kamerafahrt, Ladebalken, Mechanik-Regler |
| `frames/d/` | Kamerafahrt, 481 Bilder für Desktop (1440 × 1800) |
| `frames/m/` | dieselbe Fahrt fürs Handy (900 × 1125) |
| `frames/s/` | 13 scharfe 4K-Standbilder (2160 × 2700), je eins pro Kamerapunkt |
| `frames/sm/` | dieselben 13 Standbilder fürs Handy (1350 × 1688) |
| `frames/mech/` | 44 Draufsichten der Mechanik (1158 × 600, transparent, auf den Inhalt zugeschnitten), Türwinkel 0° bis 129° in 3°-Schritten, dazu `values.json` mit Tür-, Hebelwinkel und Schlittenweg je Bild |
| `favicon.svg`, `img/apple-touch-icon.png`, `img/og.jpg` | Symbol im Browser-Tab, auf dem Handy-Homescreen und Vorschaubild beim Teilen |
| `img/` | Modellfotos für die Entstehung |
| `qr_derskyliner.png` / `.svg` | QR-Code auf `https://derskyliner.at` |
| `qr_skyliner.png` / `.svg` | alter QR-Code auf `https://daaave-12.github.io/skyliner/`, leitet automatisch auf derskyliner.at weiter |
| `CNAME` | eigene Domain für GitHub Pages |
| `fonts/` | Schriften Cormorant Garamond und Jost (aus Fontsource, SIL Open Font License), lokal statt von Google Fonts |
| `vendor/lenis.min.js` | Lenis 1.1.13 für weiches Scrollen (MIT-Lizenz), lokal statt von unpkg |

## Auf GitHub Pages stellen

1. Auf github.com ein neues, öffentliches Repository mit dem Namen `skyliner` anlegen.
2. Den Inhalt dieses Ordners hochladen (Add file → Upload files, alles hineinziehen, Commit).
3. Settings → Pages → Source: „Deploy from a branch“, Branch `main`, Ordner `/ (root)`, Save.
4. Nach ein bis zwei Minuten ist die Seite unter `https://daaave-12.github.io/skyliner/` erreichbar.

Der QR-Code zeigt genau auf diese Adresse. Heißt das Repository anders, muss der QR-Code neu erzeugt werden.

## Sonstiges

- Die Seite lädt nichts von fremden Servern (Schriften und Scroll-Skript liegen im Repository), es werden also keine Daten an Google oder andere Dienste übertragen.
- Die Fotos der Entstehung lassen sich anklicken und groß ansehen (Pfeiltasten, Wischen, Esc).
- Die Fußzeile enthält den QR-Code auf derskyliner.at und einen Teilen-Knopf (am Handy das Teilen-Menü, am Computer „Link kopieren“).

## Kamerafahrt

Die Fahrt stammt aus `Skyliner_Webseite_v3_002.blend` (Fusion-Modell Skyliner v90 mit der Synchronmechanik v8) und wurde in 4K (2160 × 2700) ohne Motion Blur gerendert, die Originale liegen auf dem PC im Ordner `frames4k_v3`. Die Szene baut das Skript `_claude_v3/build_v3.py` aus dem FBX-Export und der alten Szene (Licht, Kamera, Requisiten) neu auf. Die 13 Kamerapunkte (Frame 1, 121, 241 … 1441):

0 Start von rechts auf 1,85 m · 1 linke Seite · 2 Material · 3 Griff · 4 Sockel · 5 Öffnen (Türen schwingen bis 129° auf, die Synchronmechanik unter dem Deckel bewegt sich mit, Innenlicht geht an) · 6 Innenraum · 7 Andenken · 8 Wein (Drehteller dreht 72°) · 9 Lade 1 Bar · 10 Lade 2 Humidor · 11 Lade 3 Gläser · 12 Schluss frontal

Hinweis Stand 25.12.: Im Modell sind Drehteller, Motor, Flaschen- und Glashalter entfallen. Die aktuelle Fahrt zeigt an Punkt 8 noch den Drehteller; sie wird neu gerendert, sobald der neue Flaschenhalter feststeht. Text und technische Daten sind bereits angepasst.

Die Laden öffnen jeweils einzeln um 30 cm, ihr LED-Licht geht dabei an und beim Schließen wieder aus.

An jedem Punkt ersetzt die Seite genau dieses eine Bild durch das 4K-Standbild aus `frames/s/`, ohne Überblendung. Dazwischen laufen die verkleinerten Bilder aus `frames/d` (Computer) bzw. `frames/m` (Handy).

Neu rendern: Frames 1 bis 1441, Frame Step 3, WebP. Desktop- und Handy-Bilder sind die 4K-Bilder verkleinert, die Standbilder sind die 4K-Bilder der Frames 1 + 120 × Punkt.

## Eigene Domain derskyliner.at

Die Domain liegt bei hosttech. DNS: vier A-Einträge für `derskyliner.at` auf 185.199.108.153, .109.153, .110.153, .111.153 und ein CNAME `www` auf `daaave-12.github.io`. Die Datei `CNAME` im Repository sagt GitHub Pages, dass die Seite unter derskyliner.at läuft; die alte github.io-Adresse leitet automatisch dorthin weiter.

## Mechanik-Regler

Die Bilder in `frames/mech/` rendert `_claude_v3/mech_v3.py` aus derselben Blender-Datei: Draufsicht ohne Nussdeckel und Glasscheibe, nur Korpus, Türen und Mechanik, transparenter Hintergrund. Aufruf:

    blender -b Skyliner_Webseite_v3_002.blend -P _claude_v3/mech_v3.py -- <Ausgabeordner> 1400 128 deg:43 130,26

`deg:43` heißt 44 Bilder gleichmäßig im Türwinkel (0°, 3°, … 129°), `130,26` sind die Stärken von Haupt- und Oberlicht. Die PNGs werden danach auf 1200 px Breite als WebP gespeichert und auf den Bereich x 21–1179, y 19–619 zugeschnitten (1158 × 600), damit die Mechanik größer erscheint.

