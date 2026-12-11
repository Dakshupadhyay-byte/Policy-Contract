import React, { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BookOpen, FileText, Plus, Send, Trash2, ExternalLink, ShieldCheck, PanelRightClose } from 'lucide-react'
import './style.css'

type Document = { id: string; name: string; pages: number }
type Health = { status: string; embedding_model: string; llm_provider: string; llm_configured: boolean }
type Source = { chunk_id: string; document_id: string; page: number; quote: string }
type Message = { role: 'user' | 'assistant'; text: string; citations?: Source[]; evidence?: Source[]; error?: boolean; source_type?: string }
const base = '/api/v1'
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(base + path, init)
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.detail || `Request failed (${response.status})`) }
  return response.status === 204 ? undefined as T : response.json()
}

function App() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [selected, setSelected] = useState<string>('')
  const [messages, setMessages] = useState<Message[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [health, setHealth] = useState<Health | null>(null)
  const [sources, setSources] = useState<Source[]>([])
  const fileRef = useRef<HTMLInputElement>(null)
  const endRef = useRef<HTMLDivElement>(null)
  const active = documents.find(item => item.id === selected)
  const suggested = active?.name.includes('pima')
    ? ['When do employees start accruing sick leave?', 'Can sick leave be used in place of annual leave?', 'What is the maximum sick leave pay per day for eligible retirees?']
    : active?.name.includes('mit')
      ? ['Does the MIT License permit selling copies of the software?', 'What notice must be included in substantial copies?', 'Does the MIT License provide a warranty?']
      : active?.name.includes('mozilla')
        ? ['Are Mozilla websites directed to children under thirteen?', 'Can users request deletion of their personal information?', 'Can visitors decline cookies?']
        : ['What does this document say about its main policy?', 'What conditions or exceptions apply?', 'Which page supports the answer?']
  const refresh = async () => { const list = await request<Document[]>('/documents'); setDocuments(list); setSelected(current => list.some(item => item.id === current) ? current : list[0]?.id || '') }
  useEffect(() => { refresh().catch(err => setError(err.message)); request<Health>('/health/ready').then(setHealth).catch(() => setHealth(null)) }, [])
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, busy])
  const upload = async (file?: File) => {
    if (!file) return
    setError(''); setUploading(true)
    try {
      const form = new FormData(); form.append('file', file)
      const added = await request<Document>('/documents', { method: 'POST', body: form })
      await refresh(); setSelected(added.id); setMessages([]); setSources([])
    } catch (err) { setError((err as Error).message) } finally { setUploading(false); if (fileRef.current) fileRef.current.value = '' }
  }
  const remove = async (id: string) => { if (!window.confirm('Delete this document and its index?')) return; try { await request(`/documents/${id}`, { method: 'DELETE' }); await refresh(); setMessages([]); setSources([]) } catch (err) { setError((err as Error).message) } }
  const ask = async (text = question) => {
    if (!selected || !text.trim() || busy) return
    setQuestion(''); setBusy(true); setError('')
    setMessages(items => [...items, { role: 'user', text }])
    try {
      const result = await request<{ answer: string; citations: Source[]; evidence: Source[]; source_type: string }>('/questions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ document_id: selected, question: text }) })
      setMessages(items => [...items, { role: 'assistant', text: result.answer, citations: result.citations, evidence: result.evidence, source_type: result.source_type }])
      setSources(result.citations.length ? result.citations : result.evidence)
    } catch (err) { setMessages(items => [...items, { role: 'assistant', text: (err as Error).message, error: true }]) } finally { setBusy(false) }
  }
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><BookOpen size={20}/></div><div><strong style={{fontSize:14}}>Policy & Contract Q&A</strong><span>DOCUMENT INTELLIGENCE</span></div></div>
      <div className="side-heading">WORKSPACE <button onClick={() => fileRef.current?.click()} title="Upload PDF"><Plus size={17}/></button></div>
      <input ref={fileRef} type="file" accept="application/pdf,.pdf" hidden onChange={event => upload(event.target.files?.[0])}/>
      <button className="upload" onClick={() => fileRef.current?.click()} disabled={uploading}><Plus size={17}/>{uploading ? 'Embedding PDF…' : 'Upload document'}</button>
      <p className="side-label">DOCUMENT LIBRARY <span>{documents.length}</span></p>
      <div className="doc-list">{documents.length ? documents.map(doc => <div key={doc.id} className={`doc ${selected === doc.id ? 'active' : ''}`}><button className="doc-main" onClick={() => { setSelected(doc.id); setMessages([]); setSources([]) }}><FileText size={18}/><span><b>{doc.name}</b><small>{doc.pages} {doc.pages === 1 ? 'page' : 'pages'} · Ready</small></span></button><button className="delete" title="Delete document" onClick={() => remove(doc.id)}><Trash2 size={14}/></button></div>) : <p className="empty-side">Upload a PDF to begin.</p>}</div>
      <div className="sidebar-footer"><ShieldCheck size={16}/><span>Local embeddings · {health?.llm_configured ? `${health.llm_provider} configured` : 'Cloud API key required'}</span></div>
    </aside>
    <main className="conversation">
      <header className="topbar"><div><span className="eyebrow">DOCUMENT CONVERSATION</span><h1>{active?.name || 'Ask your documents'}</h1></div><button className="clear" onClick={() => { setMessages([]); setSources([]) }}>Clear chat</button></header>
      {error && <div className="banner">{error}<button onClick={() => setError('')}>Dismiss</button></div>}
      <div className="chat-scroll">{messages.length === 0 ? <div className="welcome"><div className="welcome-symbol"><BookOpen size={29}/></div><h2>Answers with evidence.</h2><p>Select a document, then ask a question. Every answer is checked against an exact passage and PDF page.</p><div className="suggestions">{suggested.map(item => <button key={item} disabled={!selected} onClick={() => ask(item)}>{item}<span>↗</span></button>)}</div></div> : <div className="messages">{messages.map((message, index) => <div key={index} className={`message ${message.role}`}><div className="avatar">{message.role === 'assistant' ? <BookOpen size={16}/> : 'Y'}</div><div className="message-body"><div className="speaker">{message.role === 'assistant' ? (message.source_type === 'verified_faq' ? 'Verified sample FAQ' : message.source_type === 'ai_generated' ? 'AI-generated answer' : 'Document search') : 'You'}</div><p className={message.error ? 'error-text' : ''}>{message.text}</p>{message.citations?.map((cite, i) => <button className="citation-chip" key={cite.chunk_id} onClick={() => setSources([cite])}>[{i + 1}] {documents.find(doc => doc.id === cite.document_id)?.name} · p. {cite.page}</button>)}</div></div>)}{busy && <div className="message assistant"><div className="avatar"><BookOpen size={16}/></div><div className="message-body"><div className="speaker">Clausewise</div><p className="thinking">Retrieving and verifying evidence…</p></div></div>}<div ref={endRef}/></div>}</div>
      <div className="composer-wrap"><form className="composer" onSubmit={event => { event.preventDefault(); ask() }}><textarea value={question} onChange={event => setQuestion(event.target.value)} placeholder={selected ? 'Ask a question about this document…' : 'Upload or select a document first…'} disabled={!selected || busy} rows={2} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); ask() } }}/><button type="submit" disabled={!selected || !question.trim() || busy} title="Send question"><Send size={18}/></button></form><p>AI can make mistakes. Confirm important decisions against the original PDF. Retrieved passages are sent to {health?.llm_provider || 'the configured cloud provider'} for generation.</p></div>
    </main>
    <aside className="evidence"><div className="evidence-header"><div><span className="eyebrow">SOURCE MATERIAL</span><h2>Evidence</h2></div><PanelRightClose size={19}/></div>{active ? <><div className="source-doc"><FileText size={18}/><div><strong>{active.name}</strong><small>{active.pages} pages</small></div><a href={`${base}/documents/${active.id}/file`} target="_blank" rel="noreferrer" title="Open PDF"><ExternalLink size={17}/></a></div><div className="evidence-scroll">{sources.length ? sources.map((source, i) => <details className="source" key={source.chunk_id} open={i === 0}><summary><span className="source-number">{i + 1}</span><span><b>Page {source.page}</b><small>{documents.find(doc => doc.id === source.document_id)?.name}</small></span><a href={`${base}/documents/${source.document_id}/file#page=${source.page}`} target="_blank" rel="noreferrer" onClick={event => event.stopPropagation()}><ExternalLink size={15}/></a></summary><blockquote>{source.quote}</blockquote></details>) : <div className="empty-evidence"><BookOpen size={25}/><p>Relevant passages and verified citations will appear here.</p></div>}</div></> : <div className="empty-evidence"><FileText size={25}/><p>No document selected yet.</p></div>}<div className="evidence-footer">Quotations are sourced from extracted PDF text. Page numbers refer to physical PDF pages.</div></aside>
  </div>
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>)
