"""Skyliner Renderings (Blender 4.2 bis 5.3): OBJ je Werkstoff laden, Studio-Licht, Cycles (GPU wenn vorhanden).
Aufruf am PC:  blender.exe -b -P render.py -- mesh_dir shots.json out_dir [samples] [nur_shot1,shot2]
Speichert die Szene als Skyliner_Render_vNN.blend (Zwischenversionen) in out_dir."""
import bpy, sys, json, os, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
mesh, shots, out = A[0], A[1], A[2]; SAMPLES = int(A[3]) if len(A) > 3 else 96
ONLY = set(A[4].split(',')) if len(A) > 4 and A[4] else None
VER = os.environ.get('SKY_VER', 'v97')
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def node_mat(name, base, rough=0.5, metal=0.0, trans=0.0, wood=None, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); o_ = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], o_.inputs['Surface'])
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if wood:      # Maserung: gestreckte Wellen + Rauschen entlang der Faser (Z bzw. X)
        c1, c2, sx = wood
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sx
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = 4.0
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.5; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 6
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = 0.6
        nt.links.new(wv.outputs['Fac'], mix.inputs[0]); nt.links.new(nz.outputs['Fac'], mix.inputs[2])
        nt.links.new(mix.outputs[0], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m
MATS = {
 'nuss': node_mat('nuss', (0.12, 0.06, 0.03), 0.45, wood=((0.07, 0.035, 0.018), (0.2, 0.1, 0.05), (6, 6, 0.8))),
 'ahorn': node_mat('ahorn', (0.85, 0.72, 0.52), 0.5, wood=((0.62, 0.45, 0.27), (0.8, 0.63, 0.42), (6, 6, 0.8))),
 'kante': node_mat('kante', (0.75, 0.6, 0.4), 0.55, wood=((0.4, 0.26, 0.14), (0.7, 0.53, 0.33), (1.2, 1.2, 8))),
 'birke': node_mat('birke', (0.88, 0.78, 0.6), 0.55),
 'messing': node_mat('messing', (0.85, 0.62, 0.28), 0.22, 1.0),
 'stahl': node_mat('stahl', (0.75, 0.76, 0.78), 0.3, 1.0),
 'alu': node_mat('alu', (0.86, 0.87, 0.88), 0.35, 1.0),
 'bronze': node_mat('bronze', (0.55, 0.38, 0.2), 0.3, 1.0),
 'glas': node_mat('glas', (0.9, 0.97, 0.95), 0.0, trans=1.0, ior=1.5),
 'deko_glas': node_mat('deko_glas', (0.95, 0.97, 0.97), 0.0, trans=1.0, ior=1.5),
 'flasche': node_mat('flasche', (0.05, 0.12, 0.06), 0.05, trans=0.85, ior=1.5),
 'kunststoff': node_mat('kunststoff', (0.12, 0.12, 0.12), 0.6),
 'schwarz': node_mat('schwarz', (0.04, 0.04, 0.04), 0.5),
}
# ---- v91: Materialien aus der Webseiten-Szene (append) + Maserungs-UV "Grain" ----
# Grundlage ist Skyliner_Webseite_v2.blend (Skyliner-Stand 08.11.), die SK_-Materialien. Skyliner_Webseite.blend enthaelt noch WTC_-Materialien.
import numpy as np
WEB = os.environ.get('SKY_WEB', r'C:\Users\Der_Gerät\Documents\Schule_SP\Meisterstück\Skyliner_Webseite_v2.blend')
WEBMAT = {
 'nuss': 'SK_Nuss', 'ahorn': 'SK_Esche', 'birke': 'SK_Esche', 'kante': os.environ.get('SKY_KANTE', 'SK_Nuss'),   # v92: Nuss-Kanten wie auf der Webseite
 'messing': 'SK_Messing_poliert', 'bronze': 'SK_Messing_matt', 'stahl': 'SK_Stahl_satin', 'alu': 'SK_Alu',
 'glas': 'SK_Glas_Fach', 'deko_glas': 'Kristallglas_klar', 'flasche': 'Flaschenglas_dunkelgrün_PBR',
 'kunststoff': 'SK_Kunststoff_schwarz', 'schwarz': 'SK_Kunststoff_schwarz',
}
WEBOBJ = {'lade_ahorn': 'SK_Esche_Fronten'}      # Ladenfronten wie auf der Webseite: durchlaufendes Furnierbild
WOOD = {'nuss', 'ahorn', 'birke', 'kante'}
need = sorted(set(WEBMAT.values()) | set(WEBOBJ.values()))
with bpy.data.libraries.load(WEB, link=False) as (src, dst):
    miss = [n for n in need if n not in src.materials]
    assert not miss, f'Material fehlt in {WEB}: {miss}'
    dst.materials = list(need) + ['Studio_Dunkel_Boden']
LOADED = dict(zip(need, dst.materials))
for k_, n_ in WEBMAT.items(): MATS[k_] = LOADED[n_]
for im in bpy.data.images:
    if im.source == 'FILE':
        if im.filepath.startswith('//'): im.filepath = bpy.path.abspath(im.filepath, start=os.path.dirname(WEB))
        assert os.path.exists(im.filepath), im.filepath
        print('Textur', im.name, tuple(im.size), im.filepath, flush=True)
def alte_taschen(o):
    """Alte Synchronisierungstasche (4 x D8, unter der neuen Ankertasche) an der Tuer-Innenseite schliessen: ebene Deckflaeche 0,1 mm vor der Innenebene."""
    import bmesh
    n_p = 0
    P = np.array([tuple(v.co) for v in o.data.vertices])
    for sx in (1, -1):
        best = None
        for p in o.data.polygons:      # Innenebene der oberen Tuer: groesste Flaeche mit Normale (-sx, 1, ~-0.06)
            n = p.normal
            if n.x*sx < -.68 and n.y > .68 and abs(n.z) < .1 and (best is None or p.area > best[0]) and p.center.z > .3: best = (p.area, np.array(tuple(n)), np.array(tuple(p.center)))
        if best is None or best[0] < .02: continue
        n, c = best[1]/np.linalg.norm(best[1]), best[2]
        dep = (P - c) @ n; m = (dep < -.0015) & (dep > -.0145) & (P[:, 2] > 1.50) & (P[:, 2] < 1.660) & (P[:, 0]*sx > .19) & (P[:, 0]*sx < .262) & (P[:, 1] > -.115) & (P[:, 1] < -.030)
        if m.sum() < 8: continue
        Q = P[m]; v = np.array((0, 0, 1.)) - n*n[2]; v /= np.linalg.norm(v); u = np.cross(v, n)
        a, b = (Q - c) @ u, (Q - c) @ v
        lo = np.array((a.min(), b.min())) - .001; hi = np.array((a.max(), b.max())) + .001
        rand = (np.abs(dep) < .003) & (P[:, 2] > Q[:, 2].min() - .012) & (P[:, 2] < Q[:, 2].max() + .012) & (P[:, 0]*sx > .18) & (P[:, 0]*sx < .27) & (P[:, 1] > -.125) & (P[:, 1] < -.02)
        if rand.sum() >= 3: c = c + n*float(np.median(dep[rand]))
        print('alte Tasche', o.name, 'Seite', sx, 'Punkte', int(m.sum()), 'mm', np.round((hi - lo)*1000, 1), 'z', round(float(Q[:, 2].min()), 3), round(float(Q[:, 2].max()), 3), flush=True)
        C = [c + n*1e-4 + u*x + v*y for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
        bm = bmesh.new(); bm.from_mesh(o.data); f = bm.faces.new([bm.verts.new(q) for q in C]); bm.normal_update()
        if np.array(tuple(f.normal)) @ n < 0: f.normal_flip()
        bm.to_mesh(o.data); bm.free(); n_p += 1
    return n_p
def eckset(o): return {tuple(int(round(c/5e-4)) for c in v.co) for v in o.data.vertices}
def grain_uv(o, vertical=False, edge=False, front=None, tasche=0):
    """UV-Lage 'Grain' in Metern wie auf der Webseite: V = Faserrichtung, U quer dazu.
    Je ebener Insel laeuft die Faser laengs der langen Plattenrichtung, waagrechte Flaechen in X, Ladenfronten senkrecht.
    Runde Teile (Drehteller, Saeule) werden abgewickelt."""
    me = o.data; n_p = len(me.polygons)
    P = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    N = np.empty(n_p*3); me.polygons.foreach_get('normal', N); N = N.reshape(-1, 3)
    AR = np.empty(n_p); me.polygons.foreach_get('area', AR)
    LV = np.empty(len(me.loops), dtype=int); me.loops.foreach_get('vertex_index', LV)
    LS = np.empty(n_p, dtype=int); me.polygons.foreach_get('loop_start', LS); LT = np.empty(n_p, dtype=int); me.polygons.foreach_get('loop_total', LT)
    _, W = np.unique(np.round(P/2e-5).astype(np.int64), axis=0, return_inverse=True); W = W.ravel()
    par = np.arange(n_p)
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    edges = {}
    for f in range(n_p):
        vs = [int(W[v]) for v in LV[LS[f]:LS[f]+LT[f]]]
        for a, b in zip(vs, vs[1:] + vs[:1]):
            if a != b: edges.setdefault((min(a, b), max(a, b)), []).append(f)
    pairs = [(fs[0], g, float(N[fs[0]] @ N[g])) for fs in edges.values() for g in fs[1:]]
    c2, c25 = math.cos(math.radians(2)), math.cos(math.radians(25))
    adj = {}
    for a, b, c in pairs:
        adj.setdefault(a, []).append((b, c)); adj.setdefault(b, []).append((a, c))
    seen = np.zeros(n_p, bool); NI = N.copy(); seedof = np.arange(n_p)
    lang = np.zeros(n_p)
    for f in range(n_p):
        q = P[LV[LS[f]:LS[f]+LT[f]]]; lang[f] = max(np.linalg.norm(q - np.roll(q, 1, 0), axis=1))
    hoehe = 2*AR/np.maximum(lang, 1e-9)
    for f0 in np.argsort(-AR):
        if seen[f0] or AR[f0] < 1e-12: continue
        seen[f0] = True; st = [f0]; n0 = N[f0]; d0 = float(P[LV[LS[f0]]] @ n0)
        while st:
            f = st.pop()
            for g, _ in adj.get(f, ()):
                if seen[g]: continue
                w_ = float(N[g] @ n0); nah = np.abs(P[LV[LS[g]:LS[g]+LT[g]]] @ n0 - d0).max() < .0013
                if w_ > c2 or (AR[f0] > .002 and nah and ((hoehe[g] < .0022 and w_ > .3) or (lang[g] > .3 and hoehe[g] < .04 and w_ > .995))):
                    seen[g] = True; par[find(g)] = find(f0); NI[g] = n0; st.append(g)
    LN = np.zeros((len(me.loops), 3))
    for f in range(n_p): LN[LS[f]:LS[f]+LT[f]] = NI[f]
    def groups():
        d = {}
        for f in range(n_p): d.setdefault(find(f), []).append(f)
        return d
    def verts(fs): return np.unique(np.concatenate([LV[LS[f]:LS[f]+LT[f]] for f in fs]))
    def frame(fs):
        w = AR[fs][:, None]; n = (N[fs]*w).sum(0); n /= np.linalg.norm(n) + 1e-12
        Q = P[verts(fs)]; e1 = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (0, 1, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        # flaechengewichtete Hauptachse (Dreiecke exakt ueber die Eckpunkte)
        C = np.zeros((2, 2)); m = np.zeros(2); A = 0; acc = []
        for f in fs:
            q = P[LV[LS[f]:LS[f]+LT[f]]]; q2 = np.stack([q @ e1, q @ e2], 1); acc.append((q2, AR[f])); m += q2.mean(0)*AR[f]; A += AR[f]
        m /= A + 1e-15
        for q2, a in acc: d = q2 - m; C += a*(d.T @ d/len(d))
        ew, ev = np.linalg.eigh(C); v = ev[0, 1]*e1 + ev[1, 1]*e2; u = np.cross(n, v)
        return n, v, np.ptp(Q @ u), np.ptp(Q @ v)
    G = groups(); ext = {r: frame(fs)[2] for r, fs in G.items()}; root = {f: r for r, fs in G.items() for f in fs}
    for a, b, c in pairs:       # schmale Facetten runder Teile zusammenfassen
        if c25 < c <= c2 and ext[root[a]] < .02 and ext[root[b]] < .02: par[find(a)] = find(b)
    UV = np.zeros((len(me.loops), 2)); flat = rund = 0
    for r, fs in groups().items():
        fs = np.array(fs); li = np.concatenate([np.arange(LS[f], LS[f]+LT[f]) for f in fs]); Q = P[LV[li]]
        spread = (NI[fs] @ NI[fs[0]]).min()
        if spread < math.cos(math.radians(12)):
            rund += 1; w = AR[fs][:, None]; ew, ev = np.linalg.eigh((N[fs]*w).T @ N[fs]); ax = ev[:, 0]
            if ax[np.argmax(abs(ax))] < 0: ax = -ax
            e1 = np.cross(ax, (0, 0, 1) if abs(ax[2]) < .9 else (0, 1, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
            # Achsmittelpunkt: Normalen schneiden die Achse (kleinste Quadrate)
            cen = np.array([P[LV[LS[f]:LS[f]+LT[f]]].mean(0) for f in fs]); n2 = np.stack([N[fs] @ e1, N[fs] @ e2], 1); t2 = np.stack([-n2[:, 1], n2[:, 0]], 1); c2d = np.stack([cen @ e1, cen @ e2], 1)
            mid = np.linalg.lstsq(t2*w, ((t2*c2d).sum(1)[:, None]*w).ravel(), rcond=None)[0]
            rad = float(np.average(np.linalg.norm(c2d - mid, axis=1), weights=AR[fs] + 1e-12)); h = np.ptp(Q @ ax)
            for f in fs:
                l = np.arange(LS[f], LS[f]+LT[f]); q = P[LV[l]]; d = np.stack([q @ e1, q @ e2], 1) - mid
                th0 = math.atan2(*((np.stack([cen[fs == f][0] @ e1, cen[fs == f][0] @ e2]) - mid)[::-1])); th = np.arctan2(d[:, 1], d[:, 0])
                th = th0 + (th - th0 + math.pi) % (2*math.pi) - math.pi; s_, z_ = rad*th, q @ ax
                UV[l] = np.stack([z_, s_] if h < rad else [s_, z_], 1)
                rn = d[:, :1]*e1 + d[:, 1:]*e2; rn /= np.linalg.norm(rn, axis=1)[:, None] + 1e-12
                if (rn @ N[f]).mean() < 0: rn = -rn
                if (rn @ N[f]).min() > .8: LN[l] = rn
        else:
            flat += 1; n, v, wu, wv = frame(list(fs))
            if front and abs(n[2]) < .5 and wu > .05 and np.mean([tuple(int(round(c/5e-4)) for c in q) in front for q in Q]) > .5: v = np.array((0, 0, 1.))      # Ladenfront in Schnittmodellen
            elif edge: pass      # Kanten: Faser immer laengs der Kante (Hauptachse)
            elif abs(n[2]) > .95 and not (wv > 4*wu): v = np.array((1., 0, 0))
            elif vertical and abs(n[2]) < .5 and wu > .05: v = np.array((0, 0, 1.))
            elif abs(n[2]) < .5 and wu > .06 and np.ptp(Q[:, 2]) > .5: v = np.array((0, 0, 1.))      # hohe Platten und Facetten: Faser senkrecht wie auf der Webseite
            elif wv < 1.1*wu and abs(n[2]) < .5: v = np.array((0, 0, 1.))
            v = v - n*(v @ n); v /= np.linalg.norm(v)
            if v[np.argmax(abs(v))] < 0: v = -v
            u = np.cross(n, v); rnd = np.random.default_rng(abs(hash((round(n[0], 2)+0., round(n[1], 2)+0., round(n[2], 2)+0., round(float(Q[0] @ n), 3)+0.))) % 2**32).random(2)
            if vertical: rnd = np.zeros(2)
            UV[li] = np.stack([Q @ u, Q @ v], 1) + rnd
    UV = np.nan_to_num(UV)
    for f in range(n_p - tasche, n_p):      # Deckflaechen der alten Taschen: Maserung laeuft durch
        cand = [g for g in range(n_p - tasche) if N[g] @ N[f] > .995 and AR[g] > .01]
        if not cand: continue
        g = max(cand, key=lambda q: AR[q]); lg = np.arange(LS[g], LS[g]+LT[g]); A_ = np.c_[P[LV[lg]], np.ones(len(lg))]
        M_ = np.linalg.lstsq(A_, UV[lg], rcond=None)[0]; lf = np.arange(LS[f], LS[f]+LT[f]); UV[lf] = np.c_[P[LV[lf]], np.ones(len(lf))] @ M_
    lay = me.uv_layers.new(name='Grain'); lay.uv.foreach_set('vector', UV.astype(np.float32).ravel()); me.uv_layers.active = lay; lay.active_render = True
    LN = np.nan_to_num(LN); bad = np.linalg.norm(LN, axis=1) < .5; LN[bad] = (0, 0, 1); me.normals_split_custom_set([tuple(x) for x in LN])
    print('Grain', o.name, 'ebene Inseln', flat, 'runde', rund, flush=True)
objs = {}; FRONT = set(); FRONTECKEN = set()
for f in sorted(os.listdir(mesh)):
    if not f.endswith('.obj'): continue
    k = f[:-4]; bpy.ops.wm.obj_import(filepath=os.path.join(mesh, f), forward_axis='Y', up_axis='Z')
    o = bpy.context.selected_objects[0]; o.name = k; o.data.materials.clear(); o.data.materials.append(LOADED[WEBOBJ[k]] if k in WEBOBJ else MATS.get(k.split('_', 1)[1], MATS['schwarz']))
    bpy.context.view_layer.objects.active = o
    for poly in o.data.polygons: poly.use_smooth = False
    mod = o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    if True:      # v96: Merge by Distance 0,01 mm fuer alle Netze
        import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
    if k.split('_', 1)[1] not in WOOD:      # v96: Auto Smooth fuer Metall, Glas, Kunststoff; ebene Flaechen bleiben scharf (Holz: eigene Normalen in grain_uv)
        o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(30))
    if k.startswith('deko_') or k.endswith('_flasche') or k.endswith('_deko_glas'):      # v91: Glaeser und Flaschen glatt schattieren (nur Normalen, Form bleibt)
        import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
        o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(35))
    TASCHE = alte_taschen(o) if k in ('tuer_ahorn', 'xK_ahorn', 'xG12_ahorn') or k.startswith(('p10-', 'p11-')) and k.endswith('_ahorn') else 0
    if k == 'lade_ahorn': FRONTECKEN = eckset(o)
    if k[0] == 'p' and k[1].isdigit() and k.endswith('_ahorn'):
        e_ = eckset(o)
        if len(e_ & FRONTECKEN) > .5*len(e_): FRONT.add(k); o.data.materials.clear(); o.data.materials.append(LOADED['SK_Esche_Fronten']); print('Ladenfront', k, flush=True)
    if k == 'korpus_kante' or (k.startswith('p1-') and k.endswith('_kante')) or (k[0] == 'x' and k.endswith('_kante')):      # v92: Kanten der Bodenplatte bleiben Esche wie auf der Webseite
        o.data.materials.append(LOADED['SK_Esche'])
        for poly in o.data.polygons:
            if k.startswith('p1-') or max(o.data.vertices[v].co.z for v in poly.vertices) < .025: poly.material_index = 1
    if k.split('_', 1)[1] in WOOD: grain_uv(o, vertical=k.startswith('lade_') or k in FRONT, edge=k.endswith('_kante'), front=FRONTECKEN if k[0] == 'x' else None, tasche=TASCHE)
    objs[k] = o
# Boden / Hohlkehle
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.1505)); fl = bpy.context.object; fl.data.materials.append(node_mat('boden', (0.75, 0.75, 0.74), 0.8))
# Welt + Licht
w = bpy.data.worlds.new('w'); sc.world = w
try: w.use_nodes = True
except Exception: pass
bg = w.node_tree.nodes.get('Background')
if bg is None:
    bg = w.node_tree.nodes.new('ShaderNodeBackground'); wo = next((n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs[0], wo.inputs['Surface'])
bg.inputs['Color'].default_value = (1.0, 0.9, 0.8, 1); bg.inputs['Strength'].default_value = float(os.environ.get('SKY_WORLD', '0.1'))
# Umgebung: Grundlicht wie Webseite, der Hintergrund ist nur fuer die Kamera sichtbar (warmes Dunkelbraun)
if os.environ.get('SKY_FLOOR', 'web') == 'web':
    fm = bpy.data.materials['Studio_Dunkel_Boden']; fl.data.materials[0] = fm; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*[c*float(os.environ.get('SKY_BODEN', '4')) for c in (.028, .025, .023)], 1)      # Webseiten-Boden, aufgehellt: dort hellt zusaetzlich die Wand auf
    nt = w.node_tree; lp = nt.nodes.new('ShaderNodeLightPath'); mr = nt.nodes.new('ShaderNodeMix'); mr.data_type = 'FLOAT'
    amb = float(os.environ.get('SKY_WORLD', '0.06')); m0 = nt.nodes.new('ShaderNodeMix'); m0.data_type = 'FLOAT'; m0.inputs[2].default_value = amb; m0.inputs[3].default_value = 0.35      # etwas mehr Umgebung fuer Spiegelungen, sonst wird Messing schwarz
    nt.links.new(lp.outputs['Is Glossy Ray'], m0.inputs[0]); nt.links.new(m0.outputs[0], mr.inputs[2]); mr.inputs[3].default_value = float(os.environ.get('SKY_BG', '0.17'))
    nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs[0])
    # Boden laeuft weich in den Hintergrund aus (statt harter Horizontlinie)
    fn = fm.node_tree; ge = fn.nodes.new('ShaderNodeNewGeometry'); ln = fn.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; rg = fn.nodes.new('ShaderNodeMapRange'); rg.interpolation_type = 'SMOOTHSTEP'; rg.inputs['From Min'].default_value = 0.6; rg.inputs['From Max'].default_value = 4.0
    tr = fn.nodes.new('ShaderNodeBsdfTransparent'); mx = fn.nodes.new('ShaderNodeMixShader'); fo = next(n for n in fn.nodes if n.type == 'OUTPUT_MATERIAL')
    fn.links.new(ge.outputs['Position'], ln.inputs[0]); fn.links.new(ln.outputs['Value'], rg.inputs['Value']); fn.links.new(rg.outputs['Result'], mx.inputs[0])
    fn.links.new(fn.nodes['Principled BSDF'].outputs[0], mx.inputs[1]); fn.links.new(tr.outputs[0], mx.inputs[2]); fn.links.new(mx.outputs[0], fo.inputs['Surface'])
    nt.links.new(mr.outputs[0], bg.inputs['Strength']); bg.inputs['Color'].default_value = (1.0, 0.78, 0.58, 1)
