"""Registros simulados del polígrafo para el localizador de vía accesoria (localizar/img/poli_<clave>.png).
Por cada localización: ritmo sinusal preexcitado (arriba) y estimulación ventricular desde el ápex del VD (abajo).
El catéter de ablación (Abl d) está sobre el sitio de la vía. Tiempos didácticos (no de un artículo):
- sinusal: A local en el sitio de la vía → delta 30 ms después; V local más precoz en el sitio (AV local corto, fusionado);
  el V del resto de los canales se retrasa con la distancia al sitio; el His anterógrado llega a su tiempo (HV corto o negativo).
- estimulación ventricular: conducción VA solo por la vía; A más precoz en el sitio y el resto con la distancia.
Uso: python3 localizador.py <carpeta temporal>"""
import math, os, subprocess, sys
from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import simlib
from simlib import render

TMP = sys.argv[1]
OUT = os.path.join(D, '..', '..', 'localizar', 'img')

# posiciones esquemáticas (vista del anillo AV en OAI: x izquierda-derecha del paciente invertida; unidades arbitrarias)
POS = {'HRA': (-1.0, 1.6), 'His': (-0.3, 0.6), 'CS 9-10': (-0.15, -0.6), 'CS 7-8': (0.3, -0.72), 'CS 5-6': (0.7, -0.55),
       'CS 3-4': (1.0, -0.15), 'CS 1-2': (1.12, 0.35), 'RVA': (-0.4, -1.9)}
A_SIN = {'HRA': 0, 'His': 30, 'CS 9-10': 40, 'CS 7-8': 50, 'CS 5-6': 58, 'CS 3-4': 66, 'CS 1-2': 74}

# clave: (nombre, posición del sitio, A sinusal en el sitio, deltas por derivación (I, aVF, V1), P retrógrada en aVF, rótulo del Abl)
LOC = {
    'izq_al': ('Vía anterolateral izquierda', (1.12, 0.45), 76, (-1, 1, 1), 1, 'anillo mitral anterolateral'),
    'izq_pl': ('Vía posterolateral izquierda', (0.95, -0.3), 68, (1, -0.4, 1), -1, 'anillo mitral posterolateral'),
    'izq_ps': ('Vía posteroseptal / posterior izquierda', (0.35, -0.7), 52, (1, -1, 1), -1, 'anillo mitral posterior'),
    'sd_ps': ('Vía posteroseptal derecha', (-0.2, -0.5), 42, (1, -1, -1), -1, 'ostium del SC'),
    'sd_ms': ('Vía medioseptal derecha', (-0.3, 0.05), 35, (1, 0.2, -1), -1, 'septum medio'),
    'sd_as': ('Vía anteroseptal derecha', (-0.4, 0.7), 28, (1, 1, -1), 1, 'región del His'),
    'ld_pl': ('Vía posterolateral derecha', (-1.0, -0.55), 55, (1, -1, -1), -1, 'anillo tricuspídeo posterolateral'),
    'ld_l': ('Vía lateral derecha', (-1.2, 0.05), 45, (1, 0.3, -1), 1, 'anillo tricuspídeo lateral'),
    'ld_al': ('Vía anterolateral derecha', (-1.0, 0.6), 35, (1, 1, -1), 1, 'anillo tricuspídeo anterolateral'),
}
CH = ['HRA', 'His p', 'His d', 'CS 9-10', 'CS 7-8', 'CS 5-6', 'CS 3-4', 'CS 1-2', 'Abl d', 'RVA']
dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
pos = lambda ch, site: site if ch == 'Abl d' else POS['His' if ch.startswith('His') else ch]


def qrs_tipo(k, d):
    """QRS preexcitado: onda delta (polaridad por derivación) que empalma con el QRS ancho."""
    I, F, V1 = d
    simlib.QRS['px_' + k] = {
        'I': [(16, 13, 0.30 * I), (46, 10, 0.85 * I), (66, 9, -0.15 * I)],
        'aVF': [(16, 13, 0.30 * F), (46, 10, 0.85 * F), (66, 9, -0.15 * F)],
        'V1': [(16, 13, 0.28 * V1), (46, 10, 0.95 * V1), (66, 9, -0.15 * V1)],
    }
    simlib.TWAVE['px_' + k] = {'I': -0.12 * I, 'aVF': -0.12 * F, 'V1': 0.15 if V1 < 0 else -0.18}


def ev(t, a=1.0, w=1.0):
    return (t, a, w)


