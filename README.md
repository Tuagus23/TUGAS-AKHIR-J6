# Simulasi jaringan sensor nirkabel

Proyek ini membandingkan **LEACH, DEEC, PEGASIS, dan ATREEN+Usulan** dengan 30 seed berpasangan pada setiap skenario. ATREEN+Usulan memakai seleksi *cluster head* ATREEN dan keputusan kirim atau tahan berbasis SAW.

![Perbandingan FND, HND, dan LND untuk empat protokol](results/protocol_comparison/charts/lifetime_by_scenario.svg)

[Total transmisi](results/protocol_comparison/charts/transmissions_by_scenario.svg) ·
[Energi](results/protocol_comparison/charts/energy_by_scenario.svg) ·
[PDR](results/protocol_comparison/charts/pdr_by_scenario.svg) ·
[Coverage](results/protocol_comparison/charts/coverage_by_scenario.svg) ·
[TSR](results/protocol_comparison/charts/tsr_by_scenario.svg) ·
[Ringkasan CSV](results/protocol_comparison/scenario_summary.csv)

## Web presentasi

[Buka perbandingan lima protokol](https://atreen-hasil-simulasi.vercel.app). Web memakai hasil rekonstruksi terbaru di `results/paper_comparison/`. Pilih skenario untuk membandingkan LEACH, DEEC, PEGASIS, ATREEN, dan ATREEN+Usulan serta melihat pengaruh Layer 2 pada seed yang sama.

[Mode Presentasi](https://atreen-hasil-simulasi.vercel.app/?presentasi=1) berisi slide S1–S6, [perbandingan dengan paper](https://atreen-hasil-simulasi.vercel.app/?presentasi=paper), dan penutup Layer 2. Pindah slide dengan tombol navigasi, panah kiri dan kanan, atau Page Up dan Page Down.

Jalankan web secara lokal dengan `npm ci` dan `npm run dev`. `npm run build` menghasilkan situs statis di `dist/`. Grafik web membaca hasil simulasi di `results/`.

## Run

```powershell
python .\leach_sim.py
```

Optional arguments:

```powershell
python .\leach_sim.py --runs 30 --max-rounds 6000 --seed 2026 --p-opt 0.05
python .\leach_sim.py --epsilon-mp-pj 0.0013
```

The second command enables the (d^2/d^4) radio model. It expects ε_mp in pJ/(bit m⁴).

## Struktur OOP

- `SimulationConfig` menyimpan dan memvalidasi parameter eksperimen.
- `Node` menyimpan posisi, energi, dan ronde terakhir node menjadi CH.
- `Protocol` menetapkan antarmuka keputusan. `LeachProtocol` dan `AtreenProposedProtocol` mengisi aturan masing-masing.
- `WSNSimulation` menjalankan satu protokol pada satu seed; perhitungan radio dan pengelompokan dipakai bersama.
- `ExperimentRunner` memasangkan seed, menjalankan kedua protokol, lalu mengirim hasil ke fungsi pelaporan.
- `Scenario` menyimpan parameter satu skenario dan membentuk konfigurasi tervalidasi.
- `ScenarioExperimentRunner` mengelola run per skenario, hasil berpasangan, dan ringkasannya.
- `ComparisonDashboard`, `ScenarioComparisonVisualizer`, dan `TopologyVisualizer` memiliki tanggung jawab masing-masing untuk grafik metrik, perbandingan skenario, dan topologi.

Kode dipisah berdasarkan tanggung jawab di folder `wsn_sim/`: konfigurasi, model, protokol, simulasi, eksperimen, pelaporan, dan visualisasi. `leach_sim.py` dan `scenario_sim.py` menjadi entry point command line.

## Skenario energi awal dan posisi BS

Skenario berikut menjalankan LEACH dan ATREEN+Usulan dengan seed berpasangan. Parameter lain tetap mengikuti `SimulationConfig`.

| Skenario | E₀ per node | Posisi BS (m) | Catatan |
| --- | ---: | ---: | --- |
| 1 | 1 J | (50, 200) | Variasi energi awal |
| 2 | 1,5 J | (50, 200) | Variasi energi awal |
| 3 | 2 J | (50, 200) | Baseline |
| 4 | 2 J | (50, 150) | Variasi posisi BS |
| 5 | 2 J | (50, 100) | Variasi posisi BS |
| 6 | 2 J | (50, 200) | Identik dengan skenario 3 |

Jalankan seluruh skenario dengan:

```powershell
python -m pip install -r requirements-viz.txt
python .\scenario_sim.py
```

Skenario 6 tetap tercatat sebagai baris tersendiri, tetapi memakai ulang hasil skenario 3 karena parameternya identik. Ringkasan per skenario dan grafik perbandingan tersimpan di `results/scenarios/`; gambar topologi dikelompokkan berdasarkan koordinat BS.

Jika suatu milestone tidak tercapai sebelum batas ronde, nilai ringkasannya dibiarkan kosong dengan `runs_with_value = 0`, dan grafik menandainya `NR`.

## Perbandingan LEACH, DEEC, PEGASIS, dan ATREEN+Usulan

```powershell
python .\scenario_sim.py --compare-all
```

Keempat protokol memakai seed, topologi awal, parameter radio, dan batas ronde yang sama pada setiap konfigurasi S1–S5. S6 memakai hasil S3. Hasil tersedia di `results/protocol_comparison/`, termasuk `scenario_pairwise.csv` untuk selisih metrik antarprotokol pada seed yang sama.

Gambar ulang grafik dari CSV yang sudah ada dengan `python .\scenario_sim.py --compare-all --charts-only`.

- **DEEC** memakai rasio energi sisa terhadap rata-rata energi seluruh node awal, dengan energi nol untuk node mati. Probabilitas itu menentukan ambang dan periode rotasi tiap node. Versi ini memakai rata-rata energi aktual dari simulator dan energi awal seragam seperti skenario proyek. CH dan pengiriman anggota memakai alur cluster yang sama dengan LEACH. [Qing et al. (2006)](https://www.sciencedirect.com/science/article/abs/pii/S0140366406000727)
- **PEGASIS** membangun rantai dari node terjauh dari BS dan menambahkan tetangga terdekat yang belum dipakai. Rantai dibangun ulang setelah node mati. Node hidup bergiliran mengirim satu paket agregat ke BS. Biaya radio dihitung per hop dan agregasi dikenakan per paket yang diterima. Token kontrol dan penyaringan tambahan untuk pemilihan leader tidak dimodelkan. [Lindsey & Raghavendra (2002)](https://ceng.usc.edu/~raghu/pegasisrev.pdf)

## Pengaruh Layer 2 pada ATREEN

```powershell
python .\scenario_sim.py --compare-layer2
```

ATREEN mengirim bacaan semua anggota. ATREEN+Usulan menyaring bacaan anggota dengan SAW. Keduanya memakai algoritme pemilihan CH, topologi awal, seed data sensor, undian pemilihan CH, model radio, dan batas ronde yang sama. Keputusan SAW mengubah biaya radio sehingga energi sisa dan CH yang terpilih dapat berbeda pada ronde berikutnya.

Hasil per seed, ringkasan, dan grafik tersedia di [results/atreen_layer2](results/atreen_layer2). `scenario_pairwise.csv` menghitung selisih ATREEN+Usulan dikurangi ATREEN untuk seed yang sama. Metrik pada ronde 1.000 memakai durasi yang sama, dengan angka akhir dipertahankan jika jaringan sudah mati. Jika milestone belum tercapai, CSV membiarkan nilainya kosong dan grafik menampilkannya sebagai NR.

## Sensitivitas bobot SAW

Skenario B menguji lima kombinasi dari Tabel 7.3 proposal. Semua kandidat memakai parameter S3, seed 2026–2055, T₀ = 0,50, dan α = 0,20. CSV di `results/saw_weights/` memuat metrik tiap seed dan ringkasan dengan simpangan baku. Transmisi dan energi juga dicatat pada ronde 2.000 agar pembanding memakai durasi yang sama.

```powershell
python .\weight_sensitivity.py
python .\plot_weight_sensitivity.py
```

Pembuatan grafik memerlukan Matplotlib. Kolom dengan `capped` memakai batas ronde untuk milestone yang belum tercapai, sementara kolom milestone biasa kosong untuk run tersebut.

## Parameters from the proposal

| Parameter | Value |
| --- | ---: |
| Nodes | 100 |
| Field | 100 × 100 m |
| Base station | (50, 200) m |
| Initial node energy | 2 J |
| Electronics energy | 50 nJ/bit |
| Amplifier coefficient | 100 pJ/(bit m²) |
| Data aggregation energy | 10 nJ/bit |
| Packet size | 4,000 bit |
| Maximum rounds | 6,000 |
| Monte Carlo repetitions | 30 |
| Sensing radius | 15 m |
| Baseline SAW weights | 0.40, 0.40, 0.20 |
| Baseline threshold | T₀ = 0.50, α = 0.20 |

## Assumptions not fixed in the proposal

### Rekonstruksi metode ATREEN dari paper

Jalankan lima protokol dengan skenario dan seed berpasangan menggunakan:

```powershell
python .\scenario_sim.py --compare-paper --runs 30 --seed 2026 --max-rounds 6000
```

Mode ini menerapkan model radio (d²/d⁴) ke kelima protokol. ATREEN dan ATREEN+Usulan memakai pemilihan CH Persamaan (13), jumlah optimal CH sesuai rezim radio, dan keanggotaan klaster yang dibatasi. Parameter `p_opt` 0,05, koefisien multipath 0,0013 pJ/(bit·m⁴), dan aturan pembagian anggota adalah asumsi rekonstruksi. [Metode, batas reproduksi, dan hasil](results/paper_comparison/README.md) · [Perbandingan dengan paper](results/paper_comparison/paper_comparison.csv).

### Konfigurasi simulasi proposal

- `p_opt` is omitted. The code defaults to 0.05, the 5% cluster-head setting used in the [original LEACH paper](https://pdos.csail.mit.edu/archive/decouto/papers/heinzelman00.pdf). Set it with `--p-opt`.
- The proposal gives the free-space amplifier coefficient but omits the multipath coefficient. Radio energy therefore defaults to the reported single-slope formula (E_{Tx}=kE_{elec}+kE_{amp}d^2). The optional CLI argument enables the (d^2/d^4) formula.
- The ATREEN `k_opt` expression requires ε_mp. For this first run, the code assumes 0.0013 pJ/(bit m⁴) for `k_opt` only. The proposal does not state this value. If `--epsilon-mp-pj` is supplied, the same value is used for both radio energy and `k_opt`.
- `k_opt` follows [Mote & Jagtap (2023)](https://onlinelibrary.wiley.com/doi/abs/10.1155/2023/1629438), using the mean squared distance from live nodes to the base station. The threshold probability is capped at 1 because it is compared with a uniform random value in [0,1].
- The score normalizes residual energy by E₀, data change by ΔD_ref = 100, and distance by the field diagonal, √(100² + 100²) m. Sensor readings are drawn independently from [0,100] each round; the first-round change is zero. The report does not specify the time-series generator or ΔD_ref.
- The adaptive threshold uses the mean residual energy of live nodes, as stated in the proposal.
- Every live node generates one 4,000-bit reading per round. LEACH sends every member reading. ATREEN+Usulan sends a member reading only when its SAW score meets the adaptive threshold; a CH always includes its own reading. Each CH sends one 4,000-bit aggregate to the base station.
- Aggregation costs E_DA × 4,000 for each reading included in the aggregate. Reception costs apply only to member packets that reach the CH.
- The radio channel is ideal. Every packet sent is counted as received, so PDR is 1.0. Packet loss, collision, retransmission, and MAC overhead are not modeled.
- A node participates if it has positive energy at the start of the round. Round costs are deducted afterward, and residual energy is floored at zero.
- If an election produces no CH, one eligible live node with the lowest election draw becomes CH so the round remains defined.
- Coverage at FND, HND, and LND is estimated on cell centers in a 5 m grid. The proposal gives a 15 m sensing radius but no sampling resolution.
- Seed 2026 is used for reproducibility; the proposal does not state a seed.

## Methods

LEACH uses the threshold

\[
T_i(r)=\frac{p_{opt}}{1-p_{opt}(r \bmod (1/p_{opt}))}
\]

for nodes that were not CH during the previous `1/p_opt` rounds. Each non-CH joins the nearest CH.

ATREEN+Usulan multiplies that threshold by the node's residual-energy ratio and `k_opt`; eligible nodes compare the result with their election draw. Then each member computes

\[
S_i=0.40E_i^{norm}+0.40\Delta D_i^{norm}+0.20D_i^{norm}
\]

and sends only when `S_i >= T_min(r)`, where

\[
T_{min}(r)=0.50[1+0.20(1-\bar E(r)/E_0)].
\]

## Outputs

- `results/per_run_summary.csv`: one row per method per Monte Carlo seed.
- `results/aggregate_summary.csv`: mean and sample standard deviation by method.
- `results/paired_comparison.csv`: paired differences for each seed, reported as ATREEN+Usulan minus LEACH.
- `results/mean_round_metrics.csv`: per-round mean and sample standard deviation by method.
- `results/charts/`: six separate SVG bar charts. FND/HND/LND share one network-lifetime chart; total transmissions, total energy, PDR, coverage, and TSR each have their own chart. Bars show mean; error bars show sample SD.
- `results/topologies/`: one separate SVG for each Monte Carlo seed, showing the 100-node initial deployment and base-station position. Paired protocols use the same topology for a seed.
- `results/config_used.json`: parameters and assumptions recorded for the run.
- `results/scenarios/scenario_definitions.csv`: six scenario settings copied from the supplied table.
- `results/scenarios/scenario_runs.csv`, `scenario_summary.csv`, and `scenario_paired_comparison.csv`: per-seed results, mean/sample SD, and paired LEACH differences for each scenario.
- `results/scenarios/charts/`: separate bar charts comparing the six scenarios.
- `results/scenarios/topologies/`: per-seed topologies grouped by BS position; E₀ does not change node coordinates.

FND, HND, and LND are the first rounds where at least 1, 50, and 100 nodes have died. Total transmissions count data packets sent between nodes plus data packets sent to the BS. In PEGASIS these are chain hops and leader-to-BS transmissions. Its leader is counted in the existing `mean_cluster_heads_per_round` field as the node responsible for forwarding to the BS. TSR is delivered source readings divided by available readings. PDR is received packets divided by sent packets.

At LND, total energy consumed is 200 J by construction because every node has depleted its 2 J battery. Use mean energy consumed per round, energy curves, or cumulative energy at a shared round to compare efficiency.
