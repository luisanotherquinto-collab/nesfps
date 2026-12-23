"""Small two-pass 6502 assembler (ca65-flavoured) for CINDERVAULT."""
import re
OPS = {}
def _d(mn, **m):
    for k, v in m.items(): OPS[(mn, k)] = v
for mn, b in (('ora',0x00),('and',0x20),('eor',0x40),('adc',0x60),('sta',0x80),('lda',0xA0),('cmp',0xC0),('sbc',0xE0)):
    _d(mn, izx=b+1, zp=b+5, imm=b+9, abs=b+13, izy=b+0x11, zpx=b+0x15, aby=b+0x19, abx=b+0x1D)
del OPS[('sta','imm')]
for mn, b in (('asl',0x00),('rol',0x20),('lsr',0x40),('ror',0x60)): _d(mn, zp=b+6, imp=b+10, abs=b+14, zpx=b+0x16, abx=b+0x1E)
for mn, b in (('dec',0xC0),('inc',0xE0)): _d(mn, zp=b+6, abs=b+14, zpx=b+0x16, abx=b+0x1E)
_d('stx',zp=0x86,abs=0x8E,zpy=0x96); _d('ldx',imm=0xA2,zp=0xA6,abs=0xAE,zpy=0xB6,aby=0xBE)
_d('sty',zp=0x84,abs=0x8C,zpx=0x94); _d('ldy',imm=0xA0,zp=0xA4,abs=0xAC,zpx=0xB4,abx=0xBC)
_d('cpx',imm=0xE0,zp=0xE4,abs=0xEC); _d('cpy',imm=0xC0,zp=0xC4,abs=0xCC); _d('bit',zp=0x24,abs=0x2C)
_d('jmp',abs=0x4C,ind=0x6C); _d('jsr',abs=0x20)
for n, c in dict(brk=0,php=8,clc=0x18,plp=0x28,sec=0x38,rti=0x40,pha=0x48,cli=0x58,rts=0x60,pla=0x68,sei=0x78,dey=0x88,txa=0x8A,tya=0x98,txs=0x9A,tay=0xA8,tax=0xAA,clv=0xB8,tsx=0xBA,iny=0xC8,dex=0xCA,cld=0xD8,inx=0xE8,nop=0xEA,sed=0xF8).items(): _d(n, imp=c)
BR = dict(bpl=0x10,bmi=0x30,bvc=0x50,bvs=0x70,bcc=0x90,bcs=0xB0,bne=0xD0,beq=0xF0)
class Asm:
    def __init__(s, syms=None): s.sym = dict(syms or {}); s.code = {}; s.zp = 0x10; s.bss = 0x300
    def ev(s, e, pc, final):
        e = e.strip()
        lohi = None
        if e[:1] in '<>' : lohi, e = e[0], e[1:]
        e = re.sub(r'\$([0-9A-Fa-f]+)', r'0x\1', e); e = re.sub(r'%([01]+)', r'0b\1', e); e = re.sub(r"'(.)'", lambda m: str(ord(m[1])), e)
        e = re.sub(r'@(\w+)', lambda m: s.scope + '__' + m[1], e); e = re.sub(r'(^|[-+*/(,\s])\*(?=$|[-+])', r'\1_PC', e)
        try: r = eval(e, {'__builtins__': {}}, {**s.sym, '_PC': pc})
        except NameError as x:
            if final: raise SyntaxError(f'{x} in {s.where}')
            return None
        r = int(r)
        return r & 255 if lohi == '<' else (r >> 8) & 255 if lohi == '>' else r
    def run(s, text, org, size):
        lines = []
        for n, l in enumerate(text.split('\n'), 1):
            l = re.sub(r";(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$).*", '', l).rstrip()
            if l.strip(): lines.append((n, l))
        zp0, bss0 = s.zp, s.bss; long = set(); INV = {0x10:0x30,0x30:0x10,0x50:0x70,0x70:0x50,0x90:0xB0,0xB0:0x90,0xD0:0xF0,0xF0:0xD0}
        for final in [0] * 12 + [1]:
            pc = org; out = bytearray(); s.scope = ''; s.zp, s.bss = zp0, bss0
            for n, l in lines:
                s.where = f'line {n}: {l.strip()}'
                l = l.strip()
                while (m := re.match(r'(@?\w+):\s*(.*)$', l)):
                    k = m[1]
                    if k[0] == '@': k = s.scope + '__' + k[1:]
                    else: s.scope = k
                    if final and s.sym.get(k) != pc: raise SyntaxError(f'phase {k} {s.where}')
                    s.sym[k] = pc; l = m[2]
                if not l: continue
                if (m := re.match(r'(\w+)\s*=\s*(.+)$', l)):
                    r = s.ev(m[2], pc, final)
                    if r is not None: s.sym[m[1]] = r
                    continue
                w = l.split(None, 1); op = w[0].lower(); a = w[1].strip() if len(w) > 1 else ''
                b = None
                if op == '.zp' or op == '.bss':
                    for it in a.split(','):
                        q = it.split(); z = int(q[1]) if len(q) > 1 else 1
                        if op == '.zp': s.sym[q[0]] = s.zp; s.zp += z; assert s.zp <= 256
                        else: s.sym[q[0]] = s.bss; s.bss += z; assert s.bss <= 0x800
                    continue
                if op == '.byte':
                    b = bytearray()
                    for it in re.findall(r'"[^"]*"|[^,]+', a):
                        it = it.strip()
                        if it[0] == '"': b += bytes(ord(c) for c in it[1:-1])
                        else: v = s.ev(it, pc, final); b.append((v or 0) & 255)
                elif op == '.word':
                    b = bytearray()
                    for it in a.split(','): v = s.ev(it, pc, final) or 0; b += bytes((v & 255, v >> 8 & 255))
                elif op in BR:
                    t = s.ev(a, pc, final); d = 0 if t is None else t - pc - 2
                    if final and n not in long and not -128 <= d <= 127: raise SyntaxError(f'branch range {d} {s.where}')
                    if t is not None and not final and not -120 <= d <= 120: long.add(n)
                    t = t or 0
                    b = bytes((INV[BR[op]], 3, 0x4C, t & 255, t >> 8 & 255)) if n in long else bytes((BR[op], d & 255))
                else:
                    if a in ('', 'a', 'A'): mode, x = 'imp', None
                    elif a[0] == '#': mode, x = 'imm', a[1:]
                    elif (m := re.match(r'\((.+),\s*[xX]\)$', a)): mode, x = 'izx', m[1]
                    elif (m := re.match(r'\((.+)\),\s*[yY]$', a)): mode, x = 'izy', m[1]
                    elif op == 'jmp' and a[0] == '(' : mode, x = 'ind', a[1:-1]
                    elif (m := re.match(r'(.+),\s*([xyXY])$', a)): mode, x = 'ab' + m[2].lower(), m[1]
                    else: mode, x = 'abs', a
                    v = s.ev(x, pc, final) if x else None
                    if mode in ('abs', 'abx', 'aby') and v is not None and 0 <= v < 256 and (op, {'abs':'zp','abx':'zpx','aby':'zpy'}[mode]) in OPS: mode = {'abs':'zp','abx':'zpx','aby':'zpy'}[mode]
                    if (op, mode) not in OPS: raise SyntaxError(f'bad op {op} {mode} {s.where}')
                    c = OPS[(op, mode)]; v = v or 0
                    b = bytes((c,)) if mode == 'imp' else bytes((c, v & 255)) if mode in ('imm','izx','izy','zp','zpx','zpy') else bytes((c, v & 255, v >> 8 & 255))
                out += b; pc += len(b)
        if len(out) > size: raise SyntaxError(f'overflow {len(out)} > {size}')
        s.used = len(out)
        return bytes(out) + bytes(size - len(out))
