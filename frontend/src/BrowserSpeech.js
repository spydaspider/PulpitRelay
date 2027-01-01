export async function startLiveCapture(onResult, onError) {
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!Recognition) {
    throw new Error('Speech recognition is not supported. Try Chrome.');
  }

  const recognition = new Recognition();

  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.lang = 'en-US';

  let active = true;
  let failed = false;
  let timer;
  let pending = Promise.resolve();
  let lastChapter = null;
  let running = false;
let stopPromise;
let stopResolve;

function finishStop() {
  if (!stopResolve) return;

  const resolve = stopResolve;
  stopResolve = null;

  pending.then(resolve, resolve);
}

  function fail(message) {
    if (failed) return;
    failed = true;
    active = false;
    clearTimeout(timer);
    recognition.abort();
    onError(message);
  }

  recognition.onresult = (event) => {
    if (failed) return;

    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (!event.results[i].isFinal) continue;

      const transcript = event.results[i][0].transcript.trim();
      if (!transcript) continue;

      const heardAt = Date.now();

      pending = pending.then(async () => {
        if (failed) return;

        const previous = lastChapter;

        const continuation =
          previous &&
          heardAt - previous.heardAt <= 12000 &&
          /^(?::|,?\s*verses?\b)/i.test(transcript);

        const input = continuation
          ? `${previous.book} ${previous.chapter} ${transcript}`
          : transcript;

        const response = await fetch('/sermon/process', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ transcript: input })
        });

        if (!response.ok) {
          throw new Error('Could not process speech');
        }

        const data = await response.json();

        const refined = continuation &&
          data.projection_queue.some(item =>
            item.book === previous.book &&
            item.chapter === previous.chapter &&
            item.verse != null
          );

        const latest = data.projection_queue.at(-1);

        lastChapter =
          latest && latest.verse == null &&
          !data.unresolved_references.length
            ? { ...latest, heardAt }
            : null;

        if (!failed) {
          onResult({
            ...data,
            transcript,
            refined_from: refined ? previous : null
          });
        }
      }).catch(error => fail(error.message));
    }
  };

  recognition.onerror = (event) => {
    if (!active || event.error === 'no-speech') return;
    fail(`Speech recognition: ${event.error}`);
  };

   function startRecognition() {
    recognition.start();
    running = true;
  }

  recognition.onend = () => {
    running = false;

    if (!active) {
      finishStop();
      return;
    }

    timer = setTimeout(() => {
      if (!active) return;

      try {
        startRecognition();
      } catch (error) {
        fail(error.message);
      }
    }, 500);
  };

  startRecognition();

  return () => {
    if (stopPromise) return stopPromise;

    active = false;
    clearTimeout(timer);

    stopPromise = new Promise(resolve => {
      stopResolve = resolve;

      if (!running) {
        finishStop();
        return;
      }

      try {
        recognition.stop();
      } catch (error) {
        running = false;
        finishStop();
        onError(error.message);
      }
    });

    return stopPromise;
  };
}