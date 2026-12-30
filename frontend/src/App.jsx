import { useState, useRef, useEffect } from 'react';
/* import { startLiveCapture } from './liveCapture';
 */
import { startLiveCapture } from './BrowserSpeech';
function mergeReferences(previous, incoming, refinedFrom) {
  const updated = [...previous];

  if (refinedFrom) {
    const index = updated.findLastIndex(item =>
      item.book === refinedFrom.book &&
      item.chapter === refinedFrom.chapter &&
      item.verse == null
    );

    if (index !== -1) {
      updated.splice(index, 1);
    }
  }

  return [...updated, ...incoming];
}
export default function App() {
  const [transcript, setTranscript] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [audio, setAudio] = useState(null);
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [startingMic, setStartingMic] = useState(false);
  const stopLiveRef = useRef(null);
  const sessionRef = useRef(0);
  const [navigating, setNavigating] = useState(false);


  const [currentProjection, setCurrentProjection] = useState(undefined);

useEffect(() => {
  let active = true;
  let timer;

  async function refreshProjection() {
    try {
      const response = await fetch('/projection/current');

      if (!response.ok) throw new Error('Unavailable');

      const data = await response.json();

      if (active) setCurrentProjection(data.projection);
    } catch {
      if (active) setCurrentProjection(undefined);
    } finally {
      if (active) {
        timer = setTimeout(refreshProjection, 1000);
      }
    }
  }

  refreshProjection();

  return () => {
    active = false;
    clearTimeout(timer);
  };
}, []);
  async function processSermon() {
    setError('');
    try {
      const response = await fetch('/sermon/process', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript })
      });
      if (!response.ok) throw new Error('Could not process sermon');
      setResult(await response.json());
    } catch (err) {
      setError(err.message);
    }
  }

  async function goLive(item) {
    setError('');
    setStatus('');
    try {
      const response = await fetch('/projection/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          book: item.book,
          chapter: item.chapter,
          verse: item.verse,
          end_verse: item.end_verse,
          approved: true
        })
      });
      if (!response.ok) throw new Error('Projection failed');
      setStatus('Passage is live');
    } catch (err) {
      setError(err.message);
    }
  }

  async function clearScreen() {
    setError('');
    setStatus('');
    try {
      const response = await fetch('/projection/clear', { method: 'POST' });
      if (!response.ok) throw new Error('Could not clear screen');
      setStatus('Screen cleared');
    } catch (err) {
      setError(err.message);
    }
  }

  async function transcribeSermon() {
    if (!audio) return;
    setLoading(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('audio', audio);

      const response = await fetch('/sermon/transcribe', {
        method: 'POST',
        body: formData
      });
      if (!response.ok) throw new Error('Transcription failed');
      const data = await response.json();
      setTranscript(data.transcript);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function startListening() {
  setStartingMic(true);
  setError('');
  setTranscript('');
  setResult(null);

  const session = ++sessionRef.current;

  try {
    stopLiveRef.current = await startLiveCapture(
      data => {
        if (session !== sessionRef.current) return;

        setTranscript(prev =>
          `${prev} ${data.transcript}`.trim()
        );

        setResult(prev => ({
          ...data,
          sermon_references: mergeReferences(
            prev?.sermon_references ?? [],
            data.sermon_references,
            data.refined_from
          ),
          unresolved_references: [
            ...(prev?.unresolved_references ?? []),
            ...data.unresolved_references
          ],
          projection_queue: mergeReferences(
            prev?.projection_queue ?? [],
            data.projection_queue,
            data.refined_from
          )
        }));
      },
      message => {
        if (session !== sessionRef.current) return;

        setError(message);
        setListening(false);
        stopLiveRef.current = null;
      }
    );

    setListening(true);
  } catch (err) {
    setError(err.message);
  } finally {
    setStartingMic(false);
  }
}

  function stopListening() {
    stopLiveRef.current?.();
    stopLiveRef.current = null;
    setListening(false);
  }
   async function navigateProjection(command) {
  setNavigating(true);
  setError('');

  try {
    const response = await fetch('/projection/navigate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command })
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || 'Navigation failed');
    }

    setCurrentProjection(data.projection);
    setStatus('Passage is live');
  } catch (err) {
    setError(err.message);
  } finally {
    setNavigating(false);
  }
}
  return (
    <main>
      <h1>PulpitRelay</h1>
      <p>Church control room</p>

      <button onClick={() => window.open('/display', 'PulpitRelayProjector')}>
        Open Projector
      </button>
      <h2>Currently Live</h2>
<p>
  {currentProjection === undefined
    ? 'Connecting to projector...'
    : currentProjection === null
      ? 'No passage live'
      : `${currentProjection.book} ${currentProjection.chapter}${
          currentProjection.verse != null
            ? ':' + currentProjection.verse
            : ''
        }${
          currentProjection.end_verse != null
            ? '–' + currentProjection.end_verse
            : ''
        }`}
</p>
   <div>
  {[
    ['previous_chapter', 'Previous Chapter'],
    ['previous', '← Back'],
    ['next', 'Next →'],
    ['next_chapter', 'Next Chapter']
  ].map(([command, label]) => (
    <button
      key={command}
      disabled={!currentProjection || navigating}
      onClick={() => navigateProjection(command)}
    >
      {label}
    </button>
  ))}
</div>
      <h2>Live listening</h2>
      <button
        onClick={startListening}
        disabled={listening || startingMic || loading}
      >
        {startingMic ? 'Starting...' : 'Start Live Listening'}
      </button>
      <button onClick={stopListening} disabled={!listening}>
        Stop Listening
      </button>
      {listening && <p>🔴 Listening live...</p>}

      <h2>Upload a recording</h2>
      <input
        type="file"
        accept="audio/*"
        onChange={e => setAudio(e.target.files[0])}
        disabled={listening || startingMic || loading}
      />
      <button
        onClick={transcribeSermon}
        disabled={!audio || loading || listening || startingMic}
      >
        {loading ? 'Transcribing...' : 'Transcribe audio'}
      </button>

      <h2>Sermon transcript</h2>
      <textarea
        rows={8}
        value={transcript}
        onChange={e => setTranscript(e.target.value)}
        placeholder="The sermon transcript will appear here..."
        readOnly={listening || startingMic}
      />
      <button
        onClick={processSermon}
        disabled={!transcript.trim() || listening || startingMic || loading}
      >
        Process sermon
      </button>

      {error && <p role="alert">{error}</p>}
      {status && <p role="status">{status}</p>}

      <h2>Projection queue</h2>
      <button onClick={clearScreen}>Clear Screen</button>

      {result?.projection_queue.map((item, index) => (
        <article key={index}>
          <h3>
            {item.book} {item.chapter}
            {item.verse ? `:${item.verse}` : ''}
            {item.end_verse ? `–${item.end_verse}` : ''}
          </h3>
          {item.verses.map(v => (
            <p key={v.verse}>{v.verse}. {v.text}</p>
          ))}
          <button onClick={() => goLive(item)}>Go Live</button>
        </article>
      ))}
    </main>
  );
}