// AudioWorklet processors for the interview call.
//  capture: mic (any device rate) -> 20 ms frames of mono 16 kHz Float32 -> main thread
//  player : PCM16 24 kHz chunks from the server -> gap-free playback, instant flush on barge-in

class CaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 16000;   // device rate -> 16 kHz
    this.pos = 0;                       // fractional read position into the input stream
    this.carry = new Float32Array(0);
    this.frame = new Float32Array(320); // 20 ms @ 16 kHz
    this.fill = 0;
  }
  process(inputs) {
    const input = inputs[0] && inputs[0][0];
    if (!input) return true;
    // join leftover + new block, then resample with box-filter averaging (cheap anti-alias)
    const buf = new Float32Array(this.carry.length + input.length);
    buf.set(this.carry); buf.set(input, this.carry.length);
    let p = this.pos;
    while (p + this.ratio <= buf.length) {
      const start = Math.floor(p), end = Math.max(start + 1, Math.floor(p + this.ratio));
      let sum = 0;
      for (let i = start; i < end; i++) sum += buf[i];
      this.frame[this.fill++] = sum / (end - start);
      if (this.fill === this.frame.length) {
        this.port.postMessage(this.frame.slice(0));
        this.fill = 0;
      }
      p += this.ratio;
    }
    const keep = Math.floor(p);
    this.carry = buf.slice(keep);
    this.pos = p - keep;
    return true;
  }
}

class PlayerProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.queue = [];
    this.offset = 0;
    this.playing = false;
    this.levelAcc = 0; this.levelN = 0; this.tick = 0;
    this.port.onmessage = (e) => {
      const msg = e.data;
      if (msg === 'flush') { this.queue = []; this.offset = 0; return; }
      // Int16 PCM -> Float32
      const pcm = new Int16Array(msg);
      const f = new Float32Array(pcm.length);
      for (let i = 0; i < pcm.length; i++) f[i] = pcm[i] / 32768;
      this.queue.push(f);
    };
  }
  process(_inputs, outputs) {
    const out = outputs[0][0];
    let i = 0;
    while (i < out.length && this.queue.length) {
      const head = this.queue[0];
      const n = Math.min(out.length - i, head.length - this.offset);
      out.set(head.subarray(this.offset, this.offset + n), i);
      i += n; this.offset += n;
      if (this.offset >= head.length) { this.queue.shift(); this.offset = 0; }
    }
    if (i < out.length) out.fill(0, i);
    let s = 0;
    for (let k = 0; k < out.length; k++) s += out[k] * out[k];
    this.levelAcc += s; this.levelN += out.length;
    const active = this.queue.length > 0 || i > 0 && s > 0;
    if (++this.tick % 4 === 0) {           // ~ every 20 ms
      this.port.postMessage({ level: Math.sqrt(this.levelAcc / Math.max(1, this.levelN)), active });
      this.levelAcc = 0; this.levelN = 0;
    }
    if (this.playing && !active) this.port.postMessage({ drained: true });
    this.playing = active;
    return true;
  }
}

registerProcessor('capture', CaptureProcessor);
registerProcessor('player', PlayerProcessor);
