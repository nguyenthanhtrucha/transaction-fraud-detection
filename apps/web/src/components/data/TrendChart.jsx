import React from 'react';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip);

const css = (name, fallback) => {
  if (typeof document === 'undefined') return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
};

const thresholdPlugin = {
  id: 'tmfdThreshold',
  afterDatasetsDraw(chart, _args, options) {
    if (options?.value == null) return;
    const { ctx, chartArea, scales } = chart;
    const y = scales.y.getPixelForValue(options.value);
    ctx.save();
    ctx.strokeStyle = css('--border-strong', '#64748b');
    ctx.setLineDash([5, 4]);
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(chartArea.left, y);
    ctx.lineTo(chartArea.right, y);
    ctx.stroke();
    ctx.restore();
  },
};

ChartJS.register(thresholdPlugin);

/** Dashboard trend rendered by Chart.js. The public props remain compatible
 * with the previous component so all dashboard panels share one implementation.
 */
function TrendChart({
  values = [],
  labels,
  height = 96,
  threshold,
  unit = '',
  highlightLast = true,
  style,
}) {
  const chartLabels = values.map((_, index) => {
    if (!labels?.length) return '';
    if (labels.length === values.length) return labels[index];
    if (index === 0) return labels[0];
    if (index === values.length - 1) return labels[labels.length - 1];
    return '';
  });
  const data = {
    labels: chartLabels,
    datasets: [{
      data: values,
      borderWidth: 0,
      borderRadius: 6,
      borderSkipped: false,
      backgroundColor: (context) => (
        highlightLast && context.dataIndex === values.length - 1
          ? css('--chart-bar-strong', '#22c55e')
          : css('--chart-bar', '#86efac')
      ),
      hoverBackgroundColor: () => css('--chart-bar-strong', '#22c55e'),
      maxBarThickness: 40,
    }],
  };
  const options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 450 },
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { display: false },
      tmfdThreshold: { value: threshold },
      tooltip: {
        displayColors: false,
        callbacks: {
          title: (items) => items[0]?.label || '',
          label: (item) => `${Number(item.raw || 0).toLocaleString('vi-VN')}${unit ? ` ${unit}` : ''}`,
        },
      },
    },
    scales: {
      x: {
        grid: { display: false },
        border: { color: () => css('--border-subtle', '#e2e8f0') },
        ticks: {
          color: () => css('--text-faint', '#64748b'),
          autoSkip: true,
          maxTicksLimit: 7,
          maxRotation: 0,
        },
      },
      y: {
        beginAtZero: true,
        suggestedMax: threshold || undefined,
        display: false,
        grid: { display: false },
      },
    },
  };

  return (
    <div style={{ position: 'relative', height, minHeight: 56, ...style }}>
      <Bar
        data={data}
        options={options}
        aria-label="Biểu đồ xu hướng giao dịch và cảnh báo"
        role="img"
      />
    </div>
  );
}

export { TrendChart };

