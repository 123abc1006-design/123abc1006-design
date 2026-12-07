'use strict';

const repetitions = 3000;
const domainMax = 6;
const binCount = 36;
const binWidth = domainMax / binCount;
const sizeInput = document.querySelector('#sample-size');
const maximumSampleSize = Number(sizeInput.max);
const overlay = document.querySelector('#normal-overlay');
const simulationChart = document.querySelector('#simulation-chart');
let cumulativeSums;

function generateSamples() {
  const totals = new Float64Array(repetitions * maximumSampleSize);
  for (let row = 0; row < repetitions; row++) {
    let sum = 0;
    for (let column = 0; column < maximumSampleSize; column++) {
      sum += -Math.log1p(-Math.random());
      totals[row * maximumSampleSize + column] = sum;
    }
  }
  return totals;
}

function summarizeSampleMeans(sampleSize) {
  const bins = Array(binCount).fill(0);
  let sum = 0;
  let squaredSum = 0;
  let beyondChart = 0;
  for (let row = 0; row < repetitions; row++) {
    const value = cumulativeSums[row * maximumSampleSize + sampleSize - 1] / sampleSize;
    sum += value;
    squaredSum += value * value;
    if (value < domainMax) {
      bins[Math.floor(value / binWidth)]++;
    } else {
      beyondChart++;
    }
  }
  const mean = sum / repetitions;
  return {
    bins: bins.map(count => count / (repetitions * binWidth)),
    mean,
    spread: Math.sqrt((squaredSum - repetitions * mean * mean) / (repetitions - 1)),
    beyondChart,
  };
}

function svgElement(type, attributes, label = '') {
  const element = document.createElementNS('http://www.w3.org/2000/svg', type);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  if (label) element.textContent = label;
  return element;
}

function drawChart(container, { label, xLabel, density, bins, densityMax, dashed = false }) {
  const left = 49;
  const right = 515;
  const top = 15;
  const bottom = 190;
  const x = value => left + value * (right - left) / domainMax;
  const y = value => bottom - value * (bottom - top) / densityMax;
  const svg = svgElement('svg', { viewBox: '0 0 540 232', role: 'img', 'aria-label': label });
  for (let step = 0; step <= 4; step++) {
    const value = densityMax * step / 4;
    const position = y(value);
    svg.append(
      svgElement('line', { x1: left, x2: right, y1: position, y2: position, stroke: '#e1e8f4' }),
      svgElement('text', { x: left - 8, y: position + 4, 'text-anchor': 'end' },
                 Number(value.toFixed(2)).toString()),
    );
  }
  for (let value = 0; value <= domainMax; value++) {
    svg.append(svgElement('text', { x: x(value), y: 211, 'text-anchor': 'middle' }, String(value)));
  }
  svg.append(
    svgElement('text', { x: (left + right) / 2, y: 230, 'text-anchor': 'middle' }, xLabel),
    svgElement('text', { transform: 'translate(13 102) rotate(-90)', 'text-anchor': 'middle' }, 'Density'),
  );
  if (bins) {
    for (const [index, value] of bins.entries()) {
      svg.append(svgElement('rect', {
        x: x(index * binWidth) + 1,
        y: y(value),
        width: x(binWidth) - left - 2,
        height: bottom - y(value),
        fill: '#718bea',
        'data-bin': index,
      }));
    }
  }
  if (density) {
    const points = [];
    for (let i = 0; i <= 160; i++) {
      const value = domainMax * i / 160;
      points.push(`${x(value).toFixed(2)},${y(density(value)).toFixed(2)}`);
    }
    svg.append(svgElement('polyline', {
      points: points.join(' '),
      fill: 'none',
      stroke: dashed ? '#673ca0' : '#3f61af',
      'stroke-width': 2.6,
      'stroke-linejoin': 'round',
      'stroke-dasharray': dashed ? '6 4' : 'none',
    }));
  }
  container.replaceChildren(svg);
}

function renderSimulation() {
  const sampleSize = Number(sizeInput.value);
  const referenceSpread = 1 / Math.sqrt(sampleSize);
  const stats = summarizeSampleMeans(sampleSize);
  const normal = value => {
    const distance = (value - 1) / referenceSpread;
    return Math.exp(-0.5 * distance * distance) / (referenceSpread * Math.sqrt(2 * Math.PI));
  };
  const density = overlay.checked ? normal : null;
  const densityMax = Math.ceil(Math.max(...stats.bins, density ? density(1) : 0));
  drawChart(simulationChart, {
    label: `Histogram of simulated means for samples of size ${sampleSize}`,
    xLabel: 'Sample mean',
    density,
    bins: stats.bins,
    densityMax,
    dashed: true,
  });

  document.querySelector('#sample-size-value').value = sampleSize;
  document.querySelector('#mean').textContent = stats.mean.toFixed(3);
  document.querySelector('#spread').textContent = stats.spread.toFixed(3);
  document.querySelector('#theoretical-spread').textContent = referenceSpread.toFixed(3);
  document.querySelector('#normal-key').hidden = !overlay.checked;
  const tail = document.querySelector('#tail-note');
  tail.hidden = stats.beyondChart === 0;
  tail.textContent = `${stats.beyondChart} of the simulated means reached or exceeded 6 and are outside the plot.`;
}

drawChart(document.querySelector('#population-chart'), {
  label: 'Right-skewed Exponential(1) population density',
  xLabel: 'Draw value',
  density: value => Math.exp(-value),
  densityMax: 1,
});
cumulativeSums = generateSamples();
renderSimulation();
sizeInput.addEventListener('input', renderSimulation);
overlay.addEventListener('change', renderSimulation);
document.querySelector('#resample').addEventListener('click', () => {
  cumulativeSums = generateSamples();
  renderSimulation();
});
