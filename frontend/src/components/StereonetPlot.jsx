import { useRef, useEffect } from 'react';

const SET_COLORS = ['#EF4444', '#3B82F6', '#22C55E', '#F59E0B', '#06B6D4', '#D4AF37'];

export default function StereonetPlot({ stereonet, selectedPlane, onSelectPlane, width = 280, height = 280 }) {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!svgRef.current || !stereonet) return;
    renderStereonet();
  }, [stereonet, selectedPlane, width, height]);

  const renderStereonet = () => {
    const svg = svgRef.current;
    // Clear existing content
    while (svg.firstChild) svg.removeChild(svg.firstChild);

    const cx = width / 2;
    const cy = height / 2;
    const radius = Math.min(width, height) / 2 - 30;

    // Background
    const bgCircle = createSVG('circle', {
      cx, cy, r: radius,
      fill: 'rgba(0,0,0,0.4)',
      stroke: 'rgba(255,255,255,0.2)',
      'stroke-width': 1.5,
    });
    svg.appendChild(bgCircle);

    // Grid circles (equal-area)
    [0.25, 0.5, 0.75].forEach(frac => {
      const gridR = radius * Math.sqrt(frac);
      svg.appendChild(createSVG('circle', {
        cx, cy, r: gridR,
        class: 'grid-line',
      }));
    });

    // Cross lines
    svg.appendChild(createSVG('line', {
      x1: cx - radius, y1: cy, x2: cx + radius, y2: cy,
      class: 'grid-line',
    }));
    svg.appendChild(createSVG('line', {
      x1: cx, y1: cy - radius, x2: cx, y2: cy + radius,
      class: 'grid-line',
    }));

    // Cardinal directions
    const labels = [
      { text: 'N', x: cx, y: cy - radius - 10 },
      { text: 'S', x: cx, y: cy + radius + 16 },
      { text: 'E', x: cx + radius + 12, y: cy + 4 },
      { text: 'W', x: cx - radius - 12, y: cy + 4 },
    ];
    labels.forEach(({ text, x, y }) => {
      const label = createSVG('text', {
        x, y, class: 'cardinal-label',
        'text-anchor': 'middle',
        'dominant-baseline': 'middle',
      });
      label.textContent = text;
      svg.appendChild(label);
    });

    // Great circles
    if (stereonet.great_circles) {
      stereonet.great_circles.forEach(gc => {
        if (gc.points.length < 2) return;

        const pathData = gc.points.map((pt, i) => {
          const px = cx + pt[0] * radius;
          const py = cy - pt[1] * radius; // Flip Y
          return `${i === 0 ? 'M' : 'L'} ${px} ${py}`;
        }).join(' ');

        const path = createSVG('path', {
          d: pathData,
          class: 'great-circle',
          stroke: gc.color,
          'stroke-width': 2.5,
          'stroke-opacity': 0.7,
        });

        // Tooltip
        path.addEventListener('mouseenter', (e) => {
          path.setAttribute('stroke-opacity', '1');
          path.setAttribute('stroke-width', '3.5');
        });
        path.addEventListener('mouseleave', () => {
          path.setAttribute('stroke-opacity', '0.7');
          path.setAttribute('stroke-width', '2.5');
        });

        svg.appendChild(path);
      });
    }

    // Poles
    if (stereonet.poles) {
      stereonet.poles.forEach(pole => {
        const px = cx + pole.x * radius;
        const py = cy - pole.y * radius;

        const isSelected = selectedPlane === pole.plane_id;

        const circle = createSVG('circle', {
          cx: px, cy: py,
          r: isSelected ? 6 : 4,
          fill: pole.color,
          stroke: isSelected ? '#fff' : 'rgba(0,0,0,0.5)',
          'stroke-width': isSelected ? 2 : 1,
          class: 'pole',
          opacity: isSelected || selectedPlane === null ? 1 : 0.3,
        });

        circle.addEventListener('click', () => {
          if (onSelectPlane) {
            onSelectPlane(selectedPlane === pole.plane_id ? null : pole.plane_id);
          }
        });

        // Tooltip on hover
        circle.addEventListener('mouseenter', (e) => {
          showTooltip(svg, e, pole, cx, cy, radius);
        });
        circle.addEventListener('mouseleave', () => {
          removeTooltip(svg);
        });

        svg.appendChild(circle);
      });
    }

    // Title annotation
    const titleGroup = createSVG('text', {
      x: cx, y: cy + radius + 28,
      'text-anchor': 'middle',
      fill: 'rgba(255,255,255,0.3)',
      'font-size': '9',
      'font-family': 'var(--font-mono)',
    });
    titleGroup.textContent = 'Schmidt Equal-Area (Lower Hemisphere)';
    svg.appendChild(titleGroup);
  };

  return (
    <div className="stereonet-container">
      <h4>📐 Stereonet</h4>
      <svg
        ref={svgRef}
        className="stereonet-svg"
        width={width}
        height={height + 20}
        viewBox={`0 0 ${width} ${height + 20}`}
      />
    </div>
  );
}

function createSVG(tag, attrs = {}) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs).forEach(([key, val]) => {
    el.setAttribute(key, val);
  });
  return el;
}

function showTooltip(svg, event, pole, cx, cy, radius) {
  removeTooltip(svg);

  const group = createSVG('g', { class: 'pole-tooltip' });

  const px = cx + pole.x * radius;
  const py = cy - pole.y * radius;

  const text = `Dip: ${pole.dip}° | DD: ${pole.dip_direction}° | Strike: ${pole.strike}°`;
  const rect = createSVG('rect', {
    x: px + 8, y: py - 20,
    width: text.length * 5.5 + 12,
    height: 22,
    rx: 4,
    fill: 'rgba(0,0,0,0.9)',
    stroke: 'rgba(255,255,255,0.15)',
    'stroke-width': 0.5,
  });

  const label = createSVG('text', {
    x: px + 14, y: py - 6,
    fill: '#fff',
    'font-size': '9',
    'font-family': 'var(--font-mono)',
  });
  label.textContent = text;

  group.appendChild(rect);
  group.appendChild(label);
  svg.appendChild(group);
}

function removeTooltip(svg) {
  const existing = svg.querySelector('.pole-tooltip');
  if (existing) existing.remove();
}
