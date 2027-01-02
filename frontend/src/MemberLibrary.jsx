import { useEffect, useState } from 'react';

export default function MemberLibrary() {
  const [sermons, setSermons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadLibrary() {
      try {
        const response = await fetch('/sermon/library');
        if (!response.ok) throw new Error('Could not load sermons');
        setSermons(await response.json());
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    loadLibrary();
  }, []);

  return (
    <main>
      <h1>PulpitRelay</h1>
      <p>Your sermon companion</p>
      <h2>Sermon Library</h2>

      {loading && <p>Loading sermons...</p>}
      {error && <p role="alert">{error}</p>}
      {!loading && !error && sermons.length === 0 && (
        <p>No sermon notes have been approved yet.</p>
      )}

      {sermons.map(sermon => (
        <article key={sermon.id}>
          <h2>{sermon.title}</h2>
          <h3>Summary</h3>
          <p>{sermon.summary}</p>
          <h3>Key Points</h3>
          <ul>
            {sermon.key_points.map((point, index) => (
              <li key={index}>{point}</li>
            ))}
          </ul>
          <h3>Memory Verses</h3>
          {sermon.memory_verses.map((ref, index) => (
            <blockquote key={index}>
              <strong>{ref.book} {ref.chapter}:{ref.verse}</strong>
              <p>{ref.text}</p>
            </blockquote>
          ))}
        </article>
      ))}
    </main>
  );
}