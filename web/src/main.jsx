import React, { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowDown, ArrowDownToLine, ArrowRight, ArrowUpRight, ChevronRight, CircleHelp, MonitorPlay, Network } from 'lucide-react'
import { Tabs, TabsContent, TabsContents, TabsHighlight, TabsHighlightItem, TabsList, TabsTrigger } from '@animate-ui/react/primitives/tabs'
import '@fontsource-variable/manrope/wght.css'
import '@fontsource-variable/dm-sans/wght.css'
import {
  ablation, change, colors, config, downloads, format, lifetime, metrics, protocols, record,
  scenarioNames, scenarios, showValue, topologies, weights, weightValue,
} from './data'
import './styles.css'
import { PaperComparison } from './paper'
import { Presentation } from './presentation'

const repo = 'https://github.com/Tuagus23/TUGAS-AKHIR-J6'

function maximumAcrossScenarios(metric, step) {
  const values = scenarios.flatMap(scenario => protocols.map(name => record(scenario.scenario_id, name, metric)?.mean ?? 0))
  return step * Math.max(1, Math.ceil(Math.max(...values) / step))
}

const groups = [
  { id: 'lifetime', label: 'Masa hidup', keys: lifetime, maximum: config.max_rounds },
  { id: 'transmisi', label: 'Transmisi', keys: ['total_transmissions'], maximum: maximumAcrossScenarios('total_transmissions', 100000) },
  { id: 'energi', label: 'Energi', keys: ['network_energy_consumed_j'], maximum: maximumAcrossScenarios('network_energy_consumed_j', 50) },
  { id: 'coverage', label: 'Coverage', keys: ['coverage_at_FND', 'coverage_at_HND', 'coverage_at_LND'], maximum: 1 },
  { id: 'pdr', label: 'PDR', keys: ['PDR'], maximum: 1 },
  { id: 'tsr', label: 'TSR', keys: ['TSR'], maximum: 1 },
]

function Logo() {
  return <a className="brand" href="#"><span className="mark"><Network size={18} /></span><span>ATREEN<span className="brand-note"> / Tugas Akhir</span></span></a>
}

function SiteHeader({ scenario }) {
  return <header className="site-header">
    <div className="shell header-inner">
      <Logo />
      <nav aria-label="Navigasi presentasi">
        <a href="#skenario">Skenario</a><a href="#paper">Paper</a><a href="#layer-2">Layer 2</a><a href="#bobot">Bobot SAW</a><a href="#metode">Metode</a>
      </nav>
      <a className="repo-link presentation-link" href={`?presentasi=1&s=${scenario}`}><MonitorPlay size={17} /> Mode Presentasi</a>
    </div>
  </header>
}

function HeroChart() {
  return <figure className="hero-chart">
    <figcaption>
      <div><span className="chart-kicker">S3 · 2 J per node · BS (50, 200)</span><h2>Masa hidup jaringan</h2></div>
      <div className="hero-unit">LND <span>ronde</span></div>
    </figcaption>
    <div className="hero-chart-plot">
      <div className="hero-axis" aria-hidden="true">
        {[6000, 4000, 2000, 0].map(v => <span key={v}>{format(v)}</span>)}
      </div>
      <div className="hero-columns">
        {protocols.map((name, index) => {
          const row = record(3, name, 'LND_round')
          const color = ['#8ba9c4', '#d4a183', '#bca7d8', '#91a8a0', '#b8ee8e'][index]
          return <div className="hero-column" key={name}>
            <div className="column-track">
              <div className="column" style={{ height: `${row.mean / config.max_rounds * 100}%`, '--bar': color, '--bar-delay': `${index * 28}ms` }}>
                <span>{format(row.mean)}</span>
              </div>
            </div>
            <span className="column-label" title={name}>{name === 'ATREEN+Usulan' ? <>ATREEN<br />+Usulan</> : name}</span>
          </div>
        })}
      </div>
    </div>
    <p>Rata-rata ronde saat seluruh node mati, dari {config.repetitions} seed.</p>
  </figure>
}

