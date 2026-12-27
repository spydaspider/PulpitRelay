import { createWav } from './wav';

export async function startLiveCapture(onResult, onError) {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const context = new AudioContext();

  try {
    await context.audioWorklet.addModule('/pcm-capture.js');
    await context.resume();
  } catch (error) {
    stream.getTracks().forEach(track => track.stop());
    await context.close();
    throw error;
  }

  const source = context.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(context, 'pcm-capture');
  const mute = context.createGain();
  mute.gain.value = 0;

  const buffer = new Float32Array(context.sampleRate * 6);
  let offset = 0;
  let stopped = false;
  let processing = false;
  const queue = [];

  function release() {
    stopped = true;
    stream.getTracks().forEach(track => track.stop());
    node.disconnect();
    source.disconnect();
    mute.disconnect();
    context.close();
  }

  async function processQueue() {
    if (processing) return;
    processing = true;

    try {
      while (queue.length) {
        const audio = queue.shift();
        const formData = new FormData();
        formData.append('audio', audio, 'live.wav');

        const response = await fetch('/sermon/transcribe', {
          method: 'POST',
          body: formData
        });
        if (!response.ok) throw new Error('Live transcription failed');
        onResult(await response.json());
      }
    } catch (error) {
      queue.length = 0;
      if (!stopped) release();
      onError(error.message);
    } finally {
      processing = false;
    }
  }

  function enqueue(samples) {
    if (queue.length >= 3) {
      if (!stopped) release();
      onError('Transcription could not keep up. Microphone stopped.');
      return;
    }
    queue.push(createWav(samples, context.sampleRate));
    processQueue();
  }

  node.port.onmessage = ({ data }) => {
    if (stopped) return;

    for (const sample of data) {
      buffer[offset++] = sample;
      if (offset === buffer.length) {
        enqueue(buffer.slice());
        offset = 0;
        if (stopped) break;
      }
    }
  };

  source.connect(node);
  node.connect(mute);
  mute.connect(context.destination);

  return function stop() {
    if (stopped) return;
    release();
    if (offset > 0) enqueue(buffer.slice(0, offset));
  };
}