import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createClient } from '@supabase/supabase-js';
import { Ticket, Search, Plus, Users, X, Pencil, Trash2, RotateCcw, CalendarDays } from 'lucide-react';
import AuthScreen from './AuthScreen';
import './style.css';
import './cards.css';

const localBrowser = ['localhost', '127.0.0.1'].includes(window.location.hostname);
const defaultApi = localBrowser ? 'http://localhost:5001' : 'https://campus-connect12-26.onrender.com';
const configuredApi = import.meta.env.VITE_API_BASE_URL;
let configuredHost = '';
try { configuredHost = configuredApi ? new URL(configuredApi, window.location.origin).hostname : ''; } catch { configuredHost = ''; }
const API = (localBrowser && (!configuredHost || !['localhost', '127.0.0.1'].includes(configuredHost)) ? defaultApi : configuredApi || defaultApi).replace(/\/$/, '');
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
const supabase = !localBrowser && supabaseUrl && supabaseKey ? createClient(supabaseUrl, supabaseKey) : null;
let apiAccessToken = null;
const covers = Array.from({ length: 10 }, (_, i) => `/event-images/image_${i + 1}.png`);
async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, { ...options, headers: { 'Content-Type': 'application/json', ...(apiAccessToken ? { Authorization: `Bearer ${apiAccessToken}` } : {}), ...(options.headers || {}) } });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status})`);
  return payload;
}

function App() {
  const [role, setRole] = useState('student');
  const [authSession, setAuthSession] = useState(null);
  const [authReady, setAuthReady] = useState(localBrowser);
  const [recoveryMode, setRecoveryMode] = useState(false);
  const [users, setUsers] = useState([]);
  const [uid, setUid] = useState(sessionStorage.getItem('cc-user') || '');
  const [events, setEvents] = useState([]);
  const [registrations, setRegistrations] = useState([]);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [editing, setEditing] = useState(null);
  const [attendees, setAttendees] = useState(null);
  const [pending, setPending] = useState('');
  useEffect(() => {
    if (localBrowser) return undefined;
    if (!supabase) { setAuthReady(true); return undefined; }
    let active = true;
    supabase.auth.getSession().then(({ data, error: authError }) => {
      if (!active) return;
      apiAccessToken = data.session?.access_token || null;
      setAuthSession(data.session || null);
      if (authError) setError(authError.message);
      setAuthReady(true);
    });
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, session) => {
      apiAccessToken = session?.access_token || null;
      setAuthSession(session);
      setUid(session?.user?.id || '');
      if (event === 'PASSWORD_RECOVERY') setRecoveryMode(true);
    });
    return () => { active = false; subscription.unsubscribe(); };
  }, []);

  const refresh = useCallback(async (quiet = false) => {
    if (!quiet) setBusy(true);
    setError('');
    try {
      const results = await Promise.allSettled([
        localBrowser ? api('/api/users') : api('/api/me'), api('/api/events?limit=100'), api('/api/registrations')
      ]);
      const [userResult, eventResult, registrationResult] = results;
      const userData = userResult.status === 'fulfilled' ? userResult.value : (localBrowser ? { users: [] } : { user: null });
      const eventData = eventResult.status === 'fulfilled' ? eventResult.value : { events: [] };
      const registrationData = registrationResult.status === 'fulfilled' ? registrationResult.value : { registrations: [] };
      const failed = results.flatMap((result, index) => result.status === 'rejected' ? [['users', 'events', 'registrations'][index] + ': ' + result.reason.message] : []);
      const profileRows = localBrowser ? userData.users || [] : userData.user ? [userData.user] : [];
      setUsers(profileRows.map(user => ({ ...user, role: user.role === 'attendee' ? 'student' : user.role })));
      setEvents(eventData.events || []);
      setRegistrations(registrationData.registrations || []);
      if (failed.length) setError(`Some data could not be loaded (${failed.join('; ')}). Refresh to retry.`);
      if (localBrowser && !uid && profileRows.length) {
        const first = profileRows.find(u => u.role === role) || profileRows[0];
        setUid(first.id); sessionStorage.setItem('cc-user', first.id);
      } else if (!localBrowser && profileRows[0]) {
        const profile = profileRows[0];
        setUid(profile.id); setRole(profile.role === 'attendee' ? 'student' : profile.role);
      }
    } catch (err) { setError(err.message); }
    finally { if (!quiet) setBusy(false); }
  }, [uid, role, authSession?.access_token]);

  useEffect(() => {
    if (!localBrowser && (!authReady || !authSession)) { setBusy(false); return undefined; }
    let active = true;
    (async () => {
      try {
        const health = await api('/api/health');
        const previous = sessionStorage.getItem('cc-instance');
        if (previous && previous !== health.server_instance_id) {
          sessionStorage.removeItem('cc-user'); setUid(''); setRole('student'); setUsers([]); setEvents([]); setRegistrations([]); setEditing(null); setAttendees(null); setQuery('');
        }
        sessionStorage.setItem('cc-instance', health.server_instance_id);
        if (active) await refresh();
      } catch (err) { if (active) { setError(`Backend unavailable: ${err.message}`); setBusy(false); } }
    })();
    const timer = setInterval(() => refresh(true), 20000);
    let channel;
    if (supabase) {
      channel = supabase.channel('campusconnect-live')
        .on('postgres_changes', { event: '*', schema: 'public', table: 'events' }, () => refresh(true))
        .on('postgres_changes', { event: '*', schema: 'public', table: 'registrations' }, () => refresh(true))
        .subscribe();
    }
    return () => { active = false; clearInterval(timer); if (channel) supabase.removeChannel(channel); };
  }, [refresh, authReady, authSession]);

  const user = users.find(item => item.id === uid);
  const mine = registrations.filter(row => row.user_id === uid);
  const visible = useMemo(() => events.filter(event => (role !== 'organizer' || event.organizer_id === uid) && event.title.toLowerCase().includes(query.toLowerCase())), [events, role, uid, query]);
  const count = id => {
    const event = events.find(item => item.id === id);
    return typeof event?.registration_count === 'number' ? event.registration_count : registrations.filter(registration => registration.event_id === id).length;
  };
  const switchRole = next => {
    setRole(next);
    if (!localBrowser) return;
    const nextUser = users.find(item => item.role === next);
    setUid(nextUser?.id || '');
    if (nextUser) sessionStorage.setItem('cc-user', nextUser.id); else sessionStorage.removeItem('cc-user');
  };
  async function save(event) {
    event.preventDefault(); setPending('save');
    const form = new FormData(event.currentTarget);
    const data = { title: String(form.get('title')).trim(), capacity: Number(form.get('capacity')), status: form.get('status'), organizer_id: uid };
    try {
      await api(editing?.id ? `/api/events/${editing.id}` : '/api/events', { method: editing?.id ? 'PATCH' : 'POST', body: JSON.stringify(data) });
      setEditing(null); await refresh(true);
    } catch (err) { setError(err.message); }
    finally { setPending(''); }
  }
  async function remove(eventId) {
    if (!window.confirm('Delete this event and its registrations?')) return;
    setPending(eventId);
    try { await api(`/api/events/${eventId}`, { method: 'DELETE', body: JSON.stringify({ organizer_id: uid }) }); await refresh(true); }
    catch (err) { setError(err.message); } finally { setPending(''); }
  }
  async function register(eventId) {
    setPending(eventId); setError('');
    try { await api('/api/registrations', { method: 'POST', body: JSON.stringify({ event_id: eventId, user_id: uid }) }); await refresh(true); }
    catch (err) { setError(err.message); await refresh(true); } finally { setPending(''); }
  }
  async function deregister(eventId) {
    setPending(eventId); setError('');
    try { await api(`/api/registrations/${eventId}?user_id=${encodeURIComponent(uid)}`, { method: 'DELETE' }); await refresh(true); }
    catch (err) { setError(err.message); } finally { setPending(''); }
  }
  async function showAttendees(event) {
    setPending(`attendees-${event.id}`);
    try { const data = await api(`/api/events/${event.id}/registrations?organizer_id=${encodeURIComponent(uid)}`); setAttendees({ event, rows: data.registrations || [] }); }
    catch (err) { setError(err.message); } finally { setPending(''); }
  }

  async function signOut() {
    if (supabase) await supabase.auth.signOut();
    apiAccessToken = null; setAuthSession(null); setUid(''); setUsers([]); setEvents([]); setRegistrations([]);
  }

  if (!localBrowser && !authReady) return <div className="auth-loading">Loading secure CampusConnect session…</div>;
  if (!localBrowser && !supabase) return <AuthScreen configMissing client={null}/>;
  if (!localBrowser && recoveryMode) return <AuthScreen client={supabase} initialMode="recovery" onRecoveryComplete={() => setRecoveryMode(false)}/>;
  if (!localBrowser && !authSession) return <AuthScreen client={supabase}/>;

  return <div className={`app ${role}`}>
    <header><div className="brand"><span className="logo"><Ticket/></span><b>Campus<span>Connect</span></b><small>● LIVE · CAMPUS</small></div><nav>{role === 'student' ? 'DISCOVER · MY PASSES' : role === 'organizer' ? 'MY EVENTS · PARTICIPANTS' : 'ADMIN · CAMPUS CONTROL'}</nav>{localBrowser ? <><div className="switch"><button className={role === 'student' ? 'active' : ''} onClick={() => switchRole('student')}>Student</button><button className={role === 'organizer' ? 'active' : ''} onClick={() => switchRole('organizer')}>Organizer</button></div><select aria-label="Choose profile" value={uid} onChange={e => { setUid(e.target.value); sessionStorage.setItem('cc-user', e.target.value); }}><option value="">Choose profile</option>{users.filter(item => item.role === role).map(item => <option key={item.id} value={item.id}>{item.email}</option>)}</select></> : <div className="auth-user"><span>{user?.email || authSession?.user?.email} · {role}</span><button onClick={signOut}>Sign out</button></div>}</header>
    <main>
      <section className="hero"><div><label>● CAMPUS PULSE · UPDATED LIVE</label><h1>{role === 'student' ? 'Every event on campus. Zero friction.' : 'Make campus happen.'}</h1><p>{role === 'student' ? 'Explore what’s happening across campus, track live seat counts, and register in a tap.' : 'Create events and keep every seat accounted for.'}</p></div><div className="metric"><span>EVENTS AVAILABLE RIGHT NOW</span><strong>{visible.length}</strong><div className="metric-bottom"><div><b>{role === 'student' ? mine.length : visible.reduce((total, event) => total + count(event.id), 0)}</b><small>{role === 'student' ? 'Your registrations' : 'Total applicants'}</small></div><div><b>{visible.filter(event => event.status === 'open').length}</b><small>Open events</small></div></div></div></section>
      <section className="toolbar"><div className="search"><Search size={18}/><input aria-label="Search events" placeholder="Search events, venues, clubs" value={query} onChange={e => setQuery(e.target.value)}/></div><span className="event-total">{visible.length} {visible.length === 1 ? 'event' : 'events'}</span>{role !== 'student' && <button className="primary" onClick={() => setEditing({})}><Plus size={17}/> Create event</button>}<button className="refresh" onClick={() => refresh()}><RotateCcw size={16}/> Refresh</button></section>
      {error && <div role="alert" className="error">{error}</div>}
      {busy ? <div className="empty">Loading live campus events…</div> : !user ? <div className="empty">{localBrowser ? `Choose an existing ${role} profile to continue. No account or password is required.` : 'Could not load your CampusConnect profile. Check the error above and refresh.'}</div> : visible.length === 0 ? <div className="empty">No matching events. {role === 'organizer' ? 'Create your first event.' : 'Check back soon.'}</div> : <section className="grid">{visible.map((event, index) => {
        const registered = count(event.id), remaining = Math.max(0, Number(event.capacity) - registered), joined = mine.some(row => row.event_id === event.id);
        return <article className="card" key={event.id}><div className="cover" style={{ backgroundImage: `linear-gradient(0deg,#101722 0%,transparent 80%),url("${covers[index % covers.length]}")` }}><span className="tag">CAMPUS EVENT</span><span className={`status ${event.status === 'open' ? 'open' : 'closed'}`}>{event.status || 'open'}</span><span className="date"><CalendarDays size={13}/> LIVE EVENT</span></div><div className="card-body"><h2>{event.title}</h2><p className="subline">by {event.organizer_email || users.find(item => item.id === event.organizer_id)?.email || 'Campus organizer'}</p><div className="seatbox"><div className="seatline"><span>{registered} / {event.capacity} registered</span><b>{remaining} spots left</b></div><div className="bar"><i style={{ width: `${Math.min(100, registered / Math.max(Number(event.capacity), 1) * 100)}%` }}/></div></div>{role === 'student' ? <button className="primary wide" disabled={pending === event.id || (!joined && (remaining === 0 || event.status !== 'open'))} onClick={() => joined ? deregister(event.id) : register(event.id)}>{pending === event.id ? 'Working…' : joined ? 'Deregister' : event.status !== 'open' ? 'Closed' : remaining === 0 ? 'Full' : 'Join event →'}</button> : <div className="actions"><button disabled={pending === `attendees-${event.id}`} onClick={() => showAttendees(event)}><Users size={15}/> Applicants ({registered})</button><button aria-label="Edit event" onClick={() => setEditing(event)}><Pencil size={15}/></button><button aria-label="Delete event" onClick={() => remove(event.id)}><Trash2 size={15}/></button></div>}</div></article>;
      })}</section>}
      {role === 'student' && <section className="my-passes"><h2>My registrations <span>{mine.length}</span></h2>{mine.length ? mine.map(row => { const event = events.find(item => item.id === row.event_id); return event ? <div className="pass-row" key={row.id}><span>{event.title}</span><span>{event.status}</span><button disabled={pending === event.id} onClick={() => deregister(event.id)}>Deregister</button></div> : null; }) : <p>Registered events will appear here.</p>}</section>}
    </main>
    {editing && <div className="overlay"><form className="modal" onSubmit={save}><button type="button" className="close" aria-label="Close" onClick={() => setEditing(null)}><X/></button><h2>{editing.id ? 'Edit event' : 'Create event'}</h2><label>Event title</label><input name="title" defaultValue={editing.title || ''} required maxLength="160"/><label>Seat capacity</label><input name="capacity" type="number" min="1" defaultValue={editing.capacity || 30} required/><label>Status</label><select name="status" defaultValue={editing.status || 'open'}><option value="open">Open</option><option value="closed">Closed</option></select><button disabled={pending === 'save'} className="primary">{pending === 'save' ? 'Saving…' : 'Save event'}</button></form></div>}
    {attendees && <div className="overlay"><div className="modal"><button className="close" aria-label="Close applicants" onClick={() => setAttendees(null)}><X/></button><h2>{attendees.event.title} · Applicants</h2><p>{attendees.rows.length} registered</p>{attendees.rows.length ? attendees.rows.map(row => <p className="attendee" key={row.id}>{row.student?.email || row.user_id}<small>{new Date(row.created_at).toLocaleString()}</small></p>) : <p>No registrations yet.</p>}</div></div>}
  </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