function Hero() {
  return <div className="intro">
    <div className="shell">
      <div className="hero">
        <div className="hero-text">
          <h1>Hasil simulasi<br /><em>jaringan sensor.</em></h1>
          <p>Hasil simulasi ulang lima protokol pada topologi dan seed yang sama, dengan rekonstruksi ATREEN berdasarkan metode Mote dan Jagtap.</p>
          <a href="#skenario" className="hero-button">Jelajahi hasil <ArrowDown size={18} /></a>
        </div>
        <HeroChart />
      </div>
      <div className="study-facts">
        <div><strong>5</strong><span>Protokol</span></div>
        <div><strong>{config.node_count}</strong><span>Node sensor</span></div>
        <div><strong>{config.repetitions}</strong><span>Seed per skenario</span></div>
        <div><strong>{format(config.max_rounds)}</strong><span>Ronde maksimum</span></div>
      </div>
    </div>
  </div>
}

function Bars({ scenario, metric, maximum }) {
  const unit = metrics[metric].unit
  return <div className="result-bars">
    <div className="bar-axis" aria-hidden="true">
      <span>{unit}</span>
      <div className="bar-ticks">{[0, maximum / 2, maximum].map(tick =>
        <span key={tick}>{format(unit === '%' ? tick * 100 : tick)}{unit === '%' && '%'}</span>
      )}</div>
    </div>
    {protocols.map(name => {
      const row = record(scenario, name, metric)
      const missing = row?.mean == null
      const spread = row?.sample_sd * (unit === '%' ? 100 : 1)
      return <div className="bar-row" key={name} style={{ '--bar': colors[name], '--share': (row?.mean ?? 0) / maximum }}>
        <span className="protocol-name"><i />{name}</span>
        <span className="bar-track" aria-hidden="true">
          <span className="bar-fill" />
        </span>
        <span className={missing ? 'bar-value unavailable' : 'bar-value'}>
          <strong>{showValue(row, metric)}</strong>
          {!missing && <small>±{format(spread, metrics[metric].digits)}{row.runs_with_value < config.repetitions && ` · n=${row.runs_with_value}`}</small>}
        </span>
      </div>
    })}
  </div>
}

function Explorer({scenario, choose}) {
  const id = scenario.scenario_id
  const hasMissing = protocols.some(name => lifetime.some(key => record(id, name, key)?.mean == null))
  return <section id="skenario" className="shell section">
    <div className="section-heading">
      <div><h2>Perbandingan skenario</h2><p>Pilih energi awal dan posisi base station untuk melihat hasil terbaru lima protokol.</p></div>
      <a className="text-link" href={downloads.allSummary} download="ringkasan-protokol.csv"><ArrowDownToLine size={17} /> Ringkasan CSV</a>
    </div>
    <div className="workspace">
      <fieldset className="scenario-selector">
        <legend>Skenario</legend>
        <div className="scenario-options">{scenarios.map(s => <label className="scenario-choice" key={s.scenario_id}>
          <input type="radio" name="scenario" value={s.scenario_id} checked={s.scenario_id === id} onChange={() => choose(s.scenario_id)} />
          <span className="scenario-code">S{s.scenario_id}</span>
          <span className="scenario-params"><strong>{format(s.initial_energy_j, s.initial_energy_j % 1 ? 1 : 0)} J / node</strong><small>BS ({s.base_station_x_m}, {s.base_station_y_m}){s.duplicate_of && ' · sama dengan S3'}</small></span>
          <ChevronRight size={16} className="scenario-arrow" />
        </label>)}</div>
      </fieldset>
      <div className="result">
        <div className="result-title">
          <div className="result-context" aria-live="polite">
            <span className="scenario-tag">S{id}</span>
            <div key={id} className="scenario-heading">
              <h3>{scenarioNames[id]}</h3>
              <p>{format(scenario.initial_energy_j, scenario.initial_energy_j % 1 ? 1 : 0)} J per node · BS ({scenario.base_station_x_m}, {scenario.base_station_y_m})</p>
            </div>
          </div>
          <a className="text-link topology-link" href={topologies[scenario.base_station_y_m]} target="_blank" rel="noreferrer">Topologi seed 2026 <ArrowUpRight size={16} /></a>
        </div>
        <Tabs defaultValue="lifetime">
          <TabsHighlight mode="parent" containerClassName="tabs-highlight" className="tab-indicator" forceUpdateBounds>
            <TabsList className="metric-tabs" aria-label="Metrik perbandingan">
              {groups.map(group => <TabsHighlightItem value={group.id} key={group.id}>
                <TabsTrigger className="metric-tab" value={group.id}>{group.label}</TabsTrigger>
              </TabsHighlightItem>)}
            </TabsList>
          </TabsHighlight>
          <TabsContents className="tab-panels">
            {groups.map(group => <TabsContent value={group.id} key={group.id}>
              {group.keys.map(key => <div className="metric-plot" key={key}>
                <h4>{metrics[key].label}<span>{metrics[key].detail}</span></h4>
                <Bars scenario={id} metric={key} maximum={group.maximum} />
              </div>)}
            </TabsContent>)}
          </TabsContents>
        </Tabs>
        <p className="chart-note"><CircleHelp size={16} /> Rata-rata ± simpangan baku. Skala setiap metrik tetap saat skenario diganti.{hasMissing && ` NR berarti milestone belum tercapai hingga ${format(config.max_rounds)} ronde.`}</p>
      </div>
    </div>
  </section>
}

