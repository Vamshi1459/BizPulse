import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { createStaff, getTeam, setStaffActive } from './api'
import type { StaffMember } from './api'
import './Products.css'

export default function Team() {
  const [members, setMembers] = useState<StaffMember[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [busy, setBusy] = useState(false)
  const [reload, setReload] = useState(0)
  const [pending, setPending] = useState<StaffMember | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    getTeam(controller.signal).then(setMembers).catch((err: Error) => { if (!controller.signal.aborted) setError(err.message) }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [reload])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      await createStaff(username, password)
      setUsername(''); setPassword(''); setShowForm(false); setMessage('Staff account created.')
      setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to create staff.') }
    finally { setBusy(false) }
  }

  async function toggleAccess() {
    if (!pending) return
    setBusy(true); setError('')
    try {
      await setStaffActive(pending.id, !pending.is_active)
      setMessage(pending.is_active ? 'Staff access disabled.' : 'Staff access enabled.')
      setReload((value) => value + 1)
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to change access.') }
    finally { setBusy(false); setPending(null) }
  }

  return <section className="inventory-page">
    <div className="inventory-heading"><div><p className="eyebrow">PHASE 04 · OWNER ONLY</p><h1>Team access</h1><p className="inventory-subtitle">Create staff accounts and control their access to the workspace.</p></div><button className="button" onClick={() => { setShowForm(true); setError('') }}>+ Add staff</button></div>
    {message && <div className="feedback success" role="status">{message}</div>}
    {error && <div className="feedback error" role="alert">{error}</div>}
    {showForm && <form className="card product-form" onSubmit={submit}><div className="form-heading"><h2>Create staff account</h2><button className="text-button" type="button" onClick={() => { setShowForm(false); setPassword('') }} disabled={busy}>Close</button></div>
      <div className="form-grid"><label>Username<input required maxLength={150} autoComplete="off" value={username} onChange={(e) => setUsername(e.target.value)} /></label><label>Initial password<input required type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label></div>
      <p className="inventory-subtitle">Use a unique, strong password. Staff can view products, manage customer details and record sales, but cannot modify inventory, delete customers or cancel sales.</p>
      <div className="form-actions"><button type="button" className="secondary-button" disabled={busy} onClick={() => {setShowForm(false);setPassword('')}}>Cancel</button><button className="button" type="submit" disabled={busy}>{busy ? 'Creating…' : 'Create staff'}</button></div>
    </form>}
    {pending && <div className="card delete-confirm"><strong>{pending.is_active ? 'Disable' : 'Enable'} {pending.username}?</strong><div className="form-actions"><button className="secondary-button" disabled={busy} onClick={() => setPending(null)}>Cancel</button><button className="button" disabled={busy} onClick={toggleAccess}>Confirm</button></div></div>}
    <div className="card inventory-table"><div className="inventory-toolbar"><div><h2>Staff directory</h2><p>{members.length} staff accounts</p></div></div>{loading ? <p className="empty-state">Loading staff…</p> : members.length === 0 ? <p className="empty-state">No staff accounts yet.</p> : <div className="table-scroll"><table><thead><tr><th>Username</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{members.map((member) => <tr key={member.id}><td>{member.username}</td><td>Staff</td><td><span className={'stock-badge ' + (member.is_active ? 'in_stock' : 'out_of_stock')}>{member.is_active ? 'Active' : 'Disabled'}</span></td><td><button className="text-button" onClick={() => setPending(member)}>{member.is_active ? 'Disable' : 'Enable'}</button></td></tr>)}</tbody></table></div>}</div>
  </section>
}

