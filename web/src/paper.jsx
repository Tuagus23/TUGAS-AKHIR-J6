import { ArrowDownToLine, ArrowUpRight } from 'lucide-react'
import { Tabs, TabsContent, TabsContents, TabsHighlight, TabsHighlightItem, TabsList, TabsTrigger } from '@animate-ui/react/primitives/tabs'
import { config, downloads, format, lifetime, metrics, paperAtreen } from './data'
import './paper.css'

const caseThree = 'Tabel 4 / Gambar 13'
const primary = paperAtreen.filter(row => row.paper_reference !== caseThree)
export const paperS3 = primary.find(row => row.scenario_id === 3 && row.metric === 'LND_round')
const paperS3Alternative = paperAtreen.find(row => row.paper_reference === caseThree && row.metric === 'LND_round')

function PaperBar({ value, simulation = false }) {
  return <div className={simulation ? 'paper-value paper-value-simulation' : 'paper-value'}>
    <strong>{value == null ? 'NR' : format(value, simulation ? 1 : 0)}</strong>
    <span className="paper-track" aria-hidden="true">
      <span style={{ '--paper-share': (value ?? 0) / config.max_rounds }} />
    </span>
  </div>
}

export function PaperChart({ metric = 'LND_round' }) {
  const rows = primary.filter(row => row.metric === metric)
  return <figure className="paper-chart">
    <table>
      <caption>{metrics[metric].label} <span>{metrics[metric].detail} · ronde</span></caption>
      <colgroup><col className="paper-scenario-column" /><col /><col /></colgroup>
      <thead>
        <tr>
          <th scope="col">Skenario</th>
          <th scope="col"><i className="paper-key" /> Paper</th>
          <th scope="col"><i className="paper-key paper-key-simulation" /> Simulasi</th>
        </tr>
      </thead>
      <tbody>{rows.map(row => <tr key={row.scenario_id} className={row.scenario_id === 3 ? 'paper-reference-row' : undefined}>
        <th scope="row">S{row.scenario_id}</th>
        <td><PaperBar value={row.paper_rounds} /></td>
        <td><PaperBar value={row.simulation_mean_rounds} simulation /></td>
      </tr>)}</tbody>
    </table>
    <figcaption>Simulasi dirata-ratakan dari {config.repetitions} seed. Skala batang 0–{format(config.max_rounds)} ronde. S6 identik dengan S3.</figcaption>
  </figure>
}

export function PaperComparison() {
  return <section className="paper-section section" id="paper">
    <div className="shell">
      <div className="section-heading">
        <div>
          <h2>ATREEN tanpa SAW vs paper</h2>
          <p>Bandingkan hasil rekonstruksi dengan angka Mote dan Jagtap (2023) untuk energi awal dan posisi BS yang sama.</p>
        </div>
        <div className="paper-actions">
          <a className="text-link" href={downloads.paperSummary} download="perbandingan-paper.csv"><ArrowDownToLine size={16} /> Data CSV</a>
          <a className="text-link" href={downloads.paperFigure} download="atreen-vs-paper.svg"><ArrowDownToLine size={16} /> Grafik SVG</a>
        </div>
      </div>
      <div className="paper-layout">
        <div className="paper-panel">
          <Tabs defaultValue="LND_round">
            <TabsHighlight mode="parent" containerClassName="tabs-highlight" className="tab-indicator" forceUpdateBounds>
              <TabsList className="metric-tabs" aria-label="Metrik terhadap paper">
                {lifetime.map(metric => <TabsHighlightItem value={metric} key={metric}>
                  <TabsTrigger className="metric-tab" value={metric}>{metrics[metric].label}</TabsTrigger>
                </TabsHighlightItem>)}
              </TabsList>
            </TabsHighlight>
            <TabsContents className="tab-panels">
              {lifetime.map(metric => <TabsContent value={metric} key={metric}><PaperChart metric={metric} /></TabsContent>)}
            </TabsContents>
          </Tabs>
        </div>
        <aside className="paper-reading">
          <h3>LND pada S3</h3>
          <dl>
            <div><dt>Paper · Tabel 2</dt><dd>{format(paperS3.paper_rounds)} <span>ronde</span></dd></div>
            <div><dt>Simulasi terbaru</dt><dd>{format(paperS3.simulation_mean_rounds, 1)} <span>ronde</span></dd></div>
          </dl>
          <p>Rekonstruksi belum mencapai angka paper. Tabel 4 memberi acuan tambahan sebesar {format(paperS3Alternative.paper_rounds)} ronde untuk konfigurasi nominal S3.</p>
          <a className="text-link" href="https://doi.org/10.1155/2023/1629438">Paper Mote dan Jagtap <ArrowUpRight size={16} /></a>
        </aside>
      </div>
    </div>
  </section>
}