function LayerTwo({ scenario }) {
  const id = scenario.scenario_id
  const keys = [...lifetime, 'transmissions_at_checkpoint', 'energy_consumed_at_checkpoint_j', 'alive_nodes_at_checkpoint', 'coverage_at_HND', 'TSR']
  const titles = {
    transmissions_at_checkpoint: 'Transmisi hingga ronde 1.000',
    energy_consumed_at_checkpoint_j: 'Energi hingga ronde 1.000',
    alive_nodes_at_checkpoint: 'Node hidup pada ronde 1.000',
  }
  return <section id="layer-2" className="layer-section section">
    <div className="shell">
      <div className="section-heading">
        <div><h2>Pengaruh Layer 2</h2><p>ATREEN tanpa SAW dan ATREEN+Usulan memakai aturan pemilihan cluster head yang sama. SAW menyaring bacaan anggota sebelum dikirim.</p></div>
        <a className="text-link" href={downloads.layerPairs} download="selisih-berpasangan-layer-2.csv"><ArrowDownToLine size={17} /> Selisih per skenario</a>
      </div>
      <div className="layer-layout">
        <div className="layer-reading">
          <span className="scenario-tag">S{id}</span>
          <h3>{scenarioNames[id]}</h3>
          <p>Selisih relatif terhadap ATREEN tanpa SAW hingga ronde {format(config.comparison_round)}.</p>
          <div className="layer-numbers" key={id}>
            <div className="layer-number">
              <strong>{format(change(id, 'energy_consumed_at_checkpoint_j'), 1)}%</strong>
              <span>Konsumsi energi</span>
            </div>
            <div className="layer-number">
              <strong>{format(change(id, 'transmissions_at_checkpoint'), 1)}%</strong>
              <span>Jumlah transmisi</span>
            </div>
          </div>
          <a className="text-link" href="#skenario">Ubah skenario <ArrowRight size={17} /></a>
        </div>
        <div className="table-scroll">
          <table className="comparison-table layer-table">
            <caption className="sr-only">Perbandingan ATREEN dengan dan tanpa SAW di S{id}</caption>
          <thead><tr><th scope="col">Metrik</th><th scope="col">ATREEN tanpa SAW</th><th scope="col">ATREEN<wbr />+Usulan</th></tr></thead>
            <tbody>{keys.map(key => <tr key={key}>
              <th scope="row">{titles[key] ?? metrics[key].label}</th>
              {ablation.map(name => <td key={name}>{showValue(record(id, name, key), key)}</td>)}
            </tr>)}</tbody>
          </table>
          <p className="table-note">NR menunjukkan batas simulasi tercapai sebelum milestone. Coverage HND diukur pada ronde HND masing-masing protokol.</p>
        </div>
      </div>
    </div>
  </section>
}

function WeightSection() {
  return <section id="bobot" className="shell section">
    <div className="section-heading">
      <div><h2>Arsip uji bobot SAW</h2><p>Lima kombinasi diuji pada S3 dengan metode klaster sebelum rekonstruksi. Simulasi terbaru memakai bobot B4.</p></div>
      <a className="text-link" href={downloads.sawSummary} download="bobot-saw.csv"><ArrowDownToLine size={17} /> Hasil bobot CSV</a>
    </div>
    <div className="table-scroll">
      <table className="comparison-table weight-table">
        <caption className="sr-only">Hasil lima kombinasi bobot SAW</caption>
        <thead><tr><th scope="col">Kombinasi</th><th scope="col">Energi / Data / Jarak</th><th scope="col">HND</th><th scope="col">LND</th><th scope="col">Total transmisi</th></tr></thead>
        <tbody>{weights.map(item => <tr key={item.code} className={item.code === 'B4' ? 'baseline-row' : undefined}>
          <th scope="row">{item.code} <span>{item.label}</span></th>
          <td>{item.weights.map(v => format(v, 2)).join(' / ')}</td>
          {['HND_round', 'LND_round', 'total_transmissions'].map(key => <td key={key}>{weightValue(item.code, key)}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
    <p className="table-note">B4 menghasilkan HND tertinggi dan total transmisi terendah. B1 menghasilkan LND tertinggi.</p>
  </section>
}

function Method() {
  const crossover = Math.sqrt(config.amplifier_j_per_bit_m2 / config.multipath_j_per_bit_m4)
  return <section className="method" id="metode">
    <div className="shell section">
      <div className="section-heading"><div><h2>Metode simulasi</h2><p>Parameter dan batas interpretasi untuk membaca hasil.</p></div></div>
      <dl className="method-grid">
        <div><dt>Data berpasangan</dt><dd>Seed {config.seed}–{config.seed + config.repetitions - 1} menentukan topologi, bacaan sensor sintetis, dan undian pemilihan cluster head.</dd></div>
        <div><dt>Jaringan</dt><dd>{config.node_count} node, area {config.area_width_m} × {config.area_height_m} m, paket {format(config.packet_bits)} bit, dan radius sensing {config.sensing_radius_m} m.</dd></div>
        <div><dt>Radio dan batas ronde</dt><dd>Model first-order mendukung d² dan d⁴. Semua tautan dalam skenario ini berada di bawah ambang {format(crossover, 2)} m, sehingga memakai d². Simulasi berhenti saat seluruh node mati atau pada ronde {format(config.max_rounds)}.</dd></div>
        <div><dt>Rekonstruksi ATREEN</dt><dd>Pemilihan cluster head mengikuti Persamaan (13) dan kapasitas anggota dibagi menurut jumlah cluster head. Bentuk free-space untuk k<sub>opt</sub> diturunkan dari persamaan energi.</dd></div>
        <div><dt>Cakupan hasil</dt><dd>PDR 100% mengikuti asumsi kanal ideal. TSR menunjukkan porsi bacaan yang dipilih, sehingga keduanya menjawab pertanyaan berbeda.</dd></div>
      </dl>
      <a className="text-link" href={`${repo}/tree/main/results/paper_comparison`}>Metode dan data per seed <ArrowUpRight size={16} /></a>
      <a className="text-link method-download" href={downloads.layerSummary} download="ringkasan-layer-2.csv"><ArrowDownToLine size={16} /> Ringkasan Layer 2</a>
    </div>
  </section>
}

function App() {
  const [id, setId] = useState(() => {
    const selected = Number(new URLSearchParams(location.search).get('s'))
    return scenarios.some(s => s.scenario_id === selected) ? selected : 3
  })
  const scenario = scenarios.find(row => row.scenario_id === id)
  function choose(value) {
    setId(value)
    const url = new URL(location.href)
    url.searchParams.set('s', value)
    history.replaceState(null, '', url)
  }
  return <>
    <a href="#skenario" className="skip-link">Langsung ke hasil</a>
    <SiteHeader scenario={id} />
    <Hero />
    <main><Explorer scenario={scenario} choose={choose} /><PaperComparison /><LayerTwo scenario={scenario} /><WeightSection /><Method /></main>
    <footer className="site-footer"><div className="shell"><Logo /><span>Presentasi tugas akhir · Simulasi jaringan sensor</span></div></footer>
  </>
}

const parameters = new URLSearchParams(location.search)
createRoot(document.getElementById('root')).render(parameters.has('presentasi')
  ? <Presentation start={parameters.get('presentasi')} from={Number(parameters.get('s'))} />
  : <App />
)