def sinusal(k):
    n, site, a_site, d, pol, abl = LOC[k]
    qrs_tipo(k, d)
    ex = {c: [] for c in CH}
    beats, atr, cal, h = [], [], [], []
    for ta in (120, 920):
        delta = ta + a_site + 30
        H = ta + 30 + 72
        beats.append((delta, 'px_' + k))
        atr.append((ta, 'sinus', 1))
        h.append(H)
        for c in CH:
            if c == 'RVA':
                ex[c].append(ev(delta + 6 + 34 * dist(site, POS['RVA']), 1.4, 1.8))
                continue
            p = pos(c, site)
            aa = ta + (a_site if c == 'Abl d' else A_SIN['His' if c.startswith('His') else c])
            amp = 0.9 if c in ('HRA', 'Abl d') else 0.45 if c.startswith('His') else 0.9
            ex[c].append(ev(aa, amp, 1.0))
            vv = delta + 4 + 34 * dist(site, p)
            ex[c].append(ev(vv, 1.1 if c == 'Abl d' else 0.15 if c == 'HRA' else 0.5 if c.startswith('CS') else 0.9, 1.6 if c == 'Abl d' else 2.2))
            if c.startswith('His'):
                ex[c].append(ev(H, 0.6 if c == 'His d' else 0.35, 0.6))
    ta, delta, H = 920, beats[1][0], h[1]
    hv = round(delta - H)
    cal += [(ta + a_site, delta + 4, 'Abl d', f'AV local {round(delta + 4 - ta - a_site)}'),
            (min(H, delta), max(H, delta), 'His d', f'HV {hv:+d}'.replace('-', '−'))]
    return {'win': (60, 1460), 'pxms': 0.52, 'beats': beats, 'atr': atr, 'extra': ex, 'custom': CH, 'channels': CH,
            'cal': cal, 'marks': [(delta + 2, 'V1', 'δ')], 'seed': 7,
            'title': f'{n} · ritmo sinusal (preexcitado)',
            'src': f'didáctico. Abl d sobre el {abl}: A y V casi continuos (AV local corto) en el sitio de la vía.'}


def estimulacion(k):
    n, site, a_site, d, pol, abl = LOC[k]
    ex = {c: [] for c in CH}
    beats, atr, spikes, cal = [], [], [], []
    for s in (120, 620, 1120):
        beats.append((s + 2, 'pa'))
        spikes.append(s)
        v_site = s + 10 + 30 * dist(POS['RVA'], site)
        a0 = v_site + 32                       # conducción por la vía
        atr.append((a0, 'left', pol))          # la P de superficie (la secuencia la dan los canales)
        for c in CH:
            if c == 'RVA':
                ex[c].append(ev(s + 8, 1.5, 1.8))
                continue
            p = pos(c, site)
            ex[c].append(ev(s + 10 + 30 * dist(POS['RVA'], p), 0.15 if c == 'HRA' else 0.45 if c != 'Abl d' else 1.0, 2.4 if c != 'Abl d' else 1.6))
            ex[c].append(ev(a0 + 28 * dist(site, p), 1.0 if c in ('HRA', 'Abl d') or c.startswith('CS') else 0.5, 1.0))
    s = 620
    v_site = s + 10 + 30 * dist(POS['RVA'], site)
    a0 = v_site + 32
    cal.append((s, round(a0), 'Abl d', f'estímulo-A {round(a0 - s)}'))
    return {'win': (60, 1560), 'pxms': 0.52, 'beats': beats, 'atr': atr, 'spikes': spikes, 'pace_ch': 'RVA', 'extra': ex,
            'custom': CH, 'channels': CH, 'cal': cal, 'marks': [(s, 'RVA', 'S')], 'seed': 9,
            'title': f'{n} · estimulación ventricular desde el ápex del VD',
            'src': f'didáctico. Conducción VA solo por la vía: A más precoz en el Abl d ({abl}); el resto, con la distancia.'}


if __name__ == '__main__':
    os.makedirs(TMP, exist_ok=True)
    for f in os.listdir(TMP):
        if f.endswith(('.svg', '.png')):
            os.remove(os.path.join(TMP, f))
    for k in LOC:
        render(sinusal(k), os.path.join(TMP, k + '_a.svg'))
        render(estimulacion(k), os.path.join(TMP, k + '_b.svg'))
    subprocess.run(['node', os.path.join(D, 'png.js'), TMP], check=True, stdout=subprocess.DEVNULL)
    for k in LOC:
        ims = [Image.open(os.path.join(TMP, k + s + '.png')) for s in ('_a', '_b')]
        w = max(i.width for i in ims)
        c = Image.new('RGB', (w, sum(i.height for i in ims) + 16), 'white')
        c.paste(ims[0], (0, 0)); c.paste(ims[1], (0, ims[0].height + 16))
        c.convert('L').save(os.path.join(OUT, 'poli_' + k + '.png'), optimize=True)
    print(len(LOC), 'registros')
