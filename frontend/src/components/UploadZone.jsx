import { useCallback, useState, useRef } from 'react';

export default function UploadZone({ onUpload, onGenerateSynthetic }) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) onUpload(file);
  }, [onUpload]);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    setDragging(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setDragging(false);
  }, []);

  const handleFileSelect = useCallback((e) => {
    const file = e.target?.files?.[0];
    if (file) onUpload(file);
  }, [onUpload]);

  return (
    <div className="upload-container">
      <div
        className={`upload-zone ${dragging ? 'dragging' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => inputRef.current?.click()}
      >
        <div className="icon">📡</div>
        <h2>Upload Point Cloud</h2>
        <p>Drag & drop a LiDAR scan or drone survey file</p>
        <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 4 }}>
          From iPhone/iPad LiDAR · Drone photogrammetry · CloudCompare
        </p>

        <div className="formats">
          {['.PLY', '.LAS', '.LAZ', '.PCD', '.OBJ', '.XYZ'].map(fmt => (
            <span key={fmt} className="format-badge">{fmt}</span>
          ))}
        </div>

        <input
          ref={inputRef}
          type="file"
          accept=".ply,.las,.laz,.pcd,.obj,.xyz,.pts"
          onChange={handleFileSelect}
        />
      </div>

      <div style={{ marginTop: 32, textAlign: 'center' }}>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 12 }}>
          No data yet? Try with a synthetic outcrop:
        </p>
        <button className="btn btn-accent" onClick={onGenerateSynthetic}>
          🧪 Generate Synthetic Outcrop
        </button>
        <p style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 8 }}>
          Creates a rock face with 3 known joint sets for testing
        </p>
      </div>

      <div style={{
        marginTop: 48,
        display: 'grid',
        gridTemplateColumns: 'repeat(3, 1fr)',
        gap: 24,
        maxWidth: 700,
        width: '100%',
      }}>
        {[
          { icon: '📱', title: 'iPhone/iPad LiDAR', desc: '3D Scanner App, Polycam, SiteScape → PLY/LAS' },
          { icon: '🚁', title: 'Drone Survey', desc: 'OpenDroneMap, WebODM → LAS/LAZ point clouds' },
          { icon: '🖥️', title: 'Direct File', desc: 'CloudCompare, QGIS exports → PLY/PCD/OBJ' },
        ].map(item => (
          <div key={item.title} className="glass-card" style={{ textAlign: 'center', padding: 20 }}>
            <div style={{ fontSize: 28, marginBottom: 8 }}>{item.icon}</div>
            <h4 style={{ fontSize: '0.85rem', marginBottom: 6 }}>{item.title}</h4>
            <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', lineHeight: 1.5 }}>{item.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