# ---- v92: Lampen aus Skyliner_Webseite_v2.blend (Farbe, Staerke, Groesse, Lage). Webseite -> hier: y + 0,4 m, z - 0,15 m
STUDIO = ['Studio_Key', 'Studio_Fill', 'Studio_Top', 'Studio_Rim_L', 'Studio_Rim_R']
INNEN = ['WTC_Seitenband_L_Licht', 'WTC_Seitenband_R_Licht', 'WTC_Spot_Wein_links', 'WTC_Spot_Wein_rechts', 'WTC_Spot_Boot', 'WTC_Spot_Whisky']   # Objektnamen in der Webseiten-Datei
ENERGIE = {'WTC_Seitenband_L_Licht': 8.0, 'WTC_Seitenband_R_Licht': 8.0, 'WTC_Spot_Wein_links': 4.0, 'WTC_Spot_Wein_rechts': 4.0, 'WTC_Spot_Boot': 5.0, 'WTC_Spot_Whisky': 4.0}   # Stand offene Tueren (Bild 601), dort animiert
with bpy.data.libraries.load(WEB, link=False) as (src, dst):
    dst.objects = [n for n in STUDIO + INNEN if n in src.objects]
bpy.ops.object.empty_add(location=(0, 0, 0)); rig = bpy.context.object; rig.name = 'Skyliner_Lichtrig'
LAMP = {}
for L in list(dst.objects):
    n = L.name.split('.')[0]; L.animation_data_clear(); L.data.animation_data_clear()
    if L.data.node_tree and L.data.node_tree.animation_data: L.data.node_tree.animation_data_clear()
    mw = L.matrix_basis.copy(); L.parent = None; L.constraints.clear(); sc.collection.objects.link(L)
    L.matrix_world = Matrix.Translation((0, 0.4, -0.15)) @ mw; L.hide_render = False; L.hide_viewport = False
    if n in ENERGIE: L.data.energy = ENERGIE[n]
    L.light_linking.receiver_collection = None; L.light_linking.blocker_collection = None
    if n in STUDIO: L.parent = rig
    L.name = n.replace('WTC_', 'Skyliner_'); LAMP[n] = L; print('Lampe', L.name, L.data.energy, tuple(round(c, 2) for c in L.data.color), tuple(round(c, 2) for c in L.location), flush=True)
