import { useEffect, useState } from 'react';

export default function SavedSermons({ refreshKey }) {
  const [sermons, setSermons] = useState([]);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function loadSermons() {
      try {
        const response = await fetch('/sermon/saved');

        if (!response.ok) {
          throw new Error('Could not load sermons');
        }

        const data = await response.json();

        if (active) setSermons(data);
      } catch (err) {
        if (active) setError(err.message);
      }
    }

    loadSermons();

    return () => {
      active = false;
    };
  }, [refreshKey]);

  async function openSermon(id) {
    setError('');

    try {
      const response = await fetch(`/sermon/saved/${id}`);

      if (!response.ok) {
        throw new Error('Could not open sermon');
      }

      setSelected(await response.json());
    } catch (err) {
      setError(err.message);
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
          <button onClick={() => openSermon(sermon.id)}>
            Open Sermon
          </button>
        </article>
      ))}

      {selected && (
        <article>
          <h2>{selected.title}</h2>

          <h3>Scripture references</h3>

          <ul>
            {selected.scripture_references.map((ref, index) => (
              <li key={index}>
                {ref.book} {ref.chapter}
                {ref.verse != null ? `:${ref.verse}` : ''}
                {ref.end_verse != null ? `–${ref.end_verse}` : ''}
              </li>
            ))}
          </ul>

          <h3>Full transcript</h3>

          <p style={{ whiteSpace: 'pre-wrap' }}>
            {selected.transcript}
          </p>
        </article>
      )}
    </section>
  );
}