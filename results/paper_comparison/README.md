# Rekonstruksi ATREEN dan perbandingan dengan paper

Eksperimen ini mengikuti skenario S1–S6 dengan 100 node, 30 seed berpasangan (2026–2055), dan batas 6.000 ronde. Kelima protokol memakai topologi yang sama untuk seed yang sama. S6 menyalin hasil S3 karena parameternya identik. Totalnya 750 simulasi unik dan 900 baris per seed setelah S6 disertakan.

```powershell
python .\scenario_sim.py --compare-paper --runs 30 --seed 2026 --max-rounds 6000
```

## Rekonstruksi metode

- **Pemilihan CH.** ATREEN tanpa SAW dan ATREEN+Usulan memakai ambang Persamaan (13), yaitu ambang LEACH dikalikan rasio energi residual terhadap energi awal dan `k_opt`. Probabilitas dibatasi sampai 1. Asumsi proyek `p_opt = 0,05` dipakai sebagai peluang dasar. Satu CH cadangan dipilih bila undian menghasilkan nol CH.
- **Jumlah optimal CH.** Simulator menghitung jarak RMS node hidup ke BS setiap ronde. Untuk free-space, minimisasi suku penguat dari model paper dan Persamaan (5) memberi `k_opt = sqrt(N/(2π)) × L/d_rms`. Persamaan (8) tercetak dengan `L/d²`, yang menyisakan satuan invers panjang pada jumlah klaster. Untuk multipath, simulator memakai Persamaan (12) dengan `sqrt(ε_fs/ε_mp) × L/d_rms²`. Cabang dipilih pada jarak RMS. Pada penghitungan energi, cabang ditentukan untuk setiap tautan.
- **Klaster.** Anggota bergabung ke CH terdekat yang masih memiliki kapasitas. Batas total node per klaster adalah pembulatan ke atas jumlah node hidup dibagi jumlah CH, termasuk CH. Paper menyebut pembatasan ukuran dan jarak klaster. Nilai operasional batas itu tidak tersedia, sehingga simulasi memakai kapasitas tersebut dan urutan ID node untuk assignment.
- **Energi radio.** Kelima protokol memakai `ε_fs = 100 pJ/(bit·m²)`, `E_elec = 50 nJ/bit`, `E_DA = 10 nJ/bit`, dan paket 4.000 bit. Tabel 1 tidak mencantumkan `ε_mp`. Eksperimen memakai asumsi proyek sebelumnya, `0,0013 pJ/(bit·m⁴)`. Jarak crossover sekitar 277,35 m, sementara tautan terpanjang yang mungkin dalam skenario ini sekitar 206,16 m. Karena itu penguat radio tetap berada pada cabang free-space.
- **Layer 2.** ATREEN tanpa SAW mengirim seluruh bacaan anggota. ATREEN+Usulan memakai bobot SAW 0,40 untuk energi, 0,40 untuk perubahan data, dan 0,20 untuk kedekatan. Perbandingan energi dan transmisi pada ronde 1.000 memakai horizon yang sama.

## Acuan angka paper

Untuk S1–S3, perbandingan memakai Tabel 2 dan Gambar 3–6. Untuk S4 dan S5, perbandingan memakai batang pada Gambar 8 dan 10 karena Tabel 3 memiliki beberapa urutan milestone yang bertentangan dengan grafik. Case 3, Tabel 4 dan Gambar 13, dicatat sebagai acuan tambahan dengan konfigurasi nominal S3/S6. Angka Case 3 berbeda dari Tabel 2, termasuk nilai LEACH dan PEGASIS yang sama dengan baris 1,5 J di Tabel 2.

