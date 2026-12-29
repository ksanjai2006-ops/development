import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Title, Tooltip, Legend)

export function MonthlyCashFlowChart({ monthlySeries = [] }) {
  if (!monthlySeries.length) {
    return (
      <div className="h-100 d-flex flex-column align-items-center justify-content-center text-body-secondary small">
        <i className="bi bi-bar-chart fs-3 mb-2 opacity-50"></i>
        <span>Upload statements or invoices to visualize monthly cash flow.</span>
      </div>
    )
  }

  const data = {
    labels: monthlySeries.map((m) => m.month),
    datasets: [
      {
        label: 'Income',
        data: monthlySeries.map((m) => m.income),
        backgroundColor: '#0f766e',
        borderRadius: 4,
        barPercentage: 0.65,
      },
      {
        label: 'Expenses',
        data: monthlySeries.map((m) => m.expense),
        backgroundColor: '#e11d48',
        borderRadius: 4,
        barPercentage: 0.65,
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        align: 'end',
        labels: { boxWidth: 10, usePointStyle: true, pointStyle: 'circle', font: { size: 12 } },
      },
      tooltip: {
        padding: 10,
        cornerRadius: 6,
      },
    },
    scales: {
      x: { grid: { display: false } },
      y: {
        grid: { color: 'rgba(148, 163, 184, 0.15)' },
        ticks: {
          callback: (value) => `$${Number(value).toLocaleString()}`,
        },
      },
    },
  }

  return <Bar data={data} options={options} />
}

export function CategoryBreakdownChart({ categories = [] }) {
  if (!categories.length) {
    return (
      <div className="h-100 d-flex flex-column align-items-center justify-content-center text-body-secondary small">
        <i className="bi bi-pie-chart fs-3 mb-2 opacity-50"></i>
        <span>No categorized expenses available yet.</span>
      </div>
    )
  }

  const palette = ['#0f766e', '#0284c7', '#4f46e5', '#d97706', '#e11d48', '#7c3aed', '#64748b']
  const data = {
    labels: categories.map((c) => c.category),
    datasets: [
      {
        data: categories.map((c) => c.amount),
        backgroundColor: categories.map((_, idx) => palette[idx % palette.length]),
        borderWidth: 2,
        borderColor: 'transparent',
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '66%',
    plugins: {
      legend: {
        position: 'right',
        labels: { boxWidth: 10, usePointStyle: true, pointStyle: 'circle', font: { size: 12 } },
      },
    },
  }

  return <Doughnut data={data} options={options} />
}
