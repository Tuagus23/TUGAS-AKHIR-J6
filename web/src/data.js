import Papa from 'papaparse'
import scenarioCsv from '../../results/paper_comparison/scenario_definitions.csv?raw'
import protocolCsv from '../../results/paper_comparison/scenario_summary.csv?raw'
import pairwiseCsv from '../../results/paper_comparison/scenario_pairwise.csv?raw'
import paperCsv from '../../results/paper_comparison/paper_comparison.csv?raw'
import sawCsv from '../../results/saw_weights/summary.csv?raw'
import runConfig from '../../results/paper_comparison/scenario_config.json'
import weightConfig from '../../results/saw_weights/config.json'
import allSummary from '../../results/paper_comparison/scenario_summary.csv?url'
import paperSummary from '../../results/paper_comparison/paper_comparison.csv?url'
import paperFigure from '../../results/paper_comparison/charts/atreen_vs_paper.svg'
import sawSummary from '../../results/saw_weights/summary.csv?url'
import topology100 from '../../results/paper_comparison/topologies/bs_50_100/topology_seed_2026.svg'
import topology150 from '../../results/paper_comparison/topologies/bs_50_150/topology_seed_2026.svg'
import topology200 from '../../results/paper_comparison/topologies/bs_50_200/topology_seed_2026.svg'

const parse = (text) => Papa.parse(text, {
  header: true, dynamicTyping: true, skipEmptyLines: 'greedy',
}).data

const protocolRows = parse(protocolCsv)
const byMetric = new Map(protocolRows.map(row => [
  `${row.scenario_id}:${row.protocol}:${row.metric}`, row,
]))
const weightRows = new Map(parse(sawCsv).map(row => [`${row.case}:${row.metric}`, row]))
export const paperAtreen = parse(paperCsv).filter(row => row.protocol === 'ATREEN')

export const config = runConfig
export const weights = weightConfig.cases
export const scenarios = parse(scenarioCsv)
export const protocols = ['LEACH', 'DEEC', 'PEGASIS', 'ATREEN', 'ATREEN+Usulan']
export const ablation = ['ATREEN', 'ATREEN+Usulan']
export const lifetime = ['FND_round', 'HND_round', 'LND_round']
export const colors = {
  LEACH: '#4b729a', DEEC: '#aa6538', PEGASIS: '#826caa',
  ATREEN: '#617a74', 'ATREEN+Usulan': '#14785c',
}
export const scenarioNames = {
  1: 'Energi awal rendah', 2: 'Energi awal menengah', 3: 'Konfigurasi utama',
  4: 'Base station lebih dekat', 5: 'Base station di tepi area', 6: 'Konfigurasi S3',
}
export const metrics = {
  FND_round: { label: 'FND', detail: 'Node pertama mati', unit: 'ronde', digits: 1 },
  HND_round: { label: 'HND', detail: 'Separuh node mati', unit: 'ronde', digits: 1 },
  LND_round: { label: 'LND', detail: 'Seluruh node mati', unit: 'ronde', digits: 1 },
  total_transmissions: { label: 'Transmisi', detail: 'Paket antarnode dan ke BS', unit: 'paket', digits: 0 },
  network_energy_consumed_j: { label: 'Energi', detail: 'Konsumsi hingga akhir tiap run', unit: 'J', digits: 2 },
  coverage_at_FND: { label: 'Coverage FND', detail: 'Cakupan area saat node pertama mati', unit: '%', digits: 1 },
  coverage_at_HND: { label: 'Coverage HND', detail: 'Cakupan area saat separuh node mati', unit: '%', digits: 1 },
  coverage_at_LND: { label: 'Coverage LND', detail: 'Cakupan area saat seluruh node mati', unit: '%', digits: 1 },
  PDR: { label: 'PDR', detail: 'Porsi paket terkirim yang diterima', unit: '%', digits: 1 },
  TSR: { label: 'TSR', detail: 'Porsi bacaan yang dikirim', unit: '%', digits: 1 },
  transmissions_at_checkpoint: { label: 'Transmisi', unit: 'paket', digits: 0 },
  energy_consumed_at_checkpoint_j: { label: 'Energi', unit: 'J', digits: 2 },
  alive_nodes_at_checkpoint: { label: 'Node hidup', unit: 'node', digits: 1 },
}
function csvDownload(rows) {
  return URL.createObjectURL(new Blob(['\uFEFF', Papa.unparse(rows)], { type: 'text/csv;charset=utf-8' }))
}

export const downloads = {
  allSummary, paperSummary, paperFigure, sawSummary,
  layerSummary: csvDownload(protocolRows.filter(row => ablation.includes(row.protocol))),
  layerPairs: csvDownload(parse(pairwiseCsv).filter(row =>
    row.baseline_protocol === ablation[0] && row.compared_protocol === ablation[1]
  )),
}
export const topologies = {100: topology100, 150: topology150, 200: topology200}

export function record(scenario, protocol, metric) {
  return byMetric.get(`${scenario}:${protocol}:${metric}`)
}

export function format(value, digits = 0) {
  return new Intl.NumberFormat('id-ID', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(value)
}

export function showValue(row, metric) {
  if (row?.mean == null) return 'NR'
  const {unit, digits} = metrics[metric]
  return `${format(row.mean * (unit === '%' ? 100 : 1), digits)}${unit === '%' ? '' : ' '}${unit}`
}

export function weightValue(code, metric) {
  return showValue(weightRows.get(`${code}:${metric}`), metric)
}

export function change(scenario, metric) {
  const base = record(scenario, 'ATREEN', metric)?.mean
  const proposed = record(scenario, 'ATREEN+Usulan', metric)?.mean
  if (base == null || proposed == null || base === 0) return null
  return (proposed / base - 1) * 100
}