def linkcol(name, objs_, state):
    c = bpy.data.collections.new(name)
    for o_ in objs_: c.objects.link(o_)
    for co in c.collection_objects: co.light_linking.link_state = state
    return c
moebel = linkcol('Licht_nur_Moebel', [o_ for k_, o_ in objs.items()], 'INCLUDE')
kein_glasboden = linkcol('Licht_ohne_Glasboden', [o_ for k_, o_ in objs.items() if k_ != 'sync_glas'] + [fl], 'INCLUDE')
moebel_ohne_glas = linkcol('Licht_Moebel_ohne_Glasboden', [o_ for k_, o_ in objs.items() if k_ != 'sync_glas'], 'INCLUDE')
for n in ('Studio_Rim_L', 'Studio_Rim_R'): LAMP[n].light_linking.receiver_collection = moebel      # wie auf der Webseite nur aufs Moebel
LAMP['Studio_Fill'].light_linking.receiver_collection = moebel      # 3-m-Flaeche reicht unter den Boden -> sonst harte Lichtkante
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
try:      # GPU, wenn vorhanden
    cp = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            cp.compute_device_type = t; cp.get_devices(); devs = [d for d in cp.devices if d.type == t]
            if devs:
                for d in cp.devices: d.use = d.type == t
                sc.cycles.device = 'GPU'; print('GPU:', t, [d.name for d in devs], flush=True); break
        except Exception: pass
