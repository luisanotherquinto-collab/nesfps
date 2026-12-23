"""Menu para elegir que nivel se convierte: ventana con lista y plano del mapa, o version de consola si no hay ventana."""
import os, queue, re, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import games

# colores de la paleta de la NES
BG, PANEL, LINE, INK, DIM, RED, GOLD, GREEN, BLUE = '#14120F', '#211D18', '#4F4F4F', '#F7D8A5', '#ADADAD', '#B53120', '#EA9E22', '#5CE430', '#64B0FF'
STEPS = (('rejilla:', 6), ('exposicion', 8), ('panoramas', 0), ('paletas', 30), ('biblioteca', 50), ('listas', 55), ('monstruos:', 93), ('deathmatch:', 93), ('sprites', 95), ('musica', 96), ('codigo', 98), ('LISTO', 100))


def cmd(files, maps, pos, prev, dm=False, frags=10): return [sys.executable, '-u', os.path.join(HERE, 'nesfps.py')] + files + maps + ['--positions', str(pos)] + (['--preview'] if prev else []) + (['--dm', '--frags', str(frags)] if dm else [])


def console(files):
    """menu de texto"""
    if not files:
        f = input('Archivo o carpeta del juego (WAD, PAK, GRP, carpeta valve de Half-Life, carpeta/ZIP de LameDuke): ').strip().strip('"').strip("'")
        if not f: return
        files = [f]
        if f.lower().endswith('.wad'):
            p = input('PWAD encima (Enter = ninguno): ').strip().strip('"').strip("'")
            if p: files.append(p)
    g = games.load(files); M = g.maps(); print('\n' + g.title + '\n')
    for i, (m, t) in enumerate(M): print(f'  {i + 1:3}. {m:16} {t}')
    r = input('\nNumeros o nombres de los niveles (ej. 1 3 5-7, o todos; Enter = salir): ').split()
    if not r: return
    if [x.lower() for x in r] in (['todos'], ['all']): S = [m for m, _ in M]
    else:
        S = []; N = {m.upper(): m for m, _ in M}
        for x in r:
            k = re.fullmatch(r'(\d+)-(\d+)', x)
            if x.upper() in N: S.append(N[x.upper()])
            elif k: S += [M[i - 1][0] for i in range(int(k[1]), int(k[2]) + 1) if 0 < i <= len(M)]
            elif x.isdigit() and 0 < int(x) <= len(M): S.append(M[int(x) - 1][0])
            else: print('No existe:', x)
    if S:
        d = input('Modo: 1 = un jugador, 2 = deathmatch para dos (Enter = 1): ').strip() == '2'; raise SystemExit(subprocess.call(cmd(files, list(dict.fromkeys(S)), 900, False, d)))


