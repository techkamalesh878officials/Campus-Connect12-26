import React, { useState } from 'react';
import { ArrowRight, Eye, EyeOff, KeyRound, Mail, Ticket, UserRound } from 'lucide-react';
import './auth.css';

export default function AuthScreen({ client, configMissing, initialMode = 'signin', onRecoveryComplete }) {
  const [mode, setMode] = useState(initialMode);
  const [role, setRole] = useState('student');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault(); setPending(true); setError(''); setMessage('');
    try {
      if (mode === 'signup') {
        const { data, error: authError } = await client.auth.signUp({ email: email.trim(), password, options: { data: { role }, emailRedirectTo: window.location.origin } });
        if (authError) throw authError;
        if (!data.session) setMessage('Check your email to confirm the account, then come back and sign in.');
        else setMessage('Account created. Loading your CampusConnect profile…');
      } else if (mode === 'recovery') {
        const { error: authError } = await client.auth.updateUser({ password });
        if (authError) throw authError;
        setMessage('Password updated. Your account is ready.');
        onRecoveryComplete?.();
      } else {
        const { error: authError } = await client.auth.signInWithPassword({ email: email.trim(), password });
        if (authError) throw authError;
      }
    } catch (err) { setError(err.message || 'Could not complete authentication.'); }
    finally { setPending(false); }
  }
  async function resetPassword() {
    setError(''); setMessage('');
    if (!email.trim()) { setError('Enter your email first.'); return; }
    try {
      const { error: authError } = await client.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${window.location.origin}/` });
      if (authError) throw authError;
      setMessage('Password reset email sent.');
    } catch (authError) { setError(authError.message || 'Could not send the password reset email.'); }
  }
  const recovery = mode === 'recovery';
  return <div className="auth-page"><div className="auth-glow"/><section className="auth-card"><div className="auth-brand"><span className="auth-logo"><Ticket size={21}/></span><span>Campus<b>Connect</b></span></div><div className="auth-eyebrow">OPEN CAMPUS NETWORK · {recovery ? 'RESET PASSWORD' : mode === 'signin' ? 'WELCOME BACK' : 'JOIN THE COMMUNITY'}</div><h1>{recovery ? 'Choose a new password.' : mode === 'signin' ? 'Good to see you.' : 'Find your campus people.'}</h1><p className="auth-lead">{recovery ? 'Set a new password for your CampusConnect account.' : mode === 'signin' ? 'Sign in to discover and manage campus events.' : 'Create a profile to save your place at the next campus event.'}</p>
    {configMissing ? <div className="auth-message auth-error">Add `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` to the Vercel project environment variables, then redeploy.</div> : <form onSubmit={submit}>
      {mode === 'signup' && <label className="auth-label">I’m joining as<select value={role} onChange={e=>setRole(e.target.value)}><option value="student">Student</option><option value="organizer">Organizer</option></select></label>}
      {!recovery && <label className="auth-label">University email<span className="auth-input"><Mail size={17}/><input type="email" value={email} onChange={e=>setEmail(e.target.value)} autoComplete="email" placeholder="you@university.edu" required/></span></label>}
      <label className="auth-label">{recovery ? 'New password' : 'Password'}<span className="auth-input"><KeyRound size={17}/><input type={showPassword?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} autoComplete={mode==='signin'?'current-password':'new-password'} minLength="8" placeholder="At least 8 characters" required/><button type="button" aria-label={showPassword?'Hide password':'Show password'} onClick={()=>setShowPassword(!showPassword)}>{showPassword?<EyeOff size={17}/>:<Eye size={17}/>}</button></span></label>
      {error&&<div className="auth-message auth-error" role="alert">{error}</div>}{message&&<div className="auth-message" role="status">{message}</div>}
      <button className="auth-submit" disabled={pending}>{pending?'Please wait…':recovery?'Update password':mode==='signin'?'Sign in':'Create account'}<ArrowRight size={17}/></button>
      {mode==='signin'&&<button type="button" className="auth-link reset" onClick={resetPassword}>Forgot password?</button>}
    </form>}
    {!configMissing&&!recovery&&<div className="auth-switch">{mode==='signin'?<>New to campus? <button onClick={()=>{setMode('signup');setError('');setMessage('')}}>Create an account</button></>:<>Already have an account? <button onClick={()=>{setMode('signin');setError('');setMessage('')}}>Sign in</button></>}</div>}
    <div className="auth-note"><UserRound size={14}/> Admin accounts are provisioned by the CampusConnect administrator.</div>
  </section><footer className="auth-footer">CAMPUSCONNECT · OPEN CAMPUS NETWORK</footer></div>;
}