except Exception as e: print('kein GPU', e)
sc.cycles.max_bounces = 24; sc.cycles.transmission_bounces = 24; sc.cycles.transparent_max_bounces = 24; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'      # wie Webseite
sc.render.film_transparent = False; EXP_ZU = float(os.environ.get('SKY_EXP', '-1.25')); EXP_OFFEN = float(os.environ.get('SKY_EXP_OFFEN', '-0.8')); sc.view_settings.exposure = EXP_ZU
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
from bpy_extras.object_utils import world_to_camera_view
def wbox(obs):
    if all(o.name[0] == 'p' for o in obs): P = [Vector(v) for v in vpos(obs)]      # exakt
    else: P = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)]), P
def vpos(obs):
    import numpy as np
    L = []
    for o in obs:
        n = len(o.data.vertices); c = np.empty(n*3); o.data.vertices.foreach_get('co', c); M = np.array(o.matrix_world); L.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(L)
def flachlegen(obs):
    '''Duenne Bretter und hohe Platten flach legen: groesste Flaeche nach oben (Nussseite oben), lange Seite laengs X'''
    import numpy as np
    V = vpos(obs); nrm, ar, nu = [], [], []
    for o in obs:
        R = np.array(o.matrix_world.to_3x3())
        for p in o.data.polygons: nrm.append(R @ np.array(p.normal)); ar.append(p.area); nu.append(o.name.endswith('_nuss'))
    nrm, ar, nu = np.array(nrm), np.array(ar), np.array(nu)
    best, n = -1, None
    for i in np.argsort(-ar)[:40]:
        w = np.abs(nrm @ nrm[i]) > .999; a = ar[w].sum()
        if a > best: best, n = a, nrm[i]
    n = n/np.linalg.norm(n); dick = np.ptp(V @ n); hoch = np.ptp(V[:, 2])
    if abs(n[2]) > .98 or not (dick < .06 and hoch > .04): return ausrichten(obs)
    al = ar*(nrm @ n > .99)*nu; ab = ar*(nrm @ n < -.99)*nu
    if ab.sum() > al.sum() or (abs(ab.sum() - al.sum()) < 1e-9 and n[2] < -.1): n = -n
    c = V.mean(0); R = Vector(tuple(n)).rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4(); T = Matrix.Translation(Vector(tuple(c)))
    for o in obs: o.matrix_world = T @ R @ T.inverted() @ o.matrix_world
    bpy.context.view_layer.update()
    ausrichten(obs)