class Win:
    def __init__(s, files):
        import tkinter as tk
        from tkinter import ttk
        s.tk = tk; R = s.r = tk.Tk(); R.title('nesfps: elige un nivel'); R.configure(bg=BG); R.geometry('1060x700'); R.minsize(860, 560); s.g = None; s.files = []; s.M = []; s.mark = set(); s.p = None; s.q = queue.Queue(); s.rom = None; s.plans = {}
        mono = 'Consolas' if os.name == 'nt' else 'DejaVu Sans Mono'; s.f, s.fb, s.fs, s.fl = (mono, 11), (mono, 11, 'bold'), (mono, 9), (mono, 15, 'bold')
        B = lambda p, t, c, col=PANEL, ink=INK: tk.Button(p, text=t, command=c, bg=col, fg=ink, activebackground=GOLD, activeforeground=BG, disabledforeground='#6b655c', relief='flat', bd=0, padx=14, pady=7, font=s.fb, cursor='hand2', highlightthickness=2, highlightbackground=BG, highlightcolor=GOLD)
        top = tk.Frame(R, bg=BG); top.pack(fill='x', padx=16, pady=(14, 8)); s.t = tk.Label(top, text='Abre un juego para ver sus niveles', bg=BG, fg=INK, font=s.fl, anchor='w'); s.t.pack(side='left', fill='x', expand=True)
        B(top, 'Abrir carpeta', s.odir).pack(side='right'); B(top, 'Abrir archivo', s.ofile, GOLD, BG).pack(side='right', padx=6)
        # abajo primero, para que la lista no lo empuje fuera
        bot = tk.Frame(R, bg=BG); bot.pack(side='bottom', fill='x', padx=16, pady=(8, 14)); s.go = B(bot, 'Convertir', s.start, RED, '#FFFEFF'); s.go.pack(side='right'); s.play = B(bot, 'Jugar', s.run); s.play.pack(side='right', padx=6); B(bot, 'Ver carpeta', lambda: s.show(games.OUT)).pack(side='right')
        s.pos = tk.IntVar(value=900); s.prev = tk.BooleanVar(value=False); tk.Label(bot, text='Tamano', bg=BG, fg=DIM, font=s.f).pack(side='left')
        for t, v in (('completo', 900), ('mejor imagen', 500), ('prueba rapida', 120)): tk.Radiobutton(bot, text=t, value=v, variable=s.pos, bg=BG, fg=INK, selectcolor=PANEL, activebackground=BG, activeforeground=GOLD, font=s.f, highlightthickness=0).pack(side='left', padx=(8, 0))
        tk.Checkbutton(bot, text='PNG de revision', variable=s.prev, bg=BG, fg=INK, selectcolor=PANEL, activebackground=BG, activeforeground=GOLD, font=s.f, highlightthickness=0).pack(side='left', padx=(18, 0))
        md = tk.Frame(R, bg=BG); md.pack(side='bottom', fill='x', padx=16, pady=(8, 0)); s.dm = tk.BooleanVar(value=False); s.fr = tk.IntVar(value=10); tk.Label(md, text='Modo  ', bg=BG, fg=DIM, font=s.f).pack(side='left')
        for t, v in (('1 jugador', False), ('deathmatch, 2 jugadores en pantalla dividida', True)): tk.Radiobutton(md, text=t, value=v, variable=s.dm, command=s.draw, bg=BG, fg=INK, selectcolor=PANEL, activebackground=BG, activeforeground=GOLD, font=s.f, highlightthickness=0).pack(side='left', padx=(8, 0))
        tk.Label(md, text='   gana a los', bg=BG, fg=DIM, font=s.f).pack(side='left'); s.sp = tk.Spinbox(md, from_=1, to=99, textvariable=s.fr, width=3, bg=PANEL, fg=INK, insertbackground=INK, buttonbackground=PANEL, disabledbackground=BG, disabledforeground='#6b655c', relief='flat', font=s.f, justify='center'); s.sp.pack(side='left', padx=6); tk.Label(md, text='frags', bg=BG, fg=DIM, font=s.f).pack(side='left')
        pr = tk.Frame(R, bg=BG); pr.pack(side='bottom', fill='x', padx=16); s.st = tk.Label(pr, text='', bg=BG, fg=DIM, font=s.fs, anchor='w'); s.st.pack(fill='x', pady=(0, 4)); s.bar = tk.Canvas(pr, height=10, bg=PANEL, highlightthickness=0); s.bar.pack(fill='x')
        mid = tk.Frame(R, bg=BG); mid.pack(fill='both', expand=True, padx=16); left = tk.Frame(mid, bg=PANEL); left.pack(side='left', fill='y'); sb = tk.Scrollbar(left); sb.pack(side='right', fill='y')
        s.l = tk.Listbox(left, width=44, font=s.f, bg=PANEL, fg=INK, selectbackground=RED, selectforeground='#FFFEFF', activestyle='none', relief='flat', bd=0, highlightthickness=0, exportselection=False, yscrollcommand=sb.set); s.l.pack(side='left', fill='both', expand=True, padx=8, pady=8); sb.config(command=s.l.yview)
        right = tk.Frame(mid, bg=BG); right.pack(side='left', fill='both', expand=True, padx=(12, 0)); s.info = tk.Label(right, text='', bg=BG, fg=DIM, font=s.f, anchor='w', justify='left'); s.info.pack(side='bottom', fill='x', pady=(6, 6)); s.c = tk.Canvas(right, bg='#000000', highlightthickness=0); s.c.pack(fill='both', expand=True)
        s.l.bind('<<ListboxSelect>>', lambda e: s.draw()); s.l.bind('<space>', s.toggle); s.l.bind('<Double-Button-1>', lambda e: s.start()); s.l.bind('<Return>', lambda e: s.start()); s.c.bind('<Configure>', lambda e: s.draw()); R.bind('<Control-o>', lambda e: s.ofile()); R.bind('<Control-a>', s.all); R.protocol('WM_DELETE_WINDOW', s.close)
        s.play.config(state='disabled'); s.go.config(state='disabled'); s.draw(); R.after(100, s.pump)
        if files: s.open(files)

    # --- abrir
    def ofile(s):
        from tkinter import filedialog
        f = filedialog.askopenfilenames(title='Juego: WAD, PAK, GRP, BSP de Half-Life o ZIP', filetypes=[('Juegos', '*.wad *.pak *.grp *.zip *.map *.bsp *.pk3 *.WAD *.PAK *.GRP *.ZIP *.MAP *.BSP *.PK3'), ('Todos', '*.*')])
        if f:
            f = list(f)
            if s.g and s.g.kind == 'Half-Life' and all(p.lower().endswith(('.pk3', '.wad')) and open(p, 'rb').read(4) not in (b'IWAD', b'PWAD') for p in f): s.open(s.files + f); return      # FreeHL o texturas encima de lo abierto
            k = lambda p: (p.lower().endswith('.map'), open(p, 'rb').read(4) == b'PWAD'); f.sort(key=k)
            s.open((s.files[:1] if s.files and k(f[0]) != (False, False) else []) + f)          # un PWAD o MAP suelto va encima de lo que ya estaba abierto

    def odir(s):
        from tkinter import filedialog
        d = filedialog.askdirectory(title='Carpeta del juego (valve de Half-Life, LameDuke...)')
        if d: s.open([d])

    def open(s, files):
        s.say('Leyendo...'); s.r.update_idletasks()
        try: g = games.load(files); M = g.maps()
        except (SystemExit, Exception) as e: s.say(str(e) or repr(e), RED); return
        if not M: s.say('Ese archivo no trae niveles', RED); return
        s.g, s.M, s.files, s.mark, s.plans = g, M, files, set(), {}; s.t.config(text=g.title); s.fill(); s.l.selection_set(0); s.l.activate(0); s.l.focus_set(); s.go.config(state='normal'); s.draw(); s.say(f'{len(M)} niveles. Espacio marca varios, Enter convierte.')

    def fill(s):
        y = s.l.yview()[0]; s.l.delete(0, 'end')
        for m, t in s.M: s.l.insert('end', f'{"*" if m in s.mark else " "} {m:<{max(6, min(14, max(len(a) for a, _ in s.M)))}} {t}')
        s.l.yview_moveto(y)

    def cur(s): q = s.l.curselection(); return q[0] if q else 0

    def toggle(s, e=None):
        if not s.M: return 'break'
        i = s.cur(); m = s.M[i][0]; s.mark ^= {m}; s.fill(); j = min(i + 1, len(s.M) - 1); s.l.selection_clear(0, 'end'); s.l.selection_set(j); s.l.activate(j); s.l.see(j); s.draw(); return 'break'

    def all(s, e=None): s.mark = set() if len(s.mark) == len(s.M) else {m for m, _ in s.M}; i = s.cur(); s.fill(); s.l.selection_set(i); s.draw(); return 'break'
    def chosen(s): return [m for m, _ in s.M if m in s.mark] or ([s.M[s.cur()][0]] if s.M else [])

    # --- plano
    def draw(s):
        s.sp.config(state='normal' if s.dm.get() else 'disabled'); c = s.c; c.delete('all'); W, H = max(c.winfo_width(), 50), max(c.winfo_height(), 50)
        if not s.g:
            c.create_text(W / 2, H / 2, text='WAD de Doom\nPAK de Quake\nGRP de Duke Nukem 3D\ncarpeta valve de Half-Life\ncarpeta o ZIP de LameDuke', fill=DIM, font=s.f, justify='center'); return
        import numpy as np
        m, t = s.M[s.cur()]; n = len(s.chosen()); s.go.config(text='Detener' if s.p else f'Convertir {n}' if n > 1 else f'Convertir {m}')
        if m not in s.plans:
            try: s.plans[m] = s.g.plan(m)
            except (SystemExit, Exception): s.plans[m] = None
        P = s.plans[m]
        if not P: c.create_text(W / 2, H / 2, text='Este nivel usa un formato que no se puede convertir', fill=DIM, font=s.f); s.info.config(text=''); return
        a, solid, st, mon = P; X, Y = a[:, [0, 2]], a[:, [1, 3]]; x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max(); k = min((W - 40) / max(x1 - x0, 1), (H - 40) / max(y1 - y0, 1)); ox, oy = (W - (x1 - x0) * k) / 2, (H - (y1 - y0) * k) / 2; fx, fy = lambda x: ox + (x - x0) * k, lambda y: H - oy - (y - y0) * k
        for w in (False, True):
            for l in a[solid == w]: c.create_line(fx(l[0]), fy(l[1]), fx(l[2]), fy(l[3]), fill=INK if w else '#8A5A2B' if not solid.any() else LINE)
        for q in mon: c.create_rectangle(fx(q[0]) - 2, fy(q[1]) - 2, fx(q[0]) + 2, fy(q[1]) + 2, fill=RED, outline='')
        if st is not None: x, y = fx(st[0]), fy(st[1]); c.create_oval(x - 6, y - 6, x + 6, y + 6, outline=GREEN, width=3)
        out = os.path.exists(os.path.join(games.OUT, s.name(m))); s.info.config(text=f'{m}  {t}\n{len(mon)} monstruos (rojo), inicio (verde)' + ('\nYa tiene ROM en out' if out else ''))
        if not s.p: s.rom = os.path.join(games.OUT, s.name(m)) if out else s.rom; s.play.config(state='normal' if out else 'disabled')

    def name(s, m): return {'Doom': getattr(s.g, 'tag', ''), 'Quake': 'QUAKE', 'LameDuke': 'LAMEDUKE', 'Half-Life': 'HALFLIFE'}.get(s.g.kind, 'DUKE3D') + f'_{m}{"_DM" if s.dm.get() else ""}.nes'

    def frags(s):
        try: return min(99, max(1, int(s.fr.get())))
        except s.tk.TclError: return 10

    # --- convertir
    def start(s):
        if s.p: s.p.kill(); s.say('Detenido', GOLD); return
        M = s.chosen()
        if not M: return
        s.todo, s.done = M, 0; s.err = ''; s.p = subprocess.Popen(cmd(s.files, M, s.pos.get(), s.prev.get(), s.dm.get(), s.frags()), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', creationflags=0x08000000 if os.name == 'nt' else 0); s.go.config(text='Detener'); s.play.config(state='disabled'); s.prog(0); threading.Thread(target=s.read, args=(s.p,), daemon=True).start()

    def read(s, p):
        for l in p.stdout: s.q.put(l.rstrip())
        s.q.put(p.wait())

    def pump(s):
        while not s.q.empty():
            l = s.q.get()
            if isinstance(l, int):
                s.p = None; s.draw()
                if l == 0: s.say(f'Listo: {len(s.todo)} ROM en la carpeta out', GREEN); s.prog(100)
                elif l > 0 and not s.st.cget('text').startswith('Detenido'): s.say(s.err or 'No se pudo convertir', RED)
                continue
            if not l.strip(): continue
            if s.p: s.say(f'{s.todo[min(s.done, len(s.todo) - 1)]}: ' + re.sub(r'^\[\s*\d+s\]\s*', '', l)); s.err = l
            k = next(((n, v) for n, v in STEPS if n in l), None)
            if k:
                v = k[1]; q = re.search(r'panoramas (\d+)/(\d+)', l)
                if q: v = 8 + 20 * int(q[1]) / int(q[2])
                s.prog((s.done * 100 + v) / len(s.todo)); s.done += k[0] == 'LISTO'
                if k[0] == 'LISTO': s.rom = l.split('->')[-1].strip()
        s.r.after(120, s.pump)

    def prog(s, v): s.bar.delete('all'); s.bar.create_rectangle(0, 0, s.bar.winfo_width() * v / 100, 10, fill=GOLD if v < 100 else GREEN, outline='')
    def say(s, t, c=DIM): s.st.config(text=t[:160], fg='#FE8170' if c == RED else c)

    def show(s, p):
        os.makedirs(games.OUT, exist_ok=True)
        try:
            if os.name == 'nt': os.startfile(p)
            else: subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', p])
        except OSError as e: s.say(f'No se pudo abrir: {e}', RED)

    def run(s):
        m = os.environ.get('MESEN')
        if s.rom and os.path.exists(s.rom): subprocess.Popen([m, s.rom]) if m else s.show(s.rom)

    def close(s):
        if s.p: s.p.kill()
        s.r.destroy()


def main(files, text=False):
    if not text:
        try: w = Win(files)
        except Exception as e:                                       # sin tkinter o sin pantalla
            if 'TclError' not in type(e).__name__ and not isinstance(e, ImportError): raise
            print(f'(sin ventana: {e})')
        else: w.r.mainloop(); return
    try: console(files)
    except EOFError: print()


if __name__ == '__main__': main(sys.argv[1:])
