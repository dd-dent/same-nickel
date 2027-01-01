#!/usr/bin/env python3
"""pageheat: how hard does a web page work this Mac's graphics chip? No sudo, standard library only.

  python3 pageheat.py                          what the Mac is doing right now, for 10 seconds
  python3 pageheat.py URL [URL ...]            open each page in its own throwaway headless Chrome and weigh it
  options: --secs 20 --settle 8 --rounds 2 --size 1600x1000 --ask 'JS that gives a running count of frames'

Two readings, and what each stands for:
  watts   the chip's own energy counter for its graphics part (IOReport "Energy Model"), whole Mac, minus a blank page.
          This is the heat. It counts everything on screen, so leave the Mac alone while it runs.
  busy %  time the page's own Chrome kept the graphics part occupied (ioreg accumulatedGPUTime), that Chrome only.
          Not heat: a chip at low clock can be 90 % busy and cool.
Headless means no window and about 60 frames a second, so a 120 Hz screen can run hotter than this says.
1 smoke = 15 kJ. Apple documents neither counter; a macOS update may break them. A reading that fails says so, never 0.
"""
import argparse, base64, ctypes as C, json, os, re, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


class Energy:
    """Joules since the last look, by part of the chip."""
    SCALE = {'J': 1.0, 'mJ': 1e-3, 'uJ': 1e-6, 'nJ': 1e-9}

    def __init__(self):
        cf = self.cf = C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
        io = self.io = C.CDLL('/usr/lib/libIOReport.dylib')
        P = C.c_void_p
        def sig(lib, name, res, *args):
            f = getattr(lib, name); f.restype, f.argtypes = res, list(args); return f
        self._str = sig(cf, 'CFStringCreateWithCString', P, P, C.c_char_p, C.c_uint32)
        self._get = sig(cf, 'CFStringGetCString', C.c_bool, P, C.c_char_p, C.c_long, C.c_uint32)
        self._key = sig(cf, 'CFDictionaryGetValue', P, P, P)
        self._len = sig(cf, 'CFArrayGetCount', C.c_long, P)
        self._at = sig(cf, 'CFArrayGetValueAtIndex', P, P, C.c_long)
        self._free = sig(cf, 'CFRelease', None, P)
        group = sig(io, 'IOReportCopyChannelsInGroup', P, P, P, C.c_uint64, C.c_uint64, C.c_uint64)
        sub = sig(io, 'IOReportCreateSubscription', P, P, P, C.POINTER(P), C.c_uint64, P)
        self._sample = sig(io, 'IOReportCreateSamples', P, P, P, P)
        self._delta = sig(io, 'IOReportCreateSamplesDelta', P, P, P, P)
        self._name = sig(io, 'IOReportChannelGetChannelName', P, P)
        self._unit = sig(io, 'IOReportChannelGetUnitLabel', P, P)
        self._value = sig(io, 'IOReportSimpleGetIntegerValue', C.c_int64, P, C.c_int32)
        found = group(self.s('Energy Model'), None, 0, 0, 0)
        if not found: raise RuntimeError('no "Energy Model" counters on this Mac')
        self.chans = P()
        self.sub = sub(None, found, C.byref(self.chans), 0, None)
        if not self.sub: raise RuntimeError('the energy counters would not open')
        self.last = self._sample(self.sub, self.chans, None)

    def s(self, text): return self._str(None, text.encode(), 0x08000100)
    def text(self, ref):
        buf = C.create_string_buffer(256)
        return buf.value.decode().strip() if ref and self._get(ref, buf, 256, 0x08000100) else ''

    def joules(self):
        now = self._sample(self.sub, self.chans, None); d = self._delta(self.last, now, None)
        arr = self._key(d, self.s('IOReportChannels')); out = {}
        for i in range(self._len(arr)):
            c = self._at(arr, i); name, unit = self.text(self._name(c)), self.text(self._unit(c))
            if unit in self.SCALE: out[name] = out.get(name, 0) + self._value(c, 0) * self.SCALE[unit]
        self._free(self.last); self._free(d); self.last = now
        gpu = [out[k] for k in ('GPU Energy', 'GPU') if k in out]
        if not gpu: raise RuntimeError('no GPU energy counter; have: ' + ', '.join(sorted(out))[:300])
        return {'gpu': gpu[0], 'cpu': sum(v for k, v in out.items() if k.endswith('CPU Energy'))}


def gpu_ns():
    """Graphics time used so far, in ns, by process id."""
    txt = subprocess.run(['ioreg', '-r', '-c', 'AGXDeviceUserClient', '-d', '1', '-w', '0'], capture_output=True, text=True).stdout
    if 'accumulatedGPUTime' not in txt: raise RuntimeError('ioreg gives no accumulatedGPUTime here')
    out = {}
    for node in txt.split('+-o ')[1:]:
        who = re.search(r'"IOUserClientCreator" = "pid (\d+), ([^"]*)"', node)
        if who:
            k = (int(who[1]), who[2]); out[k] = out.get(k, 0) + sum(map(int, re.findall(r'"accumulatedGPUTime"=(\d+)', node)))
    return out