def ausrichten(obs):
    import numpy as np
    c = vpos(obs).mean(0); T = Matrix.Translation(Vector(tuple(c)))
    Q = vpos(obs)[:, :2] - c[:2]; bx = None
    for g in range(0, 180):
        ca, sa = math.cos(math.radians(g)), math.sin(math.radians(g)); x, y = Q @ (ca, -sa), Q @ (sa, ca)
        if np.ptp(x) >= np.ptp(y) and (bx is None or np.ptp(x)*np.ptp(y) < bx[0] - 1e-6): bx = (np.ptp(x)*np.ptp(y), g)
    Z = Matrix.Rotation(math.radians(bx[1]), 4, 'Z')
    for o in obs: o.matrix_world = T @ Z @ T.inverted() @ o.matrix_world
    bpy.context.view_layer.update()
def arrange(s):
    """Einzelteile eines Blatts geordnet auf den Boden legen: je Bauteil (p<Pos>-<Nr>_*) eine Gruppe, Regalpacken in Reihen, Abstand 5 cm"""
    groups = {}
    for k, o in objs.items():
        if not o.hide_render and k[0] == 'p': groups.setdefault(k.split('_', 1)[0], []).append(o)
    moved = [(o, o.matrix_world.copy()) for obs in groups.values() for o in obs]
    if s.get('flip'):
        for obs in groups.values():
            for o in obs: o.matrix_world = Matrix.Rotation(math.pi, 4, 'X') @ o.matrix_world
        bpy.context.view_layer.update()
    for g, obs in groups.items(): flachlegen(obs)
    bpy.context.view_layer.update()
    boxes = []
    for g, obs in groups.items():
        lo, hi, _ = wbox(obs); boxes.append((g, lo, hi))
    boxes.sort(key=lambda b: (-int(b[0][1:].split('-')[0]) * 0, -(b[2].x - b[1].x)))
    boxes.sort(key=lambda b: int(b[0][1:].split('-')[0]))
    gap = 0.05; area = sum((hi.x - lo.x + gap)*(hi.y - lo.y + gap) for _, lo, hi in boxes)
    rowmax = max(max(hi.x - lo.x for _, lo, hi in boxes), math.sqrt(area)*1.5)
    x = 0.0; y = 0.0; rowd = 0.0; place = []
    for g, lo, hi in boxes:
        w = hi.x - lo.x; dpt = hi.y - lo.y
        if x > 0 and x + w > rowmax: x = 0.0; y += rowd + gap; rowd = 0.0
        place.append((g, lo, hi, x, y)); x += w + gap; rowd = max(rowd, dpt)
    W = max(p[3] + p[2].x - p[1].x for p in place); Dp = max(p[4] + p[2].y - p[1].y for p in place)
    for g, lo, hi, x, y in place:
        off = Vector((x - W/2 - lo.x, y - Dp/2 - lo.y, -0.1505 - lo.z))
        for o in groups[g]:
            if not any(m[0] is o for m in moved): moved.append((o, o.matrix_world.copy()))
            o.location = o.location + off
    bpy.context.view_layer.update()
    return moved
