import { useEffect, useState } from 'react';

export default function Projector() {
  const [projection, setProjection] = useState(null);

  useEffect(() => {
    let active = true;

    async function refresh() {
      try {
        const response = await fetch('/projection/current', {
          cache: 'no-store'
        });
        if (!response.ok) return;
        const data = await response.json();
        if (active) setProjection(data.projection);
      } catch (err) {
        console.error(err);
      }
    }

    refresh();
    const timer = setInterval(refresh, 750);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return (
    <div style={{
      position: 'fixed', inset: 0, background: '#080d16',
      color: 'white', display: 'grid', placeItems: 'center',
      padding: '5vw', boxSizing: 'border-box', overflow: 'auto'
    }}>
      {projection && (
        <div style={{ textAlign: 'center', maxWidth: '90vw' }}>
          <h2 style={{ color: '#e8bb76' }}>
            {projection.book} {projection.chapter}
            {projection.verse ? `:${projection.verse}` : ''}
            {projection.end_verse ? `–${projection.end_verse}` : ''}
          </h2>
          {projection.verses.map(v => (
            <p key={v.verse} style={{ fontSize: 'clamp(24px, 4vw, 64px)', lineHeight: 1.4 }}>
              {v.text}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}