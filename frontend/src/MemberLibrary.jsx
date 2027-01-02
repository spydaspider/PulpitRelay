import { useEffect, useState } from 'react';
import './Studio.css';

export default function MemberLibrary() {
  const [sermons, setSermons] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState(null);

  useEffect(() => {
    let active = true;
    async function loadLibrary() {
      try {
        const response = await fetch('/sermon/library', { cache: 'no-store' });
        if (!response.ok) throw new Error('Could not load sermons');
        const data = await response.json();
        if (active) setSermons(data);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    loadLibrary();
    return () => { active = false; };
  }, []);

  const query = search.trim().toLowerCase();
  const filtered = sermons.filter(sermon =>
    [sermon.title, sermon.summary, ...sermon.key_points]
      .join(' ').toLowerCase().includes(query)
  );
  const selected = sermons.find(s => s.id === selectedId);

  return (
    <main className="pr-member">
      <header className="pr-member-hero">
        <span>PULPITRELAY / SERMON COMPANION</span>
        <h1>Carry the Word with you.</h1>
        <p>Revisit the message, remember the Scripture, and put the teaching into practice.</p>
      </header>

      <div className="pr-member-content">
        {loading && <p>Loading sermons...</p>}
        {error && <p role="alert">{error}</p>}

        {selected ? (
          <article className="pr-member-reading">
            <button onClick={() => setSelectedId(null)}>← All sermons</button>
            <p className="pr-member-kicker">SERMON NOTES</p>
            <h2>{selected.title}</h2>
            <p className="pr-member-date">{selected.created_at.slice(0, 10)}</p>
            <div className="pr-member-summary">{selected.summary}</div>
            <h3>Key teachings</h3>
            <ol>
              {selected.key_points.map((point, index) => (
                <li key={index}>{point}</li>
              ))}
            </ol>
            <h3>Memory verses</h3>
            {selected.memory_verses.map((ref, index) => (
              <blockquote key={index}>
                <strong>{ref.book} {ref.chapter}:{ref.verse} · {ref.version ?? 'WEB'}</strong>
                <p>{ref.text}</p>
              </blockquote>
            ))}
          </article>
        ) : (
          <>
            <div className="pr-member-list-heading">
              <h2>Your sermon library</h2>
              <input value={search} onChange={e => setSearch(e.target.value)}
                aria-label="Search sermons" placeholder="Search sermons…" />
            </div>
            {!loading && !error && filtered.length === 0 && (
              <p>{query ? 'No matching sermons.' : 'Approved sermon notes will appear here.'}</p>
            )}
            <div className="pr-member-grid">
              {filtered.map(sermon => (
                <article className="pr-member-card" key={sermon.id}>
                  <span className="pr-member-kicker">{sermon.created_at.slice(0, 10)} · SERMON</span>
                  <h3>{sermon.title}</h3>
                  <p>{sermon.summary}</p>
                  <button onClick={() => setSelectedId(sermon.id)}>Read the message ↗</button>
                </article>
              ))}
            </div>
          </>
        )}
      </div>
    </main>
  );
}