def frame(s, d, margin=0.86):
    """Kamera auf alle sichtbaren Objekte ausrichten: Ziel = Boxmitte, Abstand so, dass alles mit Rand ins Bild passt"""
    obs = [o for k, o in objs.items() if not o.hide_render]
    lo, hi, P = wbox(obs); t = (lo + hi)/2; dist = (hi - lo).length*2.0
    for _ in range(30):
        cam.location = t - d*dist; bpy.context.view_layer.update()
        q = [world_to_camera_view(sc, cam, p) for p in P]
        ext = max(max(abs(v.x - 0.5), abs(v.y - 0.5)) for v in q)*2
        cx = (min(v.x for v in q) + max(v.x for v in q))/2 - 0.5; cy = (min(v.y for v in q) + max(v.y for v in q))/2 - 0.5
        if abs(ext - margin) < 0.01 and abs(cx) < 0.01 and abs(cy) < 0.01: break
        R = cam.matrix_world.to_3x3(); w = 2*dist*math.tan(cam.data.angle/2)
        t = t + R @ Vector((cx*w, cy*w*sc.render.resolution_y/sc.render.resolution_x, 0))
        dist *= (ext/margin)**0.7
    cam.location = t - d*dist
def save(tag):
    try: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f'Skyliner_Render_{VER}{tag}.blend')), copy=True); print('gespeichert', tag, flush=True)
    except Exception as e: print('speichern fehlgeschlagen', e, flush=True)
