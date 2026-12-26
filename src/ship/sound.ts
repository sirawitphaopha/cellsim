/** แตรเรือสองเสียงกับเสียงคลิกของปุ่ม สร้างเสียงเองไม่ต้องโหลดไฟล์ */
export class Sound {
  private ctx: AudioContext | null = null;
  private horn: GainNode | null = null;

  private open(): AudioContext {
    this.ctx ??= new AudioContext();
    void this.ctx.resume();
    return this.ctx;
  }

  click(): void {
    const c = this.open();
    const [o, g] = [c.createOscillator(), c.createGain()];
    o.type = "square";
    o.frequency.setValueAtTime(1500, c.currentTime);
    o.frequency.exponentialRampToValueAtTime(240, c.currentTime + 0.025);
    g.gain.setValueAtTime(0.05, c.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + 0.05);
    o.connect(g).connect(c.destination);
    o.start();
    o.stop(c.currentTime + 0.06);
  }

  blow(on: boolean): void {
    if (!on) {
      if (this.horn && this.ctx) this.horn.gain.setTargetAtTime(0, this.ctx.currentTime, 0.08);
      return;
    }
    const c = this.open();
    if (!this.horn) {
      this.horn = c.createGain();
      this.horn.gain.value = 0;
      const low = c.createBiquadFilter();
      low.type = "lowpass";
      low.frequency.value = 900;
      for (const f of [146, 185, 220]) {
        const o = c.createOscillator();
        o.type = "sawtooth";
        o.frequency.value = f;
        o.connect(low);
        o.start();
      }
      low.connect(this.horn).connect(c.destination);
    }
    this.horn.gain.setTargetAtTime(0.07, c.currentTime, 0.05);
  }

  dispose(): void {
    void this.ctx?.close();
  }
}