Perbandingan dengan angka paper bersifat deskriptif, sebab topologi dan keluaran per seed penulis tidak tersedia sebagai data yang dapat dijalankan ulang. ATREEN+Usulan tidak punya baris padanan di paper. **NR** berarti milestone belum tercapai dalam batas simulasi. Jika hanya sebagian seed mencapai milestone, rata-rata dan simpangan baku memakai seed yang mencapainya. Kolom `runs_with_value` menunjukkan banyaknya seed tersebut. [Mote dan Jagtap (2023)](https://doi.org/10.1155/2023/1629438)

## ATREEN tanpa SAW dibandingkan dengan paper

Semua angka dalam ronde. Kolom simulasi adalah rata-rata dari 30 seed.

| Skenario | FND paper | FND simulasi | HND paper | HND simulasi | LND paper | LND simulasi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S1 | 584 | 291,2 | 867 | 519,3 | 4.000 | 814,1 |
| S2 | 772 | 417,7 | 1.400 | 763,0 | 4.200 | 1.204,1 |
| S3 | 1.255 | 547,5 | 1.729 | 1.009,6 | 5.000 | 1.600,7 |
| S4 | 1.376 | 618,1 | 2.114 | 1.129,7 | 5.001 | 2.053,9 |
| S5 | 1.591 | 693,7 | 2.454 | 1.329,5 | 5.001 | 2.589,5 |
| S6 | Sama dengan S3 | 547,5 | Sama dengan S3 | 1.009,6 | Sama dengan S3 | 1.600,7 |

Pada acuan tambahan Tabel 4, ATREEN mencapai FND 772, HND 1.400, dan LND 4.950 ronde. LND S3 hasil rekonstruksi lebih rendah 3.399,3 ronde dari Tabel 2 dan 3.349,3 ronde dari Tabel 4. Perbedaan ini juga terlihat pada DEEC. LND DEEC pada S3 mencapai 1.678,9 ronde, sedangkan Tabel 4 mencatat 4.707 ronde.

Uji sensitivitas S3 membaca Persamaan (8) dengan penyebut `d_rms²` sesuai bentuk cetak. Dengan 30 seed dan parameter yang sama, FND menjadi 666,4, HND 1.142,8, dan LND 1.768,9 ronde. Selisih besar terhadap paper bertahan di kedua bentuk persamaan.

## Hasil lima protokol di skenario utama

| Protokol | FND | HND | LND |
| --- | ---: | ---: | ---: |
| LEACH | 533,9 | 994,5 | 1.677,2 |
| DEEC | 1.086,4 | 1.581,9 | 1.678,9 |
| PEGASIS | 1.129,3 | 3.423,9 | 3.778,7 |
| ATREEN tanpa SAW | 547,5 | 1.009,6 | 1.600,7 |
| ATREEN+Usulan | 1.599,8 | 3.497,4 | 4.876,7 |

ATREEN+Usulan mencatat FND tertinggi dan total transmisi terendah pada seluruh skenario. Pada S1–S4, usulan mencapai HND tertinggi berdasarkan rata-rata. Di S3, HND usulan 73,5 ronde lebih tinggi daripada PEGASIS, dengan keunggulan pada 20 dari 30 seed. Pada S4, seluruh seed usulan belum mencapai LND. Pada S5, seluruh seed usulan belum mencapai HND maupun LND sampai ronde 6.000. Sebanyak 73–85 node usulan masih hidup pada akhir simulasi S5.

Pada S3, SAW memperpanjang LND dari 1.600,7 menjadi 4.876,7 ronde, atau naik 204,7% terhadap ATREEN tanpa SAW. Pada ronde 1.000, SAW menurunkan transmisi dari 90.886 menjadi 51.697 paket (43,1%) dan energi dari 181,51 menjadi 111,75 J (38,4%). Rata-rata node hidup naik dari 51,1 menjadi 100. Hasil ini mengukur Layer 2 pada rekonstruksi yang sama. Reproduksi LND ATREEN di paper masih belum tercapai.

## Berkas hasil

- [Perbandingan FND, HND, dan LND terhadap angka paper](paper_comparison.csv)
- [Ringkasan lima protokol untuk seluruh skenario](scenario_summary.csv)
- [Data per skenario, protokol, dan seed](scenario_runs.csv)
- [Selisih antarprotokol pada seed yang sama](scenario_pairwise.csv)
- [Grafik ATREEN tanpa SAW terhadap paper](charts/atreen_vs_paper.svg)
- [Grafik masa hidup jaringan](charts/lifetime_by_scenario.svg)
- [Parameter simulasi](scenario_config.json)
