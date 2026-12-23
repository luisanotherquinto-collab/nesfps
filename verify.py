#!/usr/bin/env python3
"""Prueba una ROM en Mesen 2 sin ventana: tiempos de VBlank/HBlank, un bot que recorre el mapa y combate.
  python verify.py out/DOOM1_E1M1.nes [--mesen ruta/a/Mesen] [--frames 6000]
Necesita el .sym y el .nav.json (convertir con --preview) y que Mesen tenga permitido el acceso a archivos desde Lua."""
import argparse, collections, json, os, shutil, subprocess, sys, tempfile

LUA = r'''
local f,mt=0,emu.memType.nesDebug local function rd(a) return emu.read(a,mt) end
local P={@PATH} local g,inp,shotn,lost=1,{},0,0 local log=io.open("@DIR/log.txt","w")
local vb,ir,lo,hi,views,lastv,vt,bad=0,0,999,0,0,-1,0,0 local seen={}
local function line() local z=emu.getState() return z["ppu.scanline"] end
emu.addEventCallback(function() emu.setInput(rd($ontitle)==1 and {start=f>90 and f%20>10} or inp,0) end, emu.eventType.inputPolled)
emu.addMemoryCallback(function() if rd($ontitle)==1 then return end local l=line() if l<241 then l=l+262 end if l>vb then vb=l end end, emu.callbackType.exec, $nmiend)
emu.addMemoryCallback(function() if rd($ontitle)==1 or f<150 then return end local l=line() if l<241 and l>ir then ir=l end end, emu.callbackType.exec, $irq__x)
emu.addMemoryCallback(function(a,v) local z=emu.getState() local l,d=z["ppu.scanline"],z["ppu.cycle"]
 if f>150 and l>20 and l<150 and v>1 then if d<lo then lo=d end if d>hi then hi=d end end end, emu.callbackType.write, 0x5130)
local function shot(n) local h=io.open(string.format("@DIR/%s.png",n),"wb") h:write(emu.takeScreenshot()) h:close() end
local function step() f=f+1 inp={}
 if f==80 then shot("s000") end
 if rd($ontitle)==1 or f<130 then return end
 if @GOD then emu.write($hp,100,mt) emu.write($ammo,50,mt) end
 local x,y=rd($xh)+rd($xl)/256,rd($yh)+rd($yl)/256 local ang=rd($angh)*256+rd($angl)
 if x>255.5 then x=x-256 end if y>255.5 then y=y-256 end
 local c=rd($cell)+rd($cell+1)*256 if not seen[c] then seen[c]=true views=views+1 end
 local tx,ty,shoot,tk=nil,nil,false,0
 if @FIGHT then local bd=99 for i=0,5 do local s=rd($est+i) if s>=1 and s<=4 then
   local ex,ey=rd($exh+i)+rd($exl+i)/256,rd($eyh+i)+rd($eyl+i)/256 local d=math.sqrt((ex-x)^2+(ey-y)^2)
   local z=emu.read(($B_DEP+c//64)*8192+(c%64)*128+rd($ea+i),emu.memType.nesPrgRom)
   if d<bd and d<9 and z>=rd($ed+i) then bd=d tx=ex ty=ey tk=i shoot=true end end end end
 local w=P[g]
 if w and math.abs(x-w[3])<0.5 and math.abs(y-w[4])<0.5 then g=g+1 lost=0 w=P[g] end
 lost=lost+1 if lost>400 and w then log:write("atorado en punto "..g.." pos "..x..","..y.." meta "..w[3]..","..w[4].."\n") lost=0 g=g+1 bad=bad+1 emu.write($xh,w[3],mt) emu.write($yh,w[4],mt) emu.write($xl,0,mt) emu.write($yl,0,mt) emu.write($vgx,w[3],mt) emu.write($vgy,w[4],mt) end
 if not tx and w then tx=w[1] ty=w[2] shoot=false end
 if shoot then lost=lost-1 end
 if tx then local want=(-math.atan(ty-y,tx-x)/(2*math.pi)*1024)%1024 local d=(want-ang+512)%1024-512 if shoot then d=(rd($erl+tk)+rd($erh+tk)*256-128+512)%1024-512 end
  if d>14 then inp.right=true elseif d<-14 then inp.left=true end
  if shoot then if math.abs(d)<30 then inp.a=f%14<3 end else if math.abs(d)<60 then inp.up=true end end end
 if f%@EVERY==0 then shotn=shotn+1 shot(string.format("s%03d",shotn)) end
 if f>=@N or not P[g] then
  log:write(string.format("puntos %d/%d, atorado %d, vistas distintas %d, VBlank termina linea %d (max 260), copia ExRAM linea %d (max 235), cambio $5130 puntos %d-%d (257-319), bajas %d, oleada %d, vida %d, cuadros %d\n",g-1,#P,bad,views,vb,ir,lo,hi,rd($kills),rd($wave),rd($hp),f)) log:close() emu.stop(0) end
end
emu.addEventCallback(function() local ok,e=pcall(step) if not ok then log:write('error lua: '..tostring(e)..'\n') log:close() emu.stop(1) end end, emu.eventType.endFrame)
'''


