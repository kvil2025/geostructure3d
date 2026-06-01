export default function Header({ session, results, onReset }) {
  return (
    <header className="app-header">
      <div className="header-brand">
        <div className="logo-icon">🪨</div>
        <h1>GeoStructure3D</h1>
        <span className="version">MVP v0.1</span>
      </div>

      <div className="header-actions">
        {session && (
          <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
            {session.filename}
          </span>
        )}
        {results && (
          <>
            <span style={{
              fontSize: '0.72rem',
              padding: '3px 8px',
              background: 'rgba(34, 197, 94, 0.15)',
              color: 'var(--success)',
              borderRadius: '4px',
              fontFamily: 'var(--font-mono)',
            }}>
              {results.planes?.length || 0} planes · {results.sets?.n_sets || 0} sets
            </span>
            <button className="btn btn-ghost btn-sm" onClick={onReset}>
              New Analysis
            </button>
          </>
        )}
      </div>
    </header>
  );
}
