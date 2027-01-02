import { useEffect, useState } from 'react';

export default function AuthGate({ children, operatorOnly = false }) {
  const [user, setUser] = useState(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function checkSession() {
      try {
        const response = await fetch('/auth/me');
        if (response.ok) setUser(await response.json());
        else if (response.status === 401) setUser(null);
        else setError('Could not check session');
      } catch {
        setError('Could not connect to server');
      } finally {
        setLoading(false);
      }
    }
    checkSession();
  }, []);

  async function login(event) {
    event.preventDefault();
    setBusy(true);
    setError('');

    try {
      const response = await fetch('/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      });
      if (!response.ok) {
        throw new Error(response.status === 401
          ? 'Invalid username or password'
          : 'Login failed');
      }
      setUser(await response.json());
      setPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    setBusy(true);
    setError('');
    try {
      const response = await fetch('/auth/logout', { method: 'POST' });
      if (!response.ok) throw new Error('Logout failed');
      setUser(null);
      setPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p>Checking session...</p>;

  if (!user) {
    return (
      <main>
        <h1>PulpitRelay</h1>
        <p>Welcome to your church workspace</p>
        <form onSubmit={login}>
          <label htmlFor="username">Username</label>
          <input id="username" value={username} required
            autoComplete="username"
            onChange={e => setUsername(e.target.value)} />
          <label htmlFor="password">Password</label>
          <input id="password" type="password" value={password}
            required autoComplete="current-password"
            onChange={e => setPassword(e.target.value)} />
          <button type="submit" disabled={busy}>
            {busy ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
        {error && <p role="alert">{error}</p>}
      </main>
    );
  }

  if (operatorOnly && user.role !== 'operator') {
    return (
      <main>
        <h1>Member Access</h1>
        <p>You do not have permission to access the control room.</p>
        <a href="/library">Open Sermon Library</a>
        <button onClick={logout} disabled={busy}>Sign Out</button>
        {error && <p role="alert">{error}</p>}
      </main>
    );
  }

  return (
    <>
      {window.location.pathname !== '/display' && (
        <header>
          <span>Signed in as {user.role}</span>
          <button onClick={logout} disabled={busy}>Sign Out</button>
          {error && <p role="alert">{error}</p>}
        </header>
      )}
      {children}
    </>
  );
}