def path(N, hops):
    """recorre el mapa visitando siempre la celda no vista mas cercana, de lejos a cerca"""
    nav = N['nav']; cur = N['start']; seen = {cur}; r = []; D = ((1, 0), (0, 1), (-1, 0), (0, -1)); C = N['cells']
    while len(r) < hops:
        pr = {cur: None}; Q = collections.deque([cur]); t = None; o = []
        while Q:
            i = Q.popleft()
            if i not in seen: o.append(i)
            if len(o) > 60: break
            for d, j in nav[i]:
                if j not in pr: pr[j] = (i, d); Q.append(j)
        if not o: break
        t = o[-1]; w = []
        while pr[t]: w.append((pr[t][0], pr[t][1], t)); t = pr[t][0]
        for a, d, b in w[::-1]: r.append((C[a][0] + D[d][0], C[a][1] + D[d][1], *C[b])); seen.add(b); cur = b
    return r[:hops]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('rom'); p.add_argument('--mesen', default=os.environ.get('MESEN', 'Mesen')); p.add_argument('--frames', type=int, default=6000)
    p.add_argument('--fight', action='store_true'); p.add_argument('--mortal', action='store_true'); p.add_argument('--shots', type=int, default=16); a = p.parse_args(); b = os.path.splitext(a.rom)[0]
    sym = {k: int(v, 16) for v, k in (l.split() for l in open(b + '.sym'))}; N = json.load(open(b + '.nav.json')); d = tempfile.mkdtemp().replace('\\', '/'); lua = LUA.replace('@PATH', ','.join('{%d,%d,%d,%d}' % q for q in path(N, a.frames // 5)))
    for k, v in (('@DIR', d), ('@FIGHT', str(a.fight).lower()), ('@GOD', str(not a.mortal).lower()), ('@EVERY', str(max(1, a.frames // a.shots))), ('@N', str(a.frames))): lua = lua.replace(k, v)
    import re
    lua = re.sub(r'\$([a-zA-Z]\w*)', lambda m: str(sym[m[1]]), lua); open(d + '/t.lua', 'w').write(lua)
    with open(d + '/out.txt', 'w') as o:
        try: subprocess.run([a.mesen, '--testrunner', os.path.abspath(a.rom), d + '/t.lua', '--timeout=%d' % (a.frames // 40 + 20)], stdout=o, stderr=subprocess.STDOUT, timeout=a.frames // 40 + 40)
        except subprocess.TimeoutExpired: print('Mesen no termino a tiempo')
    q = open(d + '/log.txt').read() if os.path.exists(d + '/log.txt') else ''; print(q or open(d + '/out.txt', errors='replace').read()[:3000])
    from PIL import Image
    s = [Image.open(f'{d}/{x}').convert('RGB') for x in sorted(os.listdir(d)) if x.endswith('.png')]
    if s:
        w, h = s[0].size; o = Image.new('RGB', (4 * w, -(-len(s) // 4) * h))
        for i, q in enumerate(s): o.paste(q, (i % 4 * w, i // 4 * h))
        f = b + ('_combate' if a.fight else '_recorrido') + '.png'; o.save(f); print('capturas ->', f)
    shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__': main()
