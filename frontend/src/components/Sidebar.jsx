import StereonetPlot from './StereonetPlot';

const SET_COLORS = ['#EF4444', '#3B82F6', '#22C55E', '#F59E0B', '#06B6D4', '#D4AF37'];

export default function Sidebar({ results, selectedPlane, onSelectPlane, colorMode, onColorModeChange }) {
  if (!results) return null;

  const { sets, stereonet, metadata } = results;

  return (
    <div className="app-sidebar">
      {/* Metadata */}
      <div className="panel-section" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 12, marginBottom: 8 }}>
        <div className="panel-section-title"><span className="icon">📊</span> Summary</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px 12px' }}>
          <StatItem label="Points" value={metadata?.processed_points?.toLocaleString()} />
          <StatItem label="Planes" value={results.planes?.length} />
          <StatItem label="Sets" value={sets?.n_sets} />
          <StatItem label="Time" value={`${metadata?.processing_time}s`} />
        </div>
      </div>

      {/* Color Mode */}
      <div className="panel-section" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 12, marginBottom: 8 }}>
        <div className="panel-section-title"><span className="icon">🎨</span> Color Mode</div>
        <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
          {[
            { id: 'sets', label: 'Sets', icon: '🎨' },
            { id: 'planes', label: 'Planes', icon: '📐' },
            { id: 'elevation', label: 'Height', icon: '📊' },
            { id: 'rgb', label: 'RGB', icon: '🖼️' },
          ].map(mode => (
            <button
              key={mode.id}
              className={`btn btn-sm ${colorMode === mode.id ? 'btn-accent' : 'btn-ghost'}`}
              onClick={() => onColorModeChange(mode.id)}
              style={{ fontSize: '0.7rem' }}
            >
              {mode.icon} {mode.label}
            </button>
          ))}
        </div>
      </div>

      {/* Set Legend */}
      <div className="panel-section" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 12, marginBottom: 8 }}>
        <div className="panel-section-title"><span className="icon">📋</span> Discontinuity Sets</div>
        <div className="set-legend">
          {sets?.sets?.map((s, i) => (
            <div
              key={s.id}
              className="set-legend-item"
              onClick={() => {
                // Select first plane in this set
                const planeId = s.plane_ids?.[0];
                onSelectPlane(selectedPlane === planeId ? null : planeId);
              }}
            >
              <div className="color-swatch" style={{ background: s.color || SET_COLORS[i] }} />
              <div className="info">
                <div className="set-name">Set {s.id + 1}</div>
                <div className="set-orient">
                  {s.mean_orientation?.dip}° / {s.mean_orientation?.dip_direction}°
                </div>
              </div>
              <span className="count">{s.n_planes}p</span>
            </div>
          ))}
        </div>
      </div>

      {/* Stereonet */}
      <div className="panel-section">
        {stereonet && (
          <StereonetPlot
            stereonet={stereonet}
            selectedPlane={selectedPlane}
            onSelectPlane={onSelectPlane}
            width={248}
            height={248}
          />
        )}
      </div>
    </div>
  );
}

function StatItem({ label, value }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
      <span style={{ color: 'var(--text-muted)' }}>{label}</span>
      <span style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontWeight: 500 }}>{value}</span>
    </div>
  );
}