save('_szene')
for s in json.load(open(shots)):
    if ONLY and s['name'] not in ONLY: continue
    sc.render.resolution_x, sc.render.resolution_y = s.get('res', (1000, 800)); sc.render.resolution_percentage = 100
    t = Vector(s['target']); d = Vector(s['dir']).normalized(); cam.location = t - d*s.get('dist', 3.0)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = s.get('lens', 70); cam.data.clip_start = s.get('clip', 0.005)
    hide = set(s.get('hide', []))
    only = s.get('only')
    for k, o in objs.items():
        teil = (k[0] == 'p' and k[1].isdigit()) or k[0] == 'x'     # Einzelteile (p..) und Schnittmodelle (x..) nur, wenn angefordert
        if only is not None: o.hide_render = k.split('_', 1)[0].split('-')[0] not in only
        else: o.hide_render = teil or any(k == h or k.startswith(h + '_') for h in hide)
    moved = arrange(s) if s.get('arrange') else []
    if s.get('move'):      # v96 Explosionsdarstellung: Einzelteile (p<Pos>-<Teil>_*) um move[Teil] (mm) verschieben; UV bleibt (Objektraum)
        for k, o in objs.items():
            if k[0] != 'p' or '-' not in k.split('_', 1)[0]: continue
            v = s['move'].get(k.split('_', 1)[0].split('-')[1])
            if v and not o.hide_render: moved.append((o, o.matrix_world.copy())); o.location = o.location + Vector(v)/1000.0
        bpy.context.view_layer.update()
    if s.get('auto'): frame(s, d)
    # Lichtrig dreht in 90-Grad-Schritten mit der Kamera, damit auch Seite und Rueckseite wie auf der Webseite beleuchtet sind
    rig.rotation_euler = (0, 0, math.radians(90*round(math.degrees(math.atan2(-d.x, d.y))/90)))
    schnitt = only is not None and any(h[0] == 'x' for h in only); laengs = schnitt and any(h in ('xA', 'xK') for h in only)
    offen = 'tuer' in hide or only is not None
    for n in INNEN: LAMP[n].hide_render = not (laengs or ('tuer' in hide and 'korpus' not in hide))      # Innenlicht nur bei offenen Tueren
    glasfrei = 'korpus' in hide      # Mechanik-Bilder: grelle Lampenspiegelung im Glasboden vermeiden
    for n in ('Studio_Key', 'Studio_Top'): LAMP[n].light_linking.receiver_collection = kein_glasboden if glasfrei else None
    if 'm0' in globals(): fl.hide_render = cam.location.z < -0.15; unten = glasfrei and cam.location.z < t.z; m0.inputs[2].default_value = (2.2 if unten else 0.35) if glasfrei else amb; m0.inputs[3].default_value = 0.9 if unten else 0.35      # Mechanik von unten braucht mehr Grundlicht
    if s.get('nofloor'): fl.hide_render = True
    sc.view_settings.exposure = EXP_OFFEN if offen else EXP_ZU      # aussen dunkler, damit die Nuss wie auf der Webseite aussieht
    for n in ('Studio_Fill', 'Studio_Rim_L', 'Studio_Rim_R'): LAMP[n].light_linking.receiver_collection = moebel_ohne_glas if glasfrei else moebel
    # v93: Einzelteil- und Schnittbilder brauchen gleichmaessigeres Licht (weniger Schlaglicht, mehr Fuell- und Grundlicht)
    LAMP['Studio_Key'].data.energy, LAMP['Studio_Fill'].data.energy = (120, 110) if only is not None else ((150, 70) if not offen else (170, 70))
    if only is None and offen and not glasfrei: m0.inputs[2].default_value = 0.22      # untere Faecher nicht absaufen lassen
    if only is not None: m0.inputs[2].default_value = 1.6 if laengs else 0.35; m0.inputs[3].default_value = 0.35 if schnitt else 0.12      # Einzelteile: Glas spiegelt sonst flaechig grau
    for n in INNEN: LAMP[n].data.energy = ENERGIE[n]*(0.45 if laengs else 1)
    sc.view_settings.exposure += {'R_Sync2': .9, 'R_SchnittA': .25, 'R_SchnittK': .25, 'R_G12': .2}.get(s['name'], 0)      # dunkle Nussflaechen
    sc.render.filepath = os.path.abspath(os.path.join(out, s['name'] + '.png')); bpy.ops.render.render(write_still=True); print('rendered', s['name'], flush=True)
    for o, mw in moved: o.matrix_world = mw
    bpy.context.view_layer.update()
    c2 = cam.copy(); c2.data = cam.data.copy(); c2.name = s['name']; sc.collection.objects.link(c2)   # Kamera je Bild in der .blend
# Endzustand der .blend: Gesamtmoebel sichtbar, Einzelteile/Schnittmodelle ausgeblendet, Hero-Kamera
for o_ in bpy.data.objects:
    k_ = o_.name
    if o_.type == 'MESH' and '_' in k_:
        teil = (k_[0] == 'p' and k_[1].isdigit()) or k_[0] == 'x'
        o_.hide_render = teil; o_.hide_viewport = teil
sc = bpy.context.scene; sc.camera = bpy.data.objects.get('Skyliner_Hero') or sc.camera
sc.render.resolution_x, sc.render.resolution_y = 820, 1500; sc.view_settings.exposure = -1.25
bpy.data.objects['Skyliner_Lichtrig'].rotation_euler = (0, 0, 0)
for L_ in bpy.data.lights:
    if L_.name.startswith('Studio_Key'): L_.energy = 170
    if L_.name.startswith('Studio_Fill'): L_.energy = 20
for o_ in bpy.data.objects:
    if o_.type == 'LIGHT' and o_.name.startswith('Skyliner_'): o_.hide_render = True
for n_ in bpy.data.worlds['w'].node_tree.nodes:
    if n_.type == 'MIX' and not n_.inputs[2].is_linked: n_.inputs[2].default_value = 0.06
save('')
