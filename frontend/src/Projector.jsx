import { useEffect, useState, useRef } from 'react';
import './Studio.css';

export default function Projector() {
  const [projection, setProjection] = useState(null);
  const contentRef = useRef(null);

  useEffect(() => {
    let active = true;
    let timer;

    async function refresh() {
      try {
        const response = await fetch('/projection/current', {
          cache: 'no-store'
        });

        if (response.status === 401 || response.status === 403) {
          if (active) setProjection(null);
          return;
        }

        if (!response.ok) return;
        const data = await response.json();
        if (active) setProjection(data.projection);
      } catch (err) {
        console.error(err);
      } finally {
        if (active) timer = setTimeout(refresh, 750);
      }
    }

    refresh();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);

  const reference = projection
    ? projection.book + ' ' + projection.chapter
      + (projection.verse != null ? ':' + projection.verse : '')
      + (projection.end_verse != null ? '–' + projection.end_verse : '')
    : '';

  const version = projection?.version ?? 'WEB';
  const textLength = projection?.verses.reduce((total, v) => total + v.text.length, 0) ?? 0;

  useEffect(() => {
    contentRef.current?.scrollTo({ top: 0 });
  }, [reference, version]);

  return (
    <main className={'pr-projector' + (projection ? ' pr-projector-live' : '')}>
      {projection && (
        <div className="pr-projector-content" ref={contentRef}>
          <div className="pr-projector-label">
            <span>HOLY SCRIPTURE</span><span>{version}</span>
          </div>
          <h1>{reference}</h1>
          <div className="pr-projector-rule" />
          <div className={'pr-projector-verses' + (textLength > 550 ? ' pr-projector-dense' : '')}>
            {projection.verses.map(v => (
              <p key={v.verse}><sup>{v.verse}</sup> {v.text}</p>
            ))}
          </div>
          <div className="pr-projector-footer">PULPITRELAY</div>
        </div>
      )}
    </main>
  );
}