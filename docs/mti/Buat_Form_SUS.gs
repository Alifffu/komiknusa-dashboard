/**
 * Membuat Google Form kuesioner SUS untuk Dashboard KomikNusa + Spreadsheet skor otomatis.
 * Cara pakai: isi 2 variabel di bawah, pilih fungsi buatKuesioner, klik Run.
 * Untuk dashboard versi 2, ganti VERSI menjadi "v2" dan DASHBOARD_URL, lalu Run lagi.
 */
const VERSI = "v1";                                   // "v1" atau "v2"
const DASHBOARD_URL = "https://GANTI-DENGAN-LINK-DASHBOARD.streamlit.app";

const SUS = [
  "Saya pikir bahwa saya akan sering menggunakan dashboard ini.",
  "Saya merasa dashboard ini terlalu rumit untuk digunakan.",
  "Saya merasa dashboard ini mudah digunakan.",
  "Saya pikir saya membutuhkan bantuan orang teknis untuk dapat menggunakan dashboard ini.",
  "Saya merasa fungsi-fungsi pada dashboard ini terintegrasi dengan baik.",
  "Saya pikir ada terlalu banyak ketidakkonsistenan pada dashboard ini.",
  "Saya membayangkan kebanyakan orang akan belajar menggunakan dashboard ini dengan sangat cepat.",
  "Saya merasa dashboard ini sangat membingungkan untuk digunakan.",
  "Saya merasa sangat percaya diri menggunakan dashboard ini.",
  "Saya perlu belajar banyak hal sebelum dapat menggunakan dashboard ini."
];

function buatKuesioner() {
  const judul = "Evaluasi Usability Dashboard KomikNusa (" + VERSI + ")";
  const form = FormApp.create(judul);
  form.setTitle(judul);
  form.setDescription(
    "Kuesioner ini menilai kemudahan penggunaan Dashboard KomikNusa, dashboard analitik untuk tim akuisisi konten " +
    "yang menentukan manhwa yang akan dilisensi. Pengisian sekitar 5 sampai 8 menit. " +
    "Jawaban bersifat anonim dan hanya digunakan untuk keperluan tugas Business Intelligence.\n\n" +
    "Tautan dashboard: " + DASHBOARD_URL);
  form.setCollectEmail(false);
  form.setConfirmationMessage("Terima kasih atas partisipasi Anda.");

  // ===== Bagian 1: profil responden =====
  form.addTextItem().setTitle("Kode Responden").setHelpText("contoh: R01").setRequired(true);

  form.addMultipleChoiceItem().setTitle("Rentang Usia")
    .setChoiceValues(["Saya berusia minimal 18 tahun"]).setRequired(true);

  const latar = form.addMultipleChoiceItem().setTitle("Latar Belakang").setRequired(true);
  latar.setChoices([
    latar.createChoice("Mahasiswa Teknologi Informasi / Komputer"),
    latar.createChoice("Mahasiswa Non IT"),
    latar.createChoice("Praktisi / Staf Operasional & Logistik"),
    latar.createChoice("Praktisi IT / Data")
  ]).showOtherOption(true);

  form.addMultipleChoiceItem().setTitle("Perangkat yang Digunakan saat Membuka Dashboard")
    .setChoiceValues(["Laptop / PC", "Tablet", "Smartphone"]).setRequired(true);

  // ===== Bagian 2: skenario tugas =====
  form.addPageBreakItem().setTitle("Skenario dan Tugas")
    .setHelpText(
      "Bayangkan Anda anggota tim akuisisi konten KomikNusa. Buka dashboard melalui tautan di bagian atas formulir, " +
      "lalu coba tugas berikut sebelum mengisi penilaian:\n\n" +
      "1. Temukan 3 genre terpopuler pada demografi Seinen berdasarkan total members.\n" +
      "2. Bandingkan genre mana yang lebih kuat di MyAnimeList dibandingkan Webtoon.\n" +
      "3. Cari kandidat manhwa dengan score minimal 8 yang ada di Webtoon, lalu buka detail satu judul.\n\n" +
      "Setelah selesai, lanjut ke halaman berikutnya.");

  // ===== Bagian 3: SUS =====
  form.addPageBreakItem().setTitle("Penilaian Dashboard")
    .setHelpText("Pilih angka 1 (sangat tidak setuju) sampai 5 (sangat setuju) sesuai pengalaman Anda.");
  SUS.forEach(function (t, i) {
    form.addScaleItem().setTitle((i + 1) + ". " + t)
      .setBounds(1, 5).setLabels("Sangat tidak setuju", "Sangat setuju").setRequired(true);
  });

  // ===== Bagian 4: pertanyaan terbuka =====
  form.addPageBreakItem().setTitle("Masukan");
  form.addParagraphTextItem().setTitle("Bagian mana dari dashboard yang paling sulit atau membingungkan?").setRequired(false);
  form.addParagraphTextItem().setTitle("Apa saran Anda untuk memperbaiki dashboard ini?").setRequired(false);

  // ===== Spreadsheet jawaban + skor =====
  const ss = SpreadsheetApp.create("Hasil SUS KomikNusa " + VERSI);
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  SpreadsheetApp.flush();
  Utilities.sleep(3000);
  buatSheetSkor_(ss);

  Logger.log("Link isi formulir (bagikan ke responden): " + form.getPublishedUrl());
  Logger.log("Link edit formulir: " + form.getEditUrl());
  Logger.log("Link spreadsheet hasil: " + ss.getUrl());
}

