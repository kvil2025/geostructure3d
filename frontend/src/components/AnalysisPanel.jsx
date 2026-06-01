import { useState } from 'react';
import DiscontinuityTable from './DiscontinuityTable';
import RMRPanel from './RMRPanel';

export default function AnalysisPanel({ results, selectedPlane, onSelectPlane, onRMRUpdate }) {
  const [activeTab, setActiveTab] = useState('table');

  return (
    <div className="app-panel">
      <div className="tab-bar">
        <div
          className={`tab-item ${activeTab === 'table' ? 'active' : ''}`}
          onClick={() => setActiveTab('table')}
        >
          📐 Planes
        </div>
        <div
          className={`tab-item ${activeTab === 'rmr' ? 'active' : ''}`}
          onClick={() => setActiveTab('rmr')}
        >
          🏔️ RMR
        </div>
        <div
          className={`tab-item ${activeTab === 'spacing' ? 'active' : ''}`}
          onClick={() => setActiveTab('spacing')}
        >
          📏 Spacing
        </div>
      </div>

      <div style={{ overflow: 'auto', height: 'calc(100% - 42px)' }}>
        {activeTab === 'table' && (
          <DiscontinuityTable
            planes={results.planes}
            sets={results.sets}
            selectedPlane={selectedPlane}
            onSelectPlane={onSelectPlane}
          />
        )}

        {activeTab === 'rmr' && (
          <RMRPanel
            rmr={results.rmr}
            qSystem={results.q_system}
            onUpdate={onRMRUpdate}
          />
        )}

        {activeTab === 'spacing' && (
          <SpacingPanel spacings={results.spacings} sets={results.sets} />
        )}
      </div>
    </div>
  );
}

function SpacingPanel({ spacings, sets }) {
  if (!spacings || spacings.length === 0) {
    return (
      <div style={{ padding: 16, color: 'var(--text-muted)', fontSize: '0.8rem' }}>
        No spacing data available.
      </div>
    );
  }

  return (
    <div style={{ padding: 16 }}>
      <div className="panel-section-title"><span className="icon">📏</span> Joint Spacing</div>

      {spacings.map((sp, idx) => {
        const setInfo = sets?.sets?.find(s => s.id === sp.set_id);
        return (
          <div key={sp.set_id} className="glass-card" style={{ marginBottom: 10, padding: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
              <div style={{
                width: 10, height: 10, borderRadius: 3,
                background: setInfo?.color || '#888',
              }} />
              <span style={{ fontSize: '0.82rem', fontWeight: 500 }}>Set {sp.set_id + 1}</span>
            </div>

            {sp.mean_spacing !== null ? (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Mean Spacing</span>
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--accent)' }}>
                    {sp.mean_spacing} m
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Measurements</span>
                  <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
                    {sp.spacings?.length || 0}
                  </span>
                </div>
                {/* Mini bar chart of individual spacings */}
                {sp.spacings && sp.spacings.length > 0 && (
                  <div style={{ display: 'flex', gap: 2, marginTop: 8, alignItems: 'end', height: 30 }}>
                    {sp.spacings.map((val, i) => {
                      const maxVal = Math.max(...sp.spacings);
                      const h = (val / maxVal) * 28;
                      return (
                        <div
                          key={i}
                          style={{
                            width: `${100 / sp.spacings.length}%`,
                            height: h,
                            background: setInfo?.color || '#888',
                            borderRadius: 2,
                            opacity: 0.6,
                          }}
                          title={`${val} m`}
                        />
                      );
                    })}
                  </div>
                )}
              </>
            ) : (
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Insufficient data for spacing calculation
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
