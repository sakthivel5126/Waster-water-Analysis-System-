import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { CategoryBadge } from '../components/CategoryBadge';
import { WqiGauge } from '../charts/WqiGauge';
import { formatPct, getWqiNumber } from '../utils/format';

describe('UI Components and Format Helpers', () => {
  it('renders CategoryBadge labels cleanly', () => {
    render(<CategoryBadge category="Good" />);
    expect(screen.getByText('Good')).toBeInTheDocument();
  });

  it('renders WqiGauge with calculated value', () => {
    render(<WqiGauge value={78.4} category="Good" />);
    expect(screen.getByText('78.4')).toBeInTheDocument();
    expect(screen.getByText('WQI (0–100)')).toBeInTheDocument();
  });

  it('formats percentages and WQI numbers accurately', () => {
    expect(formatPct(0.9242)).toBe('92.4%');
    expect(formatPct(null)).toBe('—');
    expect(getWqiNumber(71.5)).toBe(71.5);
    expect(getWqiNumber({ wqi: 83.65 })).toBe(83.65);
  });
});
