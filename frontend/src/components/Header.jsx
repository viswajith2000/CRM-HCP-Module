export default function Header() {
  return (
    <header className="header">
      <div className="brand">
        <span className="brand-mark">⚕</span>
        <div>
          <h1>AI-First CRM</h1>
          <span className="brand-sub">HCP Module — Field Rep Console</span>
        </div>
      </div>
      <div className="header-right">
        <span className="badge">LangGraph + Groq</span>
        <span className="avatar">FR</span>
      </div>
    </header>
  )
}
