import { useState, useRef, useEffect } from 'react';
import { startLiveCapture } from './BrowserSpeech';
import SavedSermons from './SavedSermons';
import './Studio.css';

const EMPTY = [];

function referenceLabel(item) {
  return item.book + ' ' + item.chapter
    + (item.verse != null ? ':' + item.verse : '')
    + (item.end_verse != null ? '–' + item.end_verse : '');
}

function mergeReferences(previous, incoming, refinedFrom) {
  const updated = [...previous];
  if (refinedFrom) {
    const index = updated.findLastIndex(item =>
      item.book === refinedFrom.book &&
      item.chapter === refinedFrom.chapter &&
      item.verse == null
    );
    if (index !== -1) updated.splice(index, 1);
  }
  return [...updated, ...incoming];
}

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(typeof data.detail === 'string'
      ? data.detail : 'Request failed');
  }
  return data;
}

function jsonRequest(body) {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  };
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
  const [finishing, setFinishing] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [sermonTitle, setSermonTitle] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedSermonId, setSavedSermonId] = useState(null);

  const [currentProjection, setCurrentProjection] = useState(undefined);
  const [versions, setVersions] = useState([]);
  const [currentVersion, setCurrentVersion] = useState('WEB');
  const [projectionBusy, setProjectionBusy] = useState(false);
  const [changingVersion, setChangingVersion] = useState(false);
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const [retry, setRetry] = useState(0);

  const stopLiveRef = useRef(null);
  const sessionRef = useRef(0);
  const actionRef = useRef(false);
  const revisionRef = useRef(0);

  const transcriptBusy = listening || startingMic || finishing ||
    loading || processing || saving || changingVersion;

  const rawQueue = result?.projection_queue ?? EMPTY;
  const needsPreview = rawQueue.some(item => item.version !== currentVersion);
  const previewReady = preview?.source === rawQueue &&
    preview?.version === currentVersion;
  const queue = !needsPreview ? rawQueue : previewReady ? preview.items : EMPTY;

  useEffect(() => {
    let active = true;
    let timer;

    async function refreshProjection() {
      const revision = revisionRef.current;
      try {
        const data = await api('/projection/current');
        if (active && revision === revisionRef.current && !actionRef.current) {
          setCurrentProjection(data.projection);
          if (data.current_version) setCurrentVersion(data.current_version);
        }
      } catch {
        if (active && revision === revisionRef.current && !actionRef.current) {
          setCurrentProjection(undefined);
        }
      } finally {
        if (active) timer = setTimeout(refreshProjection, 1000);
      }
    }

    api('/projection/versions')
      .then(data => {
        if (active) setVersions(data.versions);
      })
      .catch(err => {
        if (active) setError(err.message);
      });

    refreshProjection();

    return () => {
      active = false;
      clearTimeout(timer);
      sessionRef.current++;
      const stop = stopLiveRef.current;
      stopLiveRef.current = null;
      if (stop) Promise.resolve(stop()).catch(() => {});
    };
  }, []);

  useEffect(() => {
    if (!needsPreview) return;

    let active = true;
    setPreviewError('');

    api('/projection/preview', jsonRequest({
      version: currentVersion,
      references: rawQueue.map(({ book, chapter, verse, end_verse }) => ({
        book, chapter, verse, end_verse
      }))
    }))
      .then(data => {
        if (active) {
          setPreview({
            source: rawQueue,
            version: data.version,
            items: data.projection_queue,
            unresolved: data.unresolved_references
          });
        }
      })
      .catch(err => {
        if (active) setPreviewError(err.message);
      });

    return () => { active = false; };
  }, [rawQueue, currentVersion, needsPreview, retry]);

  async function processSermon() {
    if (transcriptBusy || !transcript.trim()) return;
    setProcessing(true);
    setError('');
    try {
      setResult(await api('/sermon/process', jsonRequest({ transcript })));
      setSavedSermonId(null);
      setStatus('Transcript processed');
    } catch (err) {
      setError(err.message);
    } finally {
      setProcessing(false);
    }
  }

  async function projectionAction(path, body, onSuccess) {
    if (actionRef.current) return;
    actionRef.current = true;
    revisionRef.current++;
    setProjectionBusy(true);
    setError('');
    setStatus('');
    try {
      const options = body == null ? { method: 'POST' } : jsonRequest(body);
      onSuccess(await api(path, options));
    } catch (err) {
      setError(err.message);
    } finally {
      actionRef.current = false;
      revisionRef.current++;
      setProjectionBusy(false);
    }
  }

  function goLive(item) {
    return projectionAction('/projection/approve', {
      book: item.book, chapter: item.chapter, verse: item.verse,
      end_verse: item.end_verse, approved: true
    }, data => {
      setCurrentProjection(data);
      setStatus(referenceLabel(data) + ' is live');
    });
  }

  function clearScreen() {
    return projectionAction('/projection/clear', null, data => {
      setCurrentProjection(data.projection);
      setStatus('Screen cleared');
    });
  }

  function navigateProjection(command) {
    return projectionAction('/projection/navigate', { command }, data => {
      setCurrentProjection(data.projection);
      setStatus(referenceLabel(data.projection) + ' is live');
    });
  }

  async function changeVersion(version) {
    if (version === currentVersion || actionRef.current) return;
    setChangingVersion(true);
    try {
      await projectionAction('/projection/version', { version }, data => {
        setCurrentVersion(data.current_version);
        setCurrentProjection(data.projection);
        setStatus('Translation changed to ' + data.current_version);
      });
    } finally {
      setChangingVersion(false);
    }
  }

  async function transcribeSermon() {
    if (!audio || transcriptBusy) return;
    setLoading(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('audio', audio);
      const data = await api('/sermon/transcribe', {
        method: 'POST', body: formData
      });
      setTranscript(data.transcript);
      setResult(data);
      setSavedSermonId(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function startListening() {
    if (transcriptBusy) return;
    setSavedSermonId(null);
    setSermonTitle('');
    setStartingMic(true);
    setError('');
    setTranscript('');
    setResult(null);

    const session = ++sessionRef.current;

    try {
      const stop = await startLiveCapture(data => {
        if (session !== sessionRef.current) return;
        setTranscript(prev => (prev + ' ' + data.transcript).trim());
        setResult(prev => ({
          ...data,
          sermon_references: mergeReferences(
            prev?.sermon_references ?? [],
            data.sermon_references ?? [],
            data.refined_from
          ),
          unresolved_references: [
            ...(prev?.unresolved_references ?? []),
            ...(data.unresolved_references ?? [])
          ],
          projection_queue: mergeReferences(
            prev?.projection_queue ?? [],
            data.projection_queue ?? [],
            data.refined_from
          )
        }));
      }, message => {
        if (session !== sessionRef.current) return;
        setError(message);
        setListening(false);
        stopLiveRef.current = null;
      });

      if (session !== sessionRef.current) {
        await stop();
        return;
      }
      stopLiveRef.current = stop;
      setListening(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setStartingMic(false);
    }
  }

  async function stopListening() {
    setFinishing(true);
    try {
      await stopLiveRef.current?.();
    } catch (err) {
      setError(err.message);
    } finally {
      stopLiveRef.current = null;
      setListening(false);
      setFinishing(false);
    }
  }

  async function saveCurrentSermon() {
    if (transcriptBusy || !result || !sermonTitle.trim() ||
      !transcript.trim() || savedSermonId !== null) return;

    setSaving(true);
    setError('');
    try {
      const data = await api('/sermon/save', jsonRequest({
        title: sermonTitle.trim(),
        transcript,
        scripture_references: result.sermon_references ?? []
      }));
      setSavedSermonId(data.id);
      setStatus('Sermon saved successfully');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const live = currentProjection != null;
  const listeningLabel = finishing ? 'Finishing' :
    startingMic ? 'Starting' : listening ? 'Listening' : 'Standby';
  const translatorDisabled = projectionBusy || startingMic ||
    finishing || loading || processing || saving || !versions.length;

  return (
    <main className="pr-studio">
      <header className="pr-topbar">
        <div className="pr-brand">
          <span className="pr-logo">PR</span>
          <div>
            <h1>PulpitRelay<span>.</span></h1>
            <p>THE SUNDAY STUDIO</p>
          </div>
        </div>
        <div className="pr-toolbar">
          <span className={'pr-pill ' + (listening ? 'pr-online' : '')}>
            <i /> {listeningLabel}
          </span>
          <label className="pr-version">
            <span>BIBLE TRANSLATION</span>
            <select value={currentVersion} disabled={translatorDisabled}
              onChange={e => changeVersion(e.target.value)}>
              {!versions.length && <option value={currentVersion}>{currentVersion}</option>}
              {versions.map(version => (
                <option key={version.code} value={version.code}>
                  {version.code} · {version.name}
                </option>
              ))}
            </select>
          </label>
          <button className="pr-primary"
            onClick={() => window.open('/display', 'PulpitRelayProjector')}>
            Open projector ↗
          </button>
          <a className="pr-button" href="/library" target="_blank"
            rel="noreferrer">Member library ↗</a>
        </div>
      </header>

      <div className="pr-heading">
        <div>
          <span className="pr-eyebrow">01 / SERVICE CONTROL</span>
          <h2>Every word, beyond the pulpit.</h2>
        </div>
        <span className="pr-small">One room. Every Scripture.</span>
      </div>

      {(error || status) && (
        <div className={'pr-notice ' + (error ? 'pr-error' : '')}
          role={error ? 'alert' : 'status'}>
          {error || status}
          <button onClick={() => { setError(''); setStatus(''); }}
            aria-label="Dismiss notification">×</button>
        </div>
      )}

      <div className="pr-grid">
        <section className="pr-card pr-capture">
          <div className="pr-card-head">
            <div><span className="pr-eyebrow">01 / INPUT</span><h3>Listening desk</h3></div>
            <span className={'pr-pill ' + (listening ? 'pr-online' : '')}>
              <i /> {listeningLabel}
            </span>
          </div>
          <div className={'pr-signal ' + (listening ? 'pr-signal-active' : '')}
            aria-hidden="true">
            {Array.from({ length: 13 }, (_, i) => <i key={i} />)}
          </div>
          <p className="pr-muted">
            {listening ? 'Listening for scripture references...' :
              finishing ? 'Finishing the final words...' : 'Ready when the preacher is.'}
          </p>
          <div className="pr-row">
            <button className="pr-primary" onClick={startListening}
              disabled={transcriptBusy}>
              {startingMic ? 'Starting…' : 'Start live listening'}
            </button>
            <button onClick={stopListening} disabled={!listening || finishing}>
              Stop
            </button>
          </div>
          <div className="pr-divider" />
          <h4>Upload a recording</h4>
          <input type="file" accept="audio/*" disabled={transcriptBusy}
            onChange={e => setAudio(e.target.files[0] ?? null)} />
          <button onClick={transcribeSermon} disabled={!audio || transcriptBusy}>
            {loading ? 'Transcribing…' : 'Transcribe audio'}
          </button>
          <div className="pr-divider" />
          <label className="pr-field">
            <span>Live transcript</span>
            <textarea rows={7} value={transcript} readOnly={transcriptBusy}
              onChange={e => {
                setTranscript(e.target.value);
                setResult(null);
                setSavedSermonId(null);
              }}
              placeholder="Speak naturally, or type a Scripture reference…" />
          </label>
          <button onClick={processSermon}
            disabled={!transcript.trim() || transcriptBusy}>
            {processing ? 'Processing…' : 'Process transcript'}
          </button>
        </section>

        <section className="pr-card pr-stage">
          <div className="pr-card-head">
            <div><span className="pr-eyebrow">02 / OUTPUT</span><h3>Live stage</h3></div>
            <span className={'pr-pill ' + (live ? 'pr-onair' : '')}>
              <i /> {currentProjection === undefined ? 'Connecting' : live ? 'On air' : 'Blank'}
            </span>
          </div>
          <div className="pr-screen">
            <span className="pr-screen-tag">PROJECTOR / {currentProjection?.version ?? currentVersion}</span>
            {live ? (
              <>
                <h2>{referenceLabel(currentProjection)}</h2>
                <div className="pr-scripture">
                  {currentProjection.verses.map(v => (
                    <p key={v.verse}><sup>{v.verse}</sup> {v.text}</p>
                  ))}
                </div>
              </>
            ) : (
              <div className="pr-screen-empty">
                <span>✦</span><h2>{currentProjection === undefined ? 'Connecting…' : 'Ready for the Word'}</h2>
                <p>Approve a passage to bring it onto the screen.</p>
              </div>
            )}
          </div>
          <div className="pr-nav">
            {[
              ['previous_chapter', '« Prev chapter'],
              ['previous', '‹ Back'],
              ['next', 'Next ›'],
              ['next_chapter', 'Next chapter »']
            ].map(([command, label]) => (
              <button key={command} disabled={!live || projectionBusy}
                onClick={() => navigateProjection(command)}>{label}</button>
            ))}
          </div>
          <div className="pr-stage-footer">
            <span className="pr-muted">Selected version · <strong>{currentVersion}</strong></span>
            <button className="pr-danger" onClick={clearScreen}
              disabled={!live || projectionBusy}>Clear screen</button>
          </div>
          <div className="pr-divider" />
          <div className="pr-card-head">
            <div><span className="pr-eyebrow">03 / ARCHIVE</span><h3>Save this sermon</h3></div>
          </div>
          <label className="pr-field">
            <span>Sermon title</span>
            <input value={sermonTitle} disabled={saving}
              placeholder="e.g. Faith in difficult times"
              onChange={e => {
                setSermonTitle(e.target.value);
                setSavedSermonId(null);
              }} />
          </label>
          <button className="pr-primary" onClick={saveCurrentSermon}
            disabled={!sermonTitle.trim() || !transcript.trim() ||
              !result || transcriptBusy || savedSermonId !== null}>
            {saving ? 'Saving…' : savedSermonId != null ? 'Sermon saved ✓' : 'Save sermon'}
          </button>
        </section>

        <section className="pr-card pr-queue">
          <div className="pr-card-head">
            <div><span className="pr-eyebrow">04 / UP NEXT</span><h3>Scripture queue</h3></div>
            <span className="pr-count">{rawQueue.length}</span>
          </div>
          {needsPreview && !previewReady && (
            <p className="pr-muted">Updating passages to {currentVersion}…</p>
          )}
          {previewError && needsPreview && !previewReady && (
            <div role="alert">
              <p>{previewError}</p>
              <button onClick={() => setRetry(n => n + 1)}>Retry</button>
            </div>
          )}
          {previewReady && needsPreview && preview.unresolved?.length > 0 && (
            <p className="pr-muted">Some passages are unavailable in {currentVersion}.</p>
          )}
          {!rawQueue.length && (
            <div className="pr-empty"><span>⌕</span><p>Scripture references will appear here as they are detected.</p></div>
          )}
          <div className="pr-queue-list">
            {queue.map((item, index) => (
              <article className="pr-queue-item" key={referenceLabel(item) + index}>
                <div className="pr-queue-title">
                  <strong>{referenceLabel(item)}</strong>
                  <span>{item.version}</span>
                </div>
                <div className="pr-queue-text">
                  {item.verses.map(v => <p key={v.verse}><sup>{v.verse}</sup> {v.text}</p>)}
                </div>
                <button disabled={projectionBusy} className="pr-go-live"
                  onClick={() => goLive(item)}>Go live ↗</button>
              </article>
            ))}
          </div>
        </section>
      </div>

      <section className="pr-card pr-archive">
        <span className="pr-eyebrow">05 / SERMON LIBRARY</span>
        <SavedSermons refreshKey={savedSermonId} />
      </section>
      <footer className="pr-footer">PULPITRELAY / SERVICE WORKSPACE <span>Built for the message.</span></footer>
    </main>
  );
}