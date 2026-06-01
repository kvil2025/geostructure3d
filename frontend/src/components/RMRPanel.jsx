import { useState, useEffect } from 'react';

export default function RMRPanel({ rmr, qSystem, onUpdate }) {
  const defaultResult = rmr?.default_result;
  const autoParams = rmr?.auto_params;

  const [params, setParams] = useState({
    ucs: 100,
    roughness: 'rough',
    infilling: 'none',
    weathering: 'slightly',
    groundwater: 'dry',
    persistence: 3,
    aperture: 1,
  });

  useEffect(() => {
    if (autoParams?.manual_required) {
      const defaults = {};
      Object.entries(autoParams.manual_required).forEach(([key, val]) => {
        if (typeof val === 'object' && 'default' in val) {
          defaults[key] = val.default;
        }
      });
      setParams(prev => ({ ...prev, ...defaults }));
    }
  }, [autoParams]);

  const handleChange = (key, value) => {
    const newParams = { ...params, [key]: value };
    setParams(newParams);
    if (onUpdate) {
      onUpdate({
        ...autoParams?.auto_filled,
        ...newParams,
      });
    }
  };

  if (!defaultResult) return null;

  const rmrPercent = Math.max(0, Math.min(100, defaultResult.total));

  return (
    <div style={{ padding: 16 }}>
      {/* RMR Score */}
      <div className="glass-card" style={{ padding: 16, marginBottom: 16 }}>
        <div className="panel-section-title" style={{ marginBottom: 8 }}>
          <span className="icon">🏔️</span> Rock Mass Rating (RMR)
        </div>

        <div className="rmr-gauge">
          <div className="rmr-gauge-marker" style={{ left: `${rmrPercent}%` }} />
        </div>

        <div className="rmr-value">
          <span className="score" style={{ color: defaultResult.color }}>{defaultResult.total}</span>
          <span
            className="class-badge"
            style={{ background: defaultResult.color }}
          >
            Class {defaultResult.class}
          </span>
          <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
            {defaultResult.description}
          </span>
        </div>

        <div className="rmr-detail" style={{ marginTop: 16 }}>
          <span className="label">R1 — UCS</span>
          <span className="value">{defaultResult.ratings?.R1_ucs}</span>
          <span className="label">R2 — RQD <span className="auto-badge">AUTO</span></span>
          <span className="value">{defaultResult.ratings?.R2_rqd}</span>
          <span className="label">R3 — Spacing <span className="auto-badge">AUTO</span></span>
          <span className="value">{defaultResult.ratings?.R3_spacing}</span>
          <span className="label">R4 — Condition</span>
          <span className="value">{defaultResult.ratings?.R4_condition}</span>
          <span className="label">R5 — Groundwater</span>
          <span className="value">{defaultResult.ratings?.R5_groundwater}</span>
          <span className="label">R6 — Orientation <span className="auto-badge">AUTO</span></span>
          <span className="value">{defaultResult.ratings?.R6_orientation}</span>
        </div>
      </div>

      {/* Q-System */}
      {qSystem?.default_result && (
        <div className="glass-card" style={{ padding: 16, marginBottom: 16 }}>
          <div className="panel-section-title" style={{ marginBottom: 8 }}>
            <span className="icon">📐</span> Q-System (Barton)
          </div>

          <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginBottom: 12 }}>
            <span style={{ fontSize: '1.8rem', fontWeight: 800, fontFamily: 'var(--font-heading)', color: 'var(--accent)' }}>
              Q = {qSystem.default_result.Q}
            </span>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              {qSystem.default_result.category}
            </span>
          </div>

          <div className="rmr-detail">
            <span className="label">RQD/Jn <span className="auto-badge">AUTO</span></span>
            <span className="value">{qSystem.default_result.ratios?.RQD_Jn}</span>
            <span className="label">Jr/Ja</span>
            <span className="value">{qSystem.default_result.ratios?.Jr_Ja}</span>
            <span className="label">Jw/SRF</span>
            <span className="value">{qSystem.default_result.ratios?.Jw_SRF}</span>
          </div>
        </div>
      )}

      {/* Auto-filled parameters */}
      {autoParams?.auto_filled && (
        <div className="glass-card" style={{ padding: 16, marginBottom: 16 }}>
          <div className="panel-section-title" style={{ marginBottom: 8 }}>
            <span className="icon">🤖</span> Auto-Detected
          </div>
          <div className="rmr-detail">
            <span className="label">RQD</span>
            <span className="value">{autoParams.auto_filled.rqd}%</span>
            <span className="label">Spacing</span>
            <span className="value">{autoParams.auto_filled.spacing} m</span>
            <span className="label">Joint Sets (Jn)</span>
            <span className="value">{autoParams.auto_filled.jn}</span>
            <span className="label">Volumetric Jv</span>
            <span className="value">{autoParams.auto_filled.jv}</span>
          </div>
        </div>
      )}

      {/* Manual Inputs */}
      <div className="glass-card" style={{ padding: 16 }}>
        <div className="panel-section-title" style={{ marginBottom: 8 }}>
          <span className="icon">✏️</span> Manual Parameters
        </div>

        <div className="rmr-input-group">
          <label>UCS (MPa)</label>
          <input
            type="number"
            value={params.ucs}
            onChange={(e) => handleChange('ucs', parseFloat(e.target.value) || 0)}
            min={0} max={300} step={5}
          />
        </div>

        <div className="rmr-input-group">
          <label>Roughness</label>
          <select value={params.roughness} onChange={(e) => handleChange('roughness', e.target.value)}>
            <option value="very_rough">Very Rough</option>
            <option value="rough">Rough</option>
            <option value="slightly_rough">Slightly Rough</option>
            <option value="smooth">Smooth</option>
            <option value="slickensided">Slickensided</option>
          </select>
        </div>

        <div className="rmr-input-group">
          <label>Infilling</label>
          <select value={params.infilling} onChange={(e) => handleChange('infilling', e.target.value)}>
            <option value="none">None</option>
            <option value="hard_lt5">Hard &lt; 5mm</option>
            <option value="hard_gt5">Hard &gt; 5mm</option>
            <option value="soft_lt5">Soft &lt; 5mm</option>
            <option value="soft_gt5">Soft &gt; 5mm</option>
          </select>
        </div>

        <div className="rmr-input-group">
          <label>Weathering</label>
          <select value={params.weathering} onChange={(e) => handleChange('weathering', e.target.value)}>
            <option value="unweathered">Unweathered</option>
            <option value="slightly">Slightly Weathered</option>
            <option value="moderately">Moderately Weathered</option>
            <option value="highly">Highly Weathered</option>
            <option value="decomposed">Decomposed</option>
          </select>
        </div>

        <div className="rmr-input-group">
          <label>Groundwater</label>
          <select value={params.groundwater} onChange={(e) => handleChange('groundwater', e.target.value)}>
            <option value="dry">Completely Dry</option>
            <option value="damp">Damp</option>
            <option value="wet">Wet</option>
            <option value="dripping">Dripping</option>
            <option value="flowing">Flowing</option>
          </select>
        </div>

        <div className="rmr-input-group">
          <label>Persistence (m)</label>
          <input
            type="number"
            value={params.persistence}
            onChange={(e) => handleChange('persistence', parseFloat(e.target.value) || 0)}
            min={0} max={30} step={0.5}
          />
        </div>

        <div className="rmr-input-group">
          <label>Aperture (mm)</label>
          <input
            type="number"
            value={params.aperture}
            onChange={(e) => handleChange('aperture', parseFloat(e.target.value) || 0)}
            min={0} max={20} step={0.1}
          />
        </div>
      </div>
    </div>
  );
}