function buatSheetSkor_(ss) {
  const sh = ss.getSheets().filter(function (s) { return s.getName() !== "Skor SUS"; })[0];
  const nama = "'" + sh.getName() + "'";
  const skor = ss.insertSheet("Skor SUS");
  const head = ["Kode Responden"].concat(SUS.map(function (_, i) { return "P" + (i + 1); }), ["Skor SUS (0-100)"]);
  skor.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight("bold").setBackground("#dbe4f7");
  // Kolom jawaban: A=Timestamp, B=Kode, C=Usia, D=Latar, E=Perangkat, F..O = P1..P10
  for (var r = 2; r <= 101; r++) {
    skor.getRange(r, 1).setFormula("=IF(" + nama + "!B" + r + "=\"\",\"\"," + nama + "!B" + r + ")");
    for (var k = 0; k < 10; k++) {
      var kol = String.fromCharCode(70 + k); // F..O
      skor.getRange(r, 2 + k).setFormula("=IF(" + nama + "!" + kol + r + "=\"\",\"\"," + nama + "!" + kol + r + ")");
    }
    skor.getRange(r, 12).setFormula(
      "=IF(B" + r + "=\"\",\"\",((B" + r + "-1)+(5-C" + r + ")+(D" + r + "-1)+(5-E" + r + ")+(F" + r + "-1)+(5-G" + r +
      ")+(H" + r + "-1)+(5-I" + r + ")+(J" + r + "-1)+(5-K" + r + "))*2.5)");
  }
  skor.getRange("N1").setValue("Jumlah responden").setFontWeight("bold");
  skor.getRange("O1").setFormula("=COUNT(L2:L101)");
  skor.getRange("N2").setValue("Rata-rata skor SUS").setFontWeight("bold");
  skor.getRange("O2").setFormula("=IFERROR(ROUND(AVERAGE(L2:L101),2),\"\")");
  skor.getRange("N3").setValue("Interpretasi").setFontWeight("bold");
  skor.getRange("O3").setFormula(
    "=IF(O2=\"\",\"\",IF(O2>=80.3,\"Excellent (grade A)\",IF(O2>=68,\"Good / Acceptable\",IF(O2>=51,\"Poor / Marginal\",\"Awful / Not acceptable\"))))");
  skor.setColumnWidth(14, 160);
  skor.setFrozenRows(1);
}
