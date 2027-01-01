import { useEffect, useState } from 'react';

function formatReference(ref) {
  return `${ref.book} ${ref.chapter}${ref.verse != null ? `:${ref.verse}` : ''}${ref.end_verse != null ? `–${ref.end_verse}` : ''}`;
}

export default function SavedSermons({ refreshKey }) {
  const [sermons, setSermons] = useState([]);
  const [selected, setSelected] = useState(null);
  const [notes, setNotes] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function loadSermons() {
      try {
        const response = await fetch('/sermon/saved');
        if (!response.ok) throw new Error('Could not load sermons');
        const data = await response.json();
        if (active) setSermons(data);
      } catch (err) {
        if (active) setError(err.message);
      }
    }

    loadSermons();
    return () => { active = false; };
  }, [refreshKey]);

  async function openSermon(id) {
    setBusy(true);
    setError('');
    setSelected(null);
    setNotes(null);

    try {
      const response = await fetch(`/sermon/saved/${id}`);
      if (!response.ok) throw new Error('Could not open sermon');
      const sermon = await response.json();
      const notesResponse = await fetch(`/sermon/saved/${id}/notes`);

      if (notesResponse.ok) {
        setNotes(await notesResponse.json());
      } else if (notesResponse.status !== 404) {
        throw new Error('Could not load notes');
      }

      setSelected(sermon);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function generateNotes() {
    if (!selected || busy || notes) return;
    setBusy(true);
    setError('');

    try {
      const response = await fetch(
        `/sermon/saved/${selected.id}/notes/generate`,
        { method: 'POST' }
      );
      if (!response.ok) throw new Error('Could not generate notes');
      setNotes(await response.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h2>Saved Sermons</h2>
      {error && <p role="alert">{error}</p>}
      {sermons.map(sermon => (
        <article key={sermon.id}>
          <h3>{sermon.title}</h3>
          <p>{sermon.created_at} UTC</p>
          <button disabled={busy} onClick={() => openSermon(sermon.id)}>
            Open Sermon
          </button>
        </article>
      ))}

      {selected && (
        <article>
          <h2>{selected.title}</h2>
          <h3>Sermon Notes</h3>

          {!notes && (
            <button onClick={generateNotes} disabled={busy}>
              {busy ? 'Generating notes...' : 'Generate AI Notes'}
            </button>
          )}

          {notes && (
            <>
              <p>{notes.reviewed ? 'Reviewed' : 'Draft — awaiting review'}</p>
              <h3>Summary</h3>
              <p>{notes.summary}</p>

              <h3>Key Points</h3>
              <ul>
                {notes.key_points.map((point, index) => (
                  <li key={index}>{point}</li>
                ))}
              </ul>

              <h3>Memory Verses</h3>
              {notes.memory_verses.map((ref, index) => (
                <blockquote key={index}>
                  <strong>{formatReference(ref)}</strong>
                  <p>{ref.text}</p>
                </blockquote>
              ))}
            </>
          )}

          <h3>Scripture References</h3>
          <ul>
            {selected.scripture_references.map((ref, index) => (
              <li key={index}>{formatReference(ref)}</li>
            ))}
          </ul>

          <details>
            <summary>Full Transcript</summary>
            <p style={{ whiteSpace: 'pre-wrap' }}>
              {selected.transcript}
            </p>
          </details>
        </article>
      )}
    </section>
  );
}