class Tab:
    """Just enough of Chrome's debugging socket to ask a page one question."""
    def __init__(self, ws):
        host, path = re.match(r'ws://([^/]+)(/.*)', ws).groups(); h, p = host.split(':')
        self.s = socket.create_connection((h, int(p)), 10); self.n = 0
        self.s.sendall(f'GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode())
        self.f = self.s.makefile('rb')
        if b'101' not in self.f.readline(): raise RuntimeError('Chrome refused the debugging socket')
        while self.f.readline() not in (b'\r\n', b''): pass
    def ask(self, js):
        self.n += 1; b = json.dumps({'id': self.n, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True}}).encode()
        mask = os.urandom(4); self.s.sendall(b'\x81' + (bytes([128 | len(b)]) if len(b) < 126 else b'\xfe' + struct.pack('>H', len(b))) + mask + bytes(x ^ mask[i & 3] for i, x in enumerate(b)))
        while True:
            n = self.f.read(2)[1] & 127
            if n == 126: n = struct.unpack('>H', self.f.read(2))[0]
            elif n == 127: n = struct.unpack('>Q', self.f.read(8))[0]
            m = json.loads(self.f.read(n))
            if m.get('id') == self.n: return m.get('result', {}).get('result', {}).get('value')


def weigh(url, a, energy):
    home = tempfile.mkdtemp(prefix='pageheat-'); w, h = a.size.split('x')
    p = subprocess.Popen([a.chrome, '--headless=new', f'--user-data-dir={home}', '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check',
                          '--force-device-scale-factor=2', f'--window-size={w},{h}', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(a.settle); port = open(home + '/DevToolsActivePort').readline().strip()
        tabs = [t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=5)) if t['type'] == 'page']
        tab = Tab(tabs[0]['webSocketDebuggerUrl']); blank = url == 'about:blank'; count = None if blank else a.ask
        mine = {int(l.split()[0]) for l in subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout.splitlines() if home in l} | {p.pid}
        f0 = tab.ask(count) if count else None; g0 = gpu_ns(); energy.joules(); t0 = time.monotonic()
        time.sleep(a.secs)
        j = energy.joules(); t = time.monotonic() - t0; g1 = gpu_ns(); f1 = tab.ask(count) if count else None
        ns = {k: v - g0.get(k, 0) for k, v in g1.items()}; own = sum(v for (pid, _), v in ns.items() if pid in mine)
        seen = any(pid in mine for pid, _ in g1)
        return {'gpu_w': j['gpu'] / t, 'cpu_w': j['cpu'] / t, 'busy': own / t / 1e7 if seen else None,
                'others': sum(v for (pid, _), v in ns.items() if pid not in mine) / t / 1e7, 'fps': (f1 - f0) / t if f0 is not None and f1 is not None else None}
    finally:
        p.terminate()
        try: p.wait(10)
        except subprocess.TimeoutExpired: p.kill()
        shutil.rmtree(home, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('urls', nargs='*'); ap.add_argument('--secs', type=float, default=None); ap.add_argument('--settle', type=float, default=8)
    ap.add_argument('--rounds', type=int, default=2); ap.add_argument('--size', default='1600x1000'); ap.add_argument('--ask'); ap.add_argument('--chrome', default=CHROME)
    a = ap.parse_args(); energy = Energy()
    if not a.urls:
        a.secs = a.secs or 10; g0 = gpu_ns(); energy.joules(); t0 = time.monotonic(); time.sleep(a.secs); j = energy.joules(); t = time.monotonic() - t0; g1 = gpu_ns()
        print(f"graphics {j['gpu'] / t:.2f} W, processor {j['cpu'] / t:.2f} W, whole Mac, {t:.0f} s")
        for (pid, who), ns in sorted(((k, v - g0.get(k, 0)) for k, v in g1.items()), key=lambda x: -x[1])[:6]:
            if ns > 0: print(f'  {ns / t / 1e7:5.1f} % busy  {who} ({pid})')
        return
    a.secs = a.secs or 20; runs = {}
    for r in range(a.rounds):                       # there and back again, so a warming Mac does not favour the first page
        for u in (['about:blank'] + a.urls)[::-1 if r % 2 else 1]:
            x = weigh(u, a, energy); runs.setdefault(u, []).append(x); print(json.dumps({'url': u, 'round': r, **{k: v and round(v, 2) for k, v in x.items()}}), flush=True)
    mean = lambda u, k: (lambda v: sum(v) / len(v) if v else None)([x[k] for x in runs[u] if x[k] is not None])
    base = mean('about:blank', 'gpu_w'); show = lambda v, f: '   ?' if v is None else format(v, f)
    print(f'\nblank page: {base:.2f} W graphics\n  watts over blank | spread | busy % | frames/s | smokes/hour | page')
    for u in a.urls:
        g = [x['gpu_w'] - base for x in runs[u]]; m = sum(g) / len(g)
        print(f"  {m:16.2f} | {max(g) - min(g):6.2f} | {show(mean(u, 'busy'), '6.1f')} | {show(mean(u, 'fps'), '8.1f')} | {m * 3600 / 15000:11.2f} | {u}")


if __name__ == '__main__':
    if sys.platform != 'darwin': sys.exit('pageheat reads a Mac\'s own counters, so it runs on a Mac only.')
    main()
