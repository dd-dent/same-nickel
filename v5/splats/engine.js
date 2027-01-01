// Runs the passes of rock.wgsl + passes.wgsl. Knows nothing about the tape: it is handed one block of numbers a frame.
const REACH = 11, WORLD = 32, FINEST = 9;
const U_FLOATS = 16 + 4 * 22 + 4 * (12 + 6 + 16 + 16 + 48);

export async function start(canvas, opt = {}) {
  if (!navigator.gpu) throw new Error('This browser has no WebGPU.');
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw new Error('WebGPU is here, but it found no graphics card to use.');
  const device = await adapter.requestDevice();
  const small = opt.small;
  const ROOM = small ? 1 << 18 : 1 << 20, LEAVES = small ? 700000 : 4000000, SPLATS = small ? 600000 : 1900000, VOL = small ? 96 : 144, ANTS = 384;
  const errors = [];
  device.addEventListener('uncapturederror', e => { errors.push(e.error.message); opt.onerror?.(e.error.message); });
  device.lost.then(i => opt.onerror?.('The graphics card let go: ' + (i.message || i.reason)));
  const ctx = canvas.getContext('webgpu'), format = navigator.gpu.getPreferredCanvasFormat();
  ctx.configure({ device, format, alphaMode: 'opaque' });

  const here = new URL('.', import.meta.url);
  const get = async f => { const r = await fetch(new URL(f, here)); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.text(); };
  const [rock, passes] = await Promise.all([get('rock.wgsl'), get('passes.wgsl')]);
  const head = `const REACH = ${REACH}.0; const WORLD = ${WORLD}.0; const FINEST = ${FINEST}u; const ROOM = ${ROOM}u; const LEAVES = ${LEAVES}u; const SPLATS = ${SPLATS}u; const SUN = vec3f(3.5, 3.4, 3.2);\n`;
  const parts = passes.split('//CUT').map((c, i) => device.createShaderModule({ label: 'pass ' + i, code: head + rock + c }));
  const [mBake, mCells, mTurn, mEmit, mWalk, mDraw, mGlow, mShow] = parts;

  const S = GPUBufferUsage, buf = (label, size, usage) => device.createBuffer({ label, size, usage });
  const uni = buf('uniforms', Math.ceil(U_FLOATS / 4) * 16, S.UNIFORM | S.COPY_DST);
  const lists = [0, 1].map(i => buf('cells ' + i, ROOM * 8, S.STORAGE));
  const leaves = buf('leaves', LEAVES * 8, S.STORAGE), splats = buf('splats', SPLATS * 32, S.STORAGE);
  const counts = buf('counts', 32, S.STORAGE | S.COPY_SRC | S.COPY_DST), args = buf('args', 32, S.STORAGE | S.INDIRECT | S.COPY_DST);
  const ants = buf('ants', ANTS * 48, S.STORAGE), glows = buf('glows', 512 * 32, S.STORAGE | S.COPY_DST);
  const back = buf('read back', 32, S.COPY_DST | S.MAP_READ);
  const vol = device.createTexture({ size: [VOL, VOL, VOL], dimension: '3d', format: 'rgba16float', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.TEXTURE_BINDING });
  const linear = device.createSampler({ magFilter: 'linear', minFilter: 'linear' });

  const g0 = device.createBindGroupLayout({ entries: [{ binding: 0, visibility: 7, buffer: {} }] });
  const G0 = device.createBindGroup({ layout: g0, entries: [{ binding: 0, resource: { buffer: uni } }] });
  const C = GPUShaderStage.COMPUTE, V = GPUShaderStage.VERTEX, F = GPUShaderStage.FRAGMENT;
  const lay = (vis, kinds) => device.createBindGroupLayout({ entries: kinds.map((k, binding) => ({ binding, visibility: vis, ...k })) });
  const ro = { buffer: { type: 'read-only-storage' } }, rw = { buffer: { type: 'storage' } };
  const L = {
    bake: lay(C, [{ storageTexture: { format: 'rgba16float', viewDimension: '3d' } }]), cells: lay(C, [ro, rw, rw, rw]), turn: lay(C, [rw, rw]),
    emit: lay(C, [ro, rw, rw, { texture: { viewDimension: '3d' } }, { sampler: {} }, ro]), walk: lay(C, [rw]), draw: lay(V, [ro]), glow: lay(V, [ro]), show: lay(F, [{ texture: { sampleType: 'unfilterable-float' } }, { texture: { sampleType: 'unfilterable-float' } }]),
  };
  const pl = l => device.createPipelineLayout({ bindGroupLayouts: [g0, l] });
  const comp = (module, entryPoint, l) => device.createComputePipelineAsync({ label: entryPoint, layout: pl(l), compute: { module, entryPoint } });
  const strip = { topology: 'triangle-strip' };
  const add = { color: { srcFactor: 'one', dstFactor: 'one' }, alpha: { srcFactor: 'one', dstFactor: 'one' } };
  const depth = (write, compare) => ({ format: 'depth32float', depthWriteEnabled: write, depthCompare: compare });
  const ren = d => device.createRenderPipelineAsync(d);
  opt.onstep?.('compiling shaders');
  const [bake, root, halve, turn, turnLeaves, turnDraw, keep, again, emit, stand, walk, nearest, blend, shine, show] = await Promise.all([
    comp(mBake, 'bake', L.bake), comp(mCells, 'root', L.cells), comp(mCells, 'halve', L.cells), comp(mTurn, 'turn', L.turn), comp(mTurn, 'turn_leaves', L.turn), comp(mTurn, 'turn_draw', L.turn), comp(mTurn, 'keep', L.turn), comp(mTurn, 'again', L.turn),
    comp(mEmit, 'emit', L.emit), comp(mEmit, 'stand', L.emit), comp(mWalk, 'walk', L.walk),
    ren({ label: 'nearest', layout: pl(L.draw), vertex: { module: mDraw, entryPoint: 'nearest' }, fragment: { module: mDraw, entryPoint: 'mark', targets: [] }, primitive: strip, depthStencil: depth(true, 'greater') }),
    ren({ label: 'blend', layout: pl(L.draw), vertex: { module: mDraw, entryPoint: 'close' }, fragment: { module: mDraw, entryPoint: 'blend', targets: [{ format: 'rgba16float', blend: add }] }, primitive: strip, depthStencil: depth(false, 'greater-equal') }),
    ren({ label: 'glow', layout: pl(L.glow), vertex: { module: mGlow, entryPoint: 'halo' }, fragment: { module: mGlow, entryPoint: 'shine', targets: [{ format: 'rgba16float', blend: add }] }, primitive: strip, depthStencil: depth(false, 'greater-equal') }),
    ren({ label: 'show', layout: pl(L.show), vertex: { module: mShow, entryPoint: 'whole' }, fragment: { module: mShow, entryPoint: 'show', targets: [{ format }] }, primitive: { topology: 'triangle-list' } }),
  ]);
  const group = (l, ...r) => device.createBindGroup({ layout: l, entries: r.map((resource, binding) => ({ binding, resource: resource instanceof GPUBuffer ? { buffer: resource } : resource })) });
  const B = {
    bake: group(L.bake, vol.createView()), cells: [0, 1].map(i => group(L.cells, lists[i], lists[1 - i], leaves, counts)), turn: group(L.turn, counts, args),
    emit: group(L.emit, leaves, splats, counts, vol.createView(), linear, ants), walk: group(L.walk, ants), draw: group(L.draw, splats), glow: group(L.glow, glows),
  };
  let sums, light, z, BS, w = 0, h = 0;
  function size(nw, nh) {
    if (nw === w && nh === h) return;
    [sums, light, z].forEach(t => t?.destroy());
    w = canvas.width = nw; h = canvas.height = nh;
    const t = (format, usage) => device.createTexture({ size: [w, h], format, usage });
    const RT = GPUTextureUsage.RENDER_ATTACHMENT, TB = GPUTextureUsage.TEXTURE_BINDING;
    sums = t('rgba16float', RT | TB); light = t('rgba16float', RT | TB); z = t('depth32float', RT);
    BS = group(L.show, sums.createView(), light.createView());
  }
  let reading = false;
  const stats = { splats: 0, leaves: 0, most: 0, load: 0, ms: 0, msAnts: 0 };
  // `grow`: grow the rock's splats anew; if not, the last ones stay and only the ants are done again
  function frame(block, glow, nAnts, fresh, grow = true) {
    device.queue.writeBuffer(uni, 0, block);
    if (grow) device.queue.writeBuffer(counts, 0, new Uint32Array(8));
    if (glow.length) device.queue.writeBuffer(glows, 0, glow);
    const e = device.createCommandEncoder();
    const run = (pipe, bind, x, y = 1, zz = 1) => { const p = e.beginComputePass(); p.setPipeline(pipe); p.setBindGroup(0, G0); p.setBindGroup(1, bind); if (x === 'args') p.dispatchWorkgroupsIndirect(args, 0); else p.dispatchWorkgroups(x, y, zz); p.end(); };
    if (fresh) run(bake, B.bake, VOL / 4, VOL / 4, VOL / 4);
    if (grow) {
      run(root, B.cells[1], 16, 16, 16);
      for (let l = 0; l < FINEST; l++) { run(turn, B.turn, 1); run(halve, B.cells[l & 1], 'args'); }
      run(turnLeaves, B.turn, 1); run(emit, B.emit, 'args'); run(keep, B.turn, 1);
    } else run(again, B.turn, 1);
    if (nAnts) { run(walk, B.walk, ANTS / 16); run(stand, B.emit, 64, Math.ceil(nAnts / 64), 8); }
    run(turnDraw, B.turn, 1);
    const zv = z.createView();
    let p = e.beginRenderPass({ colorAttachments: [], depthStencilAttachment: { view: zv, depthClearValue: 0, depthLoadOp: 'clear', depthStoreOp: 'store' } });
    p.setBindGroup(0, G0); p.setPipeline(nearest); p.setBindGroup(1, B.draw); p.drawIndirect(args, 16); p.end();
    p = e.beginRenderPass({ colorAttachments: [{ view: sums.createView(), clearValue: [0, 0, 0, 0], loadOp: 'clear', storeOp: 'store' }], depthStencilAttachment: { view: zv, depthLoadOp: 'load', depthStoreOp: 'store' } });
    p.setBindGroup(0, G0); p.setPipeline(blend); p.setBindGroup(1, B.draw); p.drawIndirect(args, 16); p.end();
    p = e.beginRenderPass({ colorAttachments: [{ view: light.createView(), clearValue: [0, 0, 0, 0], loadOp: 'clear', storeOp: 'store' }], depthStencilAttachment: { view: zv, depthLoadOp: 'load', depthStoreOp: 'store' } });
    if (glow.length) { p.setBindGroup(0, G0); p.setPipeline(shine); p.setBindGroup(1, B.glow); p.draw(4, glow.length / 8); } p.end();
    p = e.beginRenderPass({ colorAttachments: [{ view: ctx.getCurrentTexture().createView(), loadOp: 'clear', storeOp: 'store' }] });
    p.setBindGroup(0, G0); p.setPipeline(show); p.setBindGroup(1, BS); p.draw(3); p.end();
    const read = !reading;
    if (read) e.copyBufferToBuffer(counts, 0, back, 0, 32);
    device.queue.submit([e.finish()]);
    if (read) {
      reading = true;
      back.mapAsync(GPUMapMode.READ).then(() => {
        const c = new Uint32Array(back.getMappedRange().slice(0)); back.unmap(); reading = false;
        stats.leaves = c[2]; stats.splats = Math.min(c[3], SPLATS); stats.most = c[4]; stats.load = Math.max(c[3] / SPLATS, c[2] / LEAVES, c[4] / ROOM);     // over 1: something had no room
      }, () => { reading = false; });
    }
    const t0 = performance.now();
    return device.queue.onSubmittedWorkDone().then(() => { stats[grow ? 'ms' : 'msAnts'] = performance.now() - t0; });
  }
  return { device, size, frame, stats, errors, ANTS, U_FLOATS };
}
