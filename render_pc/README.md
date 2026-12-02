# Skyliner Renderings (Blender 5.3)

Modell: Skyliner v89 mit Synchronisierung v8, Netz-Export v90, Pos. 47 Glasboden 6 mm. Einheiten m, Z oben.

1. `Skyliner_mesh_v90.zip` nach `mesh90/` entpacken (OBJ je Gruppe_Werkstoff).
2. `blender.exe -b -P render.py -- mesh90 shots90.json out 256`
3. Ergebnis: 22 PNG in `out/`, dazu `Skyliner_Render_v90_szene.blend` und `Skyliner_Render_v90.blend` (eine Kamera je Bild).

## Netz v95 (24.11.2026)

`Skyliner_mesh_v95.zip` ersetzt mesh90/93/94 (gleiche Dateinamen, gleiche Gruppen):
- Koordinaten mit 6 Nachkommastellen in m (vorher 3, also auf 1 mm gerundet: Knicke in ebenen Flächen, wellige runde Teile).
- Feinere Tessellierung (Sehnenfehler 0,05 mm, Winkel 0,12 rad) für runde Teile.
- Alte Synchronisierungstasche entfernt: Tasche 5 tief mit 4 Bohrungen Ø8/12 an der Innenseite der oberen Türen (Pos. 10, 11), ohne Beschlag im Modell (`fixgeo.py`).
- Enthält Gesamtmodell (Gruppe_Werkstoff), Schnittmodelle (xA, xK, xG12, xG34, xG58) und Einzelteile (p<Pos>-<Nr>).
- Punkte sind je Fläche getrennt (scharfe Kanten). Für runde Teile in Blender "Merge by Distance" 0,00001 m und "Shade Auto Smooth" verwenden.

## Renderpaket v96 (01.12.2026)

`shots96.json` = die 44 Kameras aus shots94.json plus `R_Explosion` (Explosionsdarstellung wie Plan 2).
- Netz bleibt `Skyliner_mesh_v95.zip`.
- Neue Kamerafelder in `render.py` (Block nach `arrange`):
  - `move`: {Teilnummer: [dx, dy, dz] in mm} verschiebt die Einzelteile p<Pos>-<Teilnummer>_* (nur sichtbare).
  - `nofloor`: Boden ausblenden (bei R_Explosion nicht gesetzt: alles ist um 470 mm angehoben, die Sockelblenden stehen auf dem Boden).

## v97 (01.12.)
- `shots97.json` / `render_v97.py`: Stand vom PC. v96-Look (Licht, Materialien, Belichtung) mit den Kamera- und Teilekorrekturen aus v95.
- Neu gerendert: R_E1, R_E2, R_E3, R_E4, R_E7, R_E8, R_E9, R_E10, R_K1 bis R_K6 (Teile liegen am Boden, R_K2 Deckel-Innenseite mit Tasche).
- Übrige 31 Bilder inkl. R_Explosion unverändert aus v96.
