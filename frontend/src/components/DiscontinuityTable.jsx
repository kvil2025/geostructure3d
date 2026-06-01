const SET_COLORS = ['#EF4444', '#3B82F6', '#22C55E', '#F59E0B', '#06B6D4', '#D4AF37'];

export default function DiscontinuityTable({ planes, sets, selectedPlane, onSelectPlane }) {
  if (!planes || planes.length === 0) {
    return (
      <div style={{ padding: 16, color: 'var(--text-muted)', fontSize: '0.8rem' }}>
        No discontinuities detected.
      </div>
    );
  }

  return (
    <div style={{ padding: 0 }}>
      <table className="disc-table">
        <thead>
          <tr>
            <th>Set</th>
            <th>ID</th>
            <th>Dip (°)</th>
            <th>DD (°)</th>
            <th>Strike (°)</th>
            <th>Area (m²)</th>
            <th>Pts</th>
          </tr>
        </thead>
        <tbody>
          {planes.map((plane, idx) => {
            const setId = sets?.labels?.[plane.id] ?? 0;
            const setColor = SET_COLORS[setId % SET_COLORS.length];
            const orient = plane.orientation || {};
            const isSelected = selectedPlane === plane.id;

            return (
              <tr
                key={plane.id}
                className={isSelected ? 'selected' : ''}
                onClick={() => onSelectPlane(isSelected ? null : plane.id)}
              >
                <td>
                  <span className="set-dot" style={{ background: setColor }} />
                  {setId + 1}
                </td>
                <td>{plane.id}</td>
                <td>{orient.dip ?? '—'}</td>
                <td>{orient.dip_direction ?? '—'}</td>
                <td>{orient.strike ?? '—'}</td>
                <td>{plane.area_estimate ?? '—'}</td>
                <td>{plane.num_points?.toLocaleString() ?? '—'}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
