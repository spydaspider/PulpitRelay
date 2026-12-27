import { useState } from 'react';

export default function App() {
  const [transcript, setTranscript] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [audio, setAudio] = useState(null);
  const [loading, setLoading] = useState(false);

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
      const response = await fetch('/projection/clear', {
        method: 'POST'
      });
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

  return (
    <main>
      <h1>PulpitRelay</h1>
      <p>Church control room</p>
      <button onClick={() => window.open('/display', 'PulpitRelayProjector')}>
  Open Projector
</button>
    <input type="file" accept="audio/*" onChange={e => setAudio(e.target.files[0])} />
<button onClick={transcribeSermon} disabled={!audio || loading}>
  {loading ? 'Transcribing...' : 'Transcribe audio'}
</button>
      <textarea
        rows={5}
        value={transcript}
        onChange={e => setTranscript(e.target.value)}
        placeholder="Enter a sermon transcript..."
      />
      <button onClick={processSermon} disabled={!transcript.trim()}>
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