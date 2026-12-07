import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, Maximize, Minimize, MonitorPlay, X } from 'lucide-react'
import { motion } from 'motion/react'
import { transition, useTempoTransition } from '@animate-ui/react/utils/motion'
import {
  ablation, change, colors, config, format, lifetime, metrics, protocols, record,
  scenarioNames, scenarios, showValue,
} from './data'
import { PaperChart, paperS3 } from './paper'
import './presentation.css'

const slideKeys = [...scenarios.map(scenario => String(scenario.scenario_id)), 'paper', '7']
const paperSlide = slideKeys.indexOf('paper') + 1
const slideCount = slideKeys.length
const closingScenario = 3
const proposed = 'ATREEN+Usulan'
const survivorsS5 = record(5, proposed, 'alive_nodes_at_end')
const scenarioNarratives = {
  1: 'Pada energi awal 1 J, ATREEN+Usulan memimpin FND, HND, dan LND. Rata-rata HND usulan sedikit lebih panjang dari PEGASIS.',
  2: 'Saat energi awal naik ke 1,5 J, masa hidup meningkat pada kelima protokol. ATREEN+Usulan tetap memimpin FND, HND, dan LND.',
  3: 'Pada konfigurasi utama, ATREEN+Usulan memimpin ketiga metrik masa hidup. Selisih rata-rata HND dari PEGASIS lebih kecil daripada selisih LND. Seluruh protokol menghabiskan 200 J pada akhir run.',
  4: 'Saat base station lebih dekat, ATREEN+Usulan memimpin FND dan HND. Pada ronde ke-6.000, setiap run usulan masih punya node hidup, sehingga LND belum tercapai.',
  5: `Di tepi area, ATREEN+Usulan mencatat FND tertinggi. Pada ronde terakhir, ${format(survivorsS5.min)}–${format(survivorsS5.max)} node usulan masih hidup. HND dan LND berstatus NR.`,
  6: 'S6 mengulang hasil S3. ATREEN+Usulan memimpin FND, HND, dan LND berdasarkan rata-rata. S3 dan S6 dihitung sebagai satu konfigurasi.',
}

function SlideText({ children, slide }) {
  const fade = useTempoTransition(transition.fade)
  return <motion.div key={slide} initial={{ opacity: .72 }} animate={{ opacity: 1 }} transition={fade}>
    {children}
  </motion.div>
}

function SlideBar({ row, name, maximum }) {
  return <span className="deck-track" aria-hidden="true" style={{
    '--deck-color': colors[name], '--deck-length': (row?.mean ?? 0) / maximum,
  }}><span /></span>
}

function LifetimeChart({ id }) {
  const hasUnreached = lifetime.some(key => protocols.some(name => record(id, name, key)?.mean == null))
  return <figure className="deck-figure">
    <table className="deck-lifetime">
      <caption>Masa hidup jaringan <span>Rata-rata dari {config.repetitions} seed</span></caption>
      <colgroup><col className="deck-protocol-column" /><col /><col /><col /></colgroup>
      <thead>
        <tr><th scope="col">Protokol</th>{lifetime.map(key =>
          <th scope="col" key={key}>{metrics[key].label}<small>{metrics[key].detail}</small></th>
        )}</tr>
      </thead>
      <tbody>
        {protocols.map(name => <tr key={name} className={name === proposed ? 'deck-proposed' : undefined}>
          <th scope="row"><span className="deck-dot" style={{ background: colors[name] }} />{name === proposed ? <>ATREEN<wbr />+Usulan</> : name}</th>
          {lifetime.map(key => {
            const row = record(id, name, key)
            return <td key={key}>
              <span className={row?.mean == null ? 'deck-nr' : undefined}>{row?.mean == null ? 'NR' : format(row.mean, 1)}</span>
              <SlideBar name={name} row={row} maximum={config.max_rounds} />
            </td>
          })}
        </tr>)}
      </tbody>
    </table>
    <figcaption>Skala setiap batang 0–{format(config.max_rounds)} ronde.{hasUnreached &&
      ` NR berarti tidak ada run yang mencapai milestone hingga ronde ${format(config.max_rounds)}.`
    }</figcaption>
    <p className="deck-metric-key">FND · node pertama mati<br />HND · 50 node mati<br />LND · seluruh node mati</p>
  </figure>
}

function ScenarioSlide({ scenario }) {
  const id = scenario.scenario_id
  const transmissions = record(id, proposed, 'total_transmissions')
  return <div className="deck-layout">
    <LifetimeChart id={id} />
    <aside className="deck-reading">
      <SlideText slide={id}>
        <h2>Temuan S{id}</h2>
        <p>{scenarioNarratives[id]}</p>
        <div className="deck-reading-stat">
          <strong>{showValue(transmissions, 'total_transmissions')}</strong>
          <span>Total transmisi ATREEN+Usulan, terendah di S{id}</span>
        </div>
      </SlideText>
    </aside>
  </div>
}

const checkpointMetrics = [
  { key: 'transmissions_at_checkpoint', maximum: 100000 },
  { key: 'energy_consumed_at_checkpoint_j', maximum: 200 },
  { key: 'alive_nodes_at_checkpoint', maximum: config.node_count },
]

function PaperSlide() {
  return <div className="deck-layout">
    <div className="deck-figure"><PaperChart /></div>
    <aside className="deck-reading">
      <SlideText slide={paperSlide}>
        <h2>Jarak terhadap angka paper</h2>
        <p>Grafik memakai ATREEN tanpa SAW pada kedua sumber. Di S3, rekonstruksi kita mencapai {format(paperS3.simulation_mean_rounds, 1)} ronde, dibandingkan {format(paperS3.paper_rounds)} ronde pada Tabel 2.</p>
        <div className="deck-reading-stat">
          <strong>{format(-paperS3.simulation_minus_paper_rounds, 1)} ronde</strong>
          <span>Selisih LND pada konfigurasi S3</span>
        </div>
      </SlideText>
    </aside>
  </div>
}

function ClosingSlide() {
  const round = format(config.comparison_round)
  const savedTransmissions = format(-change(closingScenario, 'transmissions_at_checkpoint'), 1)
  const savedEnergy = format(-change(closingScenario, 'energy_consumed_at_checkpoint_j'), 1)
  const lnd = ablation.map(name => format(record(closingScenario, name, 'LND_round').mean, 1))
  return <div className="deck-layout">
    <figure className="deck-figure deck-paired">
      <figcaption>S3 pada ronde ke-{round} <span>Rata-rata dari {config.repetitions} seed berpasangan</span></figcaption>
      {checkpointMetrics.map(({ key, maximum }) => <section key={key} className="deck-pair">
        <h2>{metrics[key].label}</h2>
        {ablation.map(name => {
          const row = record(closingScenario, name, key)
          return <div className="deck-pair-row" key={name}>
            <span className="deck-pair-name">{name === 'ATREEN' ? 'ATREEN tanpa SAW' : name}</span>
            <SlideBar name={name} row={row} maximum={maximum} />
            <strong>{showValue(row, key)}</strong>
          </div>
        })}
      </section>)}
    </figure>
    <aside className="deck-reading">
      <SlideText slide={slideCount}>
        <h2>Pengaruh Layer 2</h2>
        <p>Kedua protokol memakai aturan pemilihan cluster head dan seed yang sama. SAW menyeleksi bacaan sebelum anggota mengirimkannya.</p>
        <p>Di ronde ke-{round}, ATREEN+Usulan mengirim <strong>{savedTransmissions}%</strong> lebih sedikit paket dan memakai <strong>{savedEnergy}%</strong> lebih sedikit energi.</p>
        <div className="deck-reading-stat">
          <strong>{lnd[0]} → {lnd[1]}</strong>
          <span>Ronde LND ATREEN tanpa SAW → ATREEN+Usulan</span>
        </div>
      </SlideText>
    </aside>
  </div>
}

export function Presentation({ start, from }) {
  const [slide, setSlide] = useState(Math.max(1, slideKeys.indexOf(start) + 1))
  const [fullscreen, setFullscreen] = useState(Boolean(document.fullscreenElement))
  const [fullscreenFailed, setFullscreenFailed] = useState(false)
  const scenario = scenarios[slide - 1]
  const isPaper = slide === paperSlide
  const title = scenario
    ? `S${scenario.scenario_id} · ${scenarioNames[scenario.scenario_id]}`
    : isPaper ? 'ATREEN tanpa SAW vs paper' : 'ATREEN tanpa SAW dan ATREEN+Usulan'
  const exit = scenarios.some(item => item.scenario_id === from) ? `?s=${from}#skenario` : './#skenario'

  function go(next) {
    if (next === slide || next < 1 || next > slideCount) return
    const url = new URL(location.href)
    url.searchParams.set('presentasi', slideKeys[next - 1])
    history.replaceState(null, '', url)
    setSlide(next)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  useEffect(() => {
    const keyboard = event => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
      if (event.key === 'Escape' && !document.fullscreenElement) location.assign(exit)
      const steps = {
        ArrowLeft: slide - 1, PageUp: slide - 1,
        ArrowRight: slide + 1, PageDown: slide + 1, Home: 1, End: slideCount,
      }
      if (!Object.hasOwn(steps, event.key)) return
      event.preventDefault()
      go(steps[event.key])
    }
    window.addEventListener('keydown', keyboard)
    return () => window.removeEventListener('keydown', keyboard)
  }, [slide, exit])

  useEffect(() => {
    const update = () => setFullscreen(Boolean(document.fullscreenElement))
    document.addEventListener('fullscreenchange', update)
    return () => document.removeEventListener('fullscreenchange', update)
  }, [])

  async function toggleFullscreen() {
    setFullscreenFailed(false)
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await document.documentElement.requestFullscreen()
    } catch {
      setFullscreenFailed(true)
    }
  }

  return <div className="deck">
    <header className="deck-header">
      <div className="deck-shell deck-header-inner">
        <div className="deck-brand"><MonitorPlay size={21} /> Mode Presentasi</div>
        <div className="deck-tools">
          {document.fullscreenEnabled && <button className="deck-tool" onClick={toggleFullscreen}>
            {fullscreen ? <Minimize size={17} /> : <Maximize size={17} />}
            <span>{fullscreen ? 'Keluar layar penuh' : 'Layar penuh'}</span>
          </button>}
          <a href={exit} className="deck-tool"><X size={18} /> Keluar</a>
        </div>
      </div>
    </header>
    <main className="deck-shell deck-main">
      {fullscreenFailed && <p role="status" className="deck-fullscreen-notice">Browser tidak mengizinkan layar penuh. Presentasi tetap dapat dilanjutkan.</p>}
      <div className="deck-slide-title" aria-live="polite">
        <SlideText slide={slide}>
          <h1>{title}</h1>
          {scenario
            ? <p>{format(scenario.initial_energy_j, scenario.initial_energy_j % 1 ? 1 : 0)} J per node · BS ({scenario.base_station_x_m}, {scenario.base_station_y_m}) · {config.node_count} node</p>
            : <p>{isPaper ? 'LND pada lima konfigurasi unik · Mote dan Jagtap (2023)' : 'Pengaruh penyaringan data SAW pada konfigurasi utama'}</p>}
        </SlideText>
      </div>
      {scenario ? <ScenarioSlide scenario={scenario} /> : isPaper ? <PaperSlide /> : <ClosingSlide />}
    </main>
    <footer className="deck-footer">
      <div className="deck-shell deck-controls">
        <button className="deck-action" onClick={() => go(slide - 1)} disabled={slide === 1} aria-keyshortcuts="ArrowLeft PageUp">
          <ArrowLeft size={18} /> Sebelumnya
        </button>
        <nav className="deck-steps" aria-label="Pilih slide">
          {scenarios.map(({ scenario_id: id }, index) => <button key={id} aria-label={`Skenario ${id}`} aria-current={slide === index + 1 ? 'step' : undefined} onClick={() => go(index + 1)}>S{id}</button>)}
          <button aria-current={isPaper ? 'step' : undefined} onClick={() => go(paperSlide)}>Paper</button>
          <button aria-current={slide === slideCount ? 'step' : undefined} onClick={() => go(slideCount)}>Layer 2</button>
        </nav>
        {slide < slideCount
          ? <button className="deck-action deck-next" onClick={() => go(slide + 1)} aria-keyshortcuts="ArrowRight PageDown">Berikutnya <ArrowRight size={18} /></button>
          : <a className="deck-action deck-next" href={exit}>Selesai <ArrowRight size={18} /></a>}
      </div>
    </footer>
  </div>
}
