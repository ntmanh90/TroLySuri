// Phát một tiếng "ting" hai nốt bằng Web Audio (không cần file âm thanh).
// Trả về Promise resolve khi chuông đã reo xong, để đọc lời nhắc ngay sau đó.
export function playChime() {
  return new Promise((resolve) => {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return resolve();
      const ctx = new Ctx();
      const t0 = ctx.currentTime;
      // hai nốt: ting... ting (cao hơn)
      const notes = [
        { freq: 880, at: 0.0 },
        { freq: 1320, at: 0.16 },
      ];
      for (const n of notes) {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.value = n.freq;
        gain.gain.setValueAtTime(0.0001, t0 + n.at);
        gain.gain.exponentialRampToValueAtTime(0.8, t0 + n.at + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, t0 + n.at + 0.55);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(t0 + n.at);
        osc.stop(t0 + n.at + 0.6);
      }
      setTimeout(() => {
        ctx.close().catch(() => {});
        resolve();
      }, 850);
    } catch {
      resolve();
    }
  });
}

// Chuông gọi bé chú ý: phát file tieng_chuong.mp3 lặp lại trong durationMs (mặc định 10s).
// Trả về { stop } để dừng sớm khi bé bấm tắt lời nhắc.
export function playRing(durationMs = 10000) {
  try {
    const audio = new Audio("/audio/tieng_chuong.mp3");
    audio.loop = true;
    audio.volume = 1;
    let stopped = false;

    const stop = () => {
      if (stopped) return;
      stopped = true;
      clearTimeout(timer);
      try { audio.pause(); audio.currentTime = 0; } catch { /* noop */ }
    };

    const timer = setTimeout(stop, durationMs);
    audio.play().catch(() => {}); // chặn autoplay -> bỏ qua, vẫn đếm giờ

    return { stop };
  } catch {
    return { stop: () => {} };
  }
}
