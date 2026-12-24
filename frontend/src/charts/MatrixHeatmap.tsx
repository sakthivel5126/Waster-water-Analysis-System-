interface HeatmapProps {
  labels: string[];
  matrix: number[][];
  mode: 'confusion' | 'correlation';
}

export function MatrixHeatmap({ labels, matrix, mode }: HeatmapProps) {
  const maxVal = mode === 'confusion' ? Math.max(1, ...matrix.flat()) : 1;

  const getCellStyle = (val: number) => {
    if (mode === 'confusion') {
      const intensity = val / maxVal;
      const bg = `rgba(37, 99, 235, ${0.08 + intensity * 0.82})`;
      return {
        backgroundColor: bg,
        color: intensity > 0.5 ? '#ffffff' : undefined,
      };
    }
    // Correlation: -1 (rose) .. 0 (neutral) .. +1 (blue)
    const clamped = Math.max(-1, Math.min(1, val));
    if (clamped >= 0) {
      return {
        backgroundColor: `rgba(37, 99, 235, ${clamped * 0.78})`,
        color: clamped > 0.55 ? '#ffffff' : undefined,
      };
    }
    const abs = Math.abs(clamped);
    return {
      backgroundColor: `rgba(220, 38, 38, ${abs * 0.78})`,
      color: abs > 0.55 ? '#ffffff' : undefined,
    };
  };

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-xs">
        <thead>
          <tr>
            <th className="p-1.5 text-left text-slate-500 dark:text-slate-400">
              {mode === 'confusion' ? 'Actual \\ Pred' : ''}
            </th>
            {labels.map((lbl) => (
              <th key={lbl} className="p-1.5 text-center font-medium text-slate-600 dark:text-slate-300 whitespace-nowrap">
                {lbl.replace('_', ' ')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={labels[i]}>
              <th className="p-1.5 text-left font-medium text-slate-600 dark:text-slate-300 whitespace-nowrap">
                {labels[i].replace('_', ' ')}
              </th>
              {row.map((val, j) => (
                <td
                  key={`${i}-${j}`}
                  style={getCellStyle(val)}
                  title={`${labels[i]} vs ${labels[j]}: ${val}`}
                  className="border border-white/60 dark:border-slate-800 p-2 text-center font-semibold tabular-nums rounded-sm"
                >
                  {mode === 'confusion' ? val : val.toFixed(2)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
