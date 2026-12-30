import { createWav } from './wav';

export async function startLiveCapture(onResult, onError) {
  const mic = await navigator.mediaDevices.getUserMedia({ audio: true });
  const context = new AudioContext();

  try {
    await context.audioWorklet.addModule('/pcm-capture.js');
    await context.resume();
  } catch (error) {
    mic.getTracks().forEach(track => track.stop());
    await context.close();
    throw error;
  }

  const source = context.createMediaStreamSource(mic);
  const node = new AudioWorkletNode(context, 'pcm-capture');
  const mute = context.createGain();
  mute.gain.value = 0;

  const rate = context.sampleRate;
  const silenceLimit = rate * 0.9;
  const maxLength = rate * 15;
  const preRollLimit = rate * 0.4;
  const voiceThreshold = 0.008;

  let preRoll = [];
  let preRollSize = 0;
  let chunks = [];
  let length = 0;
  let silence = 0;
  let speech = 0;
  let stopped = false;
  let failed = false;
  let processing = false;
  const queue = [];

  function release() {
    if (stopped) return;
    stopped = true;
    mic.getTracks().forEach(track => track.stop());
    node.disconnect();
    source.disconnect();
    mute.disconnect();
    context.close().catch(() => {});
  }

  function fail(message) {
    if (failed) return;
    failed = true;
    queue.length = 0;
    release();
    onError(message);
  }

  async function processQueue() {
    if (processing) return;
    processing = true;

    try {
      while (queue.length && !failed) {
        const formData = new FormData();
        formData.append('audio', queue.shift(), 'live.wav');

        const response = await fetch('/sermon/transcribe', {
          method: 'POST',
          body: formData
        });

        if (!response.ok) throw new Error('Transcription failed');
        const data = await response.json();
        if (!failed) onResult(data);
      }
    } catch (error) {
      fail(error.message);
    } finally {
      processing = false;
    }
  }

  function flush() {
    if (speech >= rate * 0.15 && !failed) {
      if (queue.length >= 3) {
        fail('Transcription could not keep up. Microphone stopped.');
        return;
      }

      const samples = new Float32Array(length);
      let offset = 0;
      for (const chunk of chunks) {
        samples.set(chunk, offset);
        offset += chunk.length;
      }

      const wav = createWav(samples, rate);
      const url = URL.createObjectURL(wav);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'live-test.wav';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      queue.push(wav);
      processQueue();
    }

    chunks = [];
    length = 0;
    silence = 0;
    speech = 0;
  }

  node.port.onmessage = ({ data }) => {
    if (stopped) return;

    let energy = 0;
    for (const sample of data) energy += sample * sample;
    const rms = Math.sqrt(energy / data.length);
    const speaking = rms >= voiceThreshold;

    if (!chunks.length && !speaking) {
      preRoll.push(data);
      preRollSize += data.length;
      while (preRollSize > preRollLimit) {
        preRollSize -= preRoll.shift().length;
      }
      return;
    }

    if (!chunks.length) {
      chunks = preRoll;
      length = preRollSize;
      preRoll = [];
      preRollSize = 0;
    }

    chunks.push(data);
    length += data.length;

    if (speaking) {
      speech += data.length;
      silence = 0;
    } else {
      silence += data.length;
    }

    if (silence >= silenceLimit || length >= maxLength) {
      flush();
    }
  };

  source.connect(node);
  node.connect(mute);
  mute.connect(context.destination);

  return function stop() {
    if (stopped) return;
    flush();
    release();
  };
}