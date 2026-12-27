// The least WebGL2 a photograph needs.
export function context(canvas) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!window.__plateTest });
  if (!gl) return null;
  gl.half = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float')); gl.getExtension('OES_texture_float_linear'); gl.getExtension('EXT_float_blend');
  return gl;
}
export function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(t); gl.shaderSource(s, '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n' + src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.split('\n').map((l, i) => i + 3 + ': ' + l).join('\n').slice(0, 6000));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), name = a.name.replace('[0]', ''); u[name] = { l: gl.getUniformLocation(p, a.name), t: a.type, n: a.size }; }
  const units = {}; let nu = 0;
  return {
    p, u, use(v = {}) {
      gl.useProgram(p); for (const k in v) this.set(k, v[k]); return this;
    }, set(k, x) {
      const q = u[k]; if (!q) return; const F = gl.FLOAT;
      if (q.t === gl.SAMPLER_2D) { const n = units[k] ?? (units[k] = nu++); gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, x.tex || x); gl.uniform1i(q.l, n); }
      else if (q.t === F) q.n > 1 ? gl.uniform1fv(q.l, x) : gl.uniform1f(q.l, x); else if (q.t === gl.FLOAT_VEC2) gl.uniform2fv(q.l, x); else if (q.t === gl.FLOAT_VEC3) gl.uniform3fv(q.l, x);
      else if (q.t === gl.FLOAT_VEC4) gl.uniform4fv(q.l, x); else if (q.t === gl.FLOAT_MAT4) gl.uniformMatrix4fv(q.l, false, x); else if (q.t === gl.FLOAT_MAT3) gl.uniformMatrix3fv(q.l, false, x); else gl.uniform1i(q.l, x);
    }
  };
}
export function mesh(gl, attrs, index, count) { // attrs: {loc: {data, size, div, dyn}}
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const buf = {};
  for (const loc in attrs) { const a = attrs[loc], b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, a.data, a.dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); gl.enableVertexAttribArray(+loc); gl.vertexAttribPointer(+loc, a.size, gl.FLOAT, false, 0, 0); if (a.div) gl.vertexAttribDivisor(+loc, a.div); buf[loc] = b; }
  let type = gl.UNSIGNED_SHORT; if (index) { const b = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b); if (index instanceof Uint32Array) type = gl.UNSIGNED_INT; gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW); }
  gl.bindVertexArray(null); const n = count ?? (index ? index.length : 0);
  return { vao, buf, n, draw(inst, mode = gl.TRIANGLES, cnt = n) { gl.bindVertexArray(vao); if (index) inst ? gl.drawElementsInstanced(mode, cnt, type, 0, inst) : gl.drawElements(mode, cnt, type, 0); else inst ? gl.drawArraysInstanced(mode, 0, cnt, inst) : gl.drawArrays(mode, 0, cnt); }, update(loc, d) { gl.bindBuffer(gl.ARRAY_BUFFER, buf[loc]); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d); } };
}
export function dataTex(gl, w, h, data = null) {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, w, h);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const t = { tex, w, h, rows(y, n, d) { gl.activeTexture(gl.TEXTURE15); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, w, n, gl.RGBA, gl.FLOAT, d); } }; if (data) t.rows(0, h, data); return t;
}
export function target(gl, w, h, { depth = false, samples = 0, fmt } = {}) {
  const F = fmt || (gl.half ? gl.RGBA16F : gl.RGBA8), tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texStorage2D(gl.TEXTURE_2D, 1, F, w, h);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const fbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0); let ms = null, rbs = [];
  if (samples) samples = Math.min(samples, Math.max(0, ...(gl.getInternalformatParameter(gl.RENDERBUFFER, F, gl.SAMPLES) || [0])));
  if (samples) { ms = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, ms); const c = gl.createRenderbuffer(); rbs.push(c); gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, F, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c); }
  if (depth) { const d = gl.createRenderbuffer(); rbs.push(d); gl.bindRenderbuffer(gl.RENDERBUFFER, d); samples ? gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h) : gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); }
  return { tex, w, h, samples, bind() { gl.bindFramebuffer(gl.FRAMEBUFFER, ms || fbo); gl.viewport(0, 0, w, h); }, resolve() { if (!ms) return; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, fbo); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); }, free() { gl.deleteTexture(tex); gl.deleteFramebuffer(fbo); ms && gl.deleteFramebuffer(ms); rbs.forEach(r => gl.deleteRenderbuffer(r)); } };
}
