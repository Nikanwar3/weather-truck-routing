export default function HeatmapSlider({ enabled, hour, onToggle, onChange, referenceTime }) {
  const label = referenceTime
    ? new Date(new Date(referenceTime).getTime() + hour * 3600 * 1000).toLocaleString()
    : "";

  return (
    <div className="heatmap-slider">
      <label className="heatmap-toggle">
        <input type="checkbox" checked={enabled} onChange={(e) => onToggle(e.target.checked)} />
        Show 0–48h weather heatmap along the corridor
      </label>
      {enabled && (
        <div className="slider-row">
          <input
            type="range"
            min={0}
            max={48}
            step={1}
            value={hour}
            onChange={(e) => onChange(Number(e.target.value))}
          />
          <span>
            +{hour}h {label && `(${label})`}
          </span>
        </div>
      )}
    </div>
  );
}
