"""Time-dependent pay questions where a single missing qualifier reverses the answer."""

import re
from datetime import date

from pasalkini.answer.context import Library
from pasalkini.answer.evidence import RuleAnswer, current, lines
from pasalkini.answer.verify import Passage, body_of
from pasalkini.temporal.corpus import DatedChunk


def paragraph(article: DatedChunk, number: int) -> Passage | None:
    """Include every list item, even when a PDF put the first item on the heading line."""
    match = re.search(
        rf"^\({number}\) .*?(?=^\(\d+\) |\Z)", body_of(article), re.MULTILINE | re.DOTALL
    )
    if not match:
        return None
    text = match.group().rstrip()
    return Passage(article, text, [(match.start(), match.start() + len(text))])


def severance_table(library: Library, day: date) -> RuleAnswer | None:
    new = current(library, "uu-27-2026/pasal-232", day)
    article = new or current(library, "uu-13-2003/pasal-156", day)
    if not article:
        return None
    if new:
        evidence = lines(new, "faktor pengali sesuai dengan alasan", "ketentuan paling sedikit")
        if not evidence:
            return None
        return RuleAnswer(
            "Tabel pesangon menetapkan batas paling sedikit. Untuk menentukan jumlah "
            "yang dibayarkan, perhatikan juga faktor pengali sesuai alasan PHK.",
            [evidence],
        )
    clause = lines(article, "(2) Perhitungan uang pesangon")
    if clause and "paling sedikit" in clause.quote:
        return RuleAnswer("Tabel pesangon menetapkan jumlah minimal (paling sedikit).", [clause])
    heading = "diberikan dengan ketentuan sebagai berikut"
    clause = lines(article, "(2) Uang pesangon")
    if not clause or heading not in clause.quote:
        return None
    ruling = "mk-168-puu-xxi-2023/amar-22"
    if ruling in article.rulings:
        judgment = current(library, ruling, day)
        reading = judgment and lines(judgment, "paling sedikit")
        if not reading:
            return None
        return RuleAnswer(
            "Tabel pesangon menetapkan jumlah minimal. Putusan MK 168/PUU-XXI/2023 "
            "memaknai ketentuan Pasal 156 ayat (2) sebagai “paling sedikit”.",
            [clause, reading],
        )
    table = lines(article, "(2) Uang pesangon", "masa kerja kurang dari 1", "9 (sembilan) bulan")
    if not table or "8 (delapan) tahun atau lebih" not in table.quote:
        return None
    evidence = [table]
    regulation = current(library, "pp-35-2021/pasal-40", day)
    if regulation and (same := lines(regulation, heading)):
        evidence.append(same)
    return RuleAnswer(
        "Pada tanggal ini Pasal 156 ayat (2) memakai rumusan “diberikan dengan ketentuan "
        "sebagai berikut” dan tidak menyebut “paling sedikit”. Tabel menetapkan besaran "
        "menurut masa kerja, dari 1 bulan upah untuk masa kerja kurang dari 1 tahun "
        "hingga 9 bulan upah untuk 8 tahun atau lebih. Tabel saja belum menentukan "
        "jumlah akhir yang diterima setiap pekerja.",
        evidence,
    )


def housing_allowance(library: Library, day: date) -> RuleAnswer | None:
    article = current(library, "uu-27-2026/pasal-232", day) or current(
        library, "uu-13-2003/pasal-156", day
    )
    clause = article and paragraph(article, 4)
    if not clause or "Uang penggantian hak" not in clause.quote:
        return None
    if "penggantian perumahan" in clause.quote and "15%" in clause.quote:
        return RuleAnswer(
            "Ya. Bagi pekerja yang memenuhi syarat, uang penggantian hak mencakup "
            "penggantian perumahan serta pengobatan dan perawatan sebesar 15% dari "
            "uang pesangon dan/atau uang penghargaan masa kerja.",
            [clause],
        )
    required = ("cuti tahunan", "ongkos pulang", "hal-hal lain", "perjanjian kerja bersama")
    if "perumahan" in clause.quote.lower() or not all(
        word in clause.quote.lower() for word in required
    ):
        return None
    evidence = [clause]
    court_note = ""
    if article.provision_id == "uu-13-2003/pasal-156":
        ruling = current(library, "mk-168-puu-xxi-2023/amar-24", day)
        decision = ruling and lines(ruling, "Pasal 156 ayat (4)")
        if decision and "tidak dapat diterima" in decision.quote:
            evidence.append(decision)
            court_note = (
                " Putusan MK 168/PUU-XXI/2023 menyatakan permohonan terkait Pasal 156 "
                "ayat (4) tidak dapat diterima, sehingga komponen 15% tidak dipulihkan."
            )
    regulation = current(library, "pp-35-2021/pasal-40", day)
    if regulation and article.provision_id == "uu-13-2003/pasal-156":
        extra = paragraph(regulation, 4)
        if extra and "cuti tahunan" in extra.quote:
            evidence.append(extra)
    return RuleAnswer(
        "Tidak. Daftar uang penggantian hak saat PHK tidak lagi mencantumkan penggantian "
        "perumahan serta pengobatan dan perawatan sebesar 15%. Daftar itu mencakup cuti "
        "tahunan yang belum diambil dan belum gugur, ongkos pulang pekerja dan keluarganya "
        "ke tempat pekerja diterima bekerja, serta hak lain yang diatur dalam perjanjian "
        "kerja, peraturan perusahaan, atau perjanjian kerja bersama." + court_note,
        evidence,
    )


def wage_deferral(library: Library, day: date) -> RuleAnswer | None:
    new = current(library, "uu-27-2026/pasal-140", day)
    if new:
        conditions = lines(
            new,
            "dilarang membayar",
            "permohonan perkecualian",
            "audit secara eksternal",
            "dilampirkan dalam permohonan",
        )
        if not conditions:
            return None
        return RuleAnswer(
            "Perusahaan tidak boleh menunda sendiri penerapan upah minimum. Perusahaan "
            "yang belum mampu memenuhinya dapat memohon perkecualian kepada gubernur. "
            "Hasil kesepakatan bipartit dan audit eksternal harus dilampirkan untuk "
            "ditetapkan oleh gubernur.",
            [conditions],
        )
    # The deletion instruction itself is a dated record. Never cite the expired permission.
    versions = library.versions("uu-13-2003/pasal-90", day, history=False)
    if len(versions) != 1:
        return None
    article = versions[0]
    original = lines(
        article, "dilarang membayar", "dapat dilakukan penangguhan", "Keputusan Menteri"
    )
    if original and article.status != "repealed":
        return RuleAnswer(
            "Pengusaha dilarang membayar upah di bawah upah minimum. Jika pengusaha "
            "tidak mampu membayarnya, Pasal 90 ayat (2) memungkinkan penangguhan. "
            "Penangguhan harus mengikuti tata cara yang diatur dengan Keputusan Menteri.",
            [original],
        )
    removed = lines(article, "Pasal 90 dihapus")
    floor = current(library, "uu-13-2003/pasal-88e", day)
    small = current(library, "uu-13-2003/pasal-90b", day)
    prohibition = floor and lines(floor, "dilarang membayar upah lebih rendah dari upah minimum")
    exception = small and lines(small, "dikecualikan", "ditetapkan berdasarkan kesepakatan")
    if article.status != "repealed" or not removed or not prohibition or not exception:
        return None
    evidence = [removed, prohibition, exception]
    regulation = current(library, "pp-36-2021/pasal-23", day)
    if regulation and (also := lines(regulation, "dilarang membayar")):
        evidence.append(also)
    return RuleAnswer(
        "Tidak. Pasal 90 yang mengatur penangguhan upah minimum sudah dihapus. "
        "Pengusaha dilarang membayar upah di bawah upah minimum yang berlaku. "
        "Usaha mikro dan kecil yang memenuhi syarat mendapat pengecualian tersendiri "
        "dengan upah berdasarkan kesepakatan pengusaha dan pekerja.",
        evidence,
    )


def small_business(library: Library, day: date) -> RuleAnswer | None:
    new = current(library, "uu-27-2026/pasal-144", day)
    if new:
        terms = lines(
            new, "dikecualikan bagi usaha mikro", "berdasarkan kesepakatan", "lima puluh persen"
        )
        if not terms:
            return None
        return RuleAnswer(
            "Usaha mikro dan kecil dikecualikan dari ketentuan upah minimum. Upah harus "
            "disepakati pemberi kerja dan pekerja, paling rendah 50% dari upah minimum "
            "yang berlaku.",
            [terms],
        )
    original = current(library, "uu-13-2003/pasal-90", day)
    if original:
        general = lines(original, "dilarang membayar", "dapat dilakukan penangguhan")
        if not general:
            return None
        return RuleAnswer(
            "Ya. Pasal 90 melarang pengusaha membayar di bawah upah minimum tanpa "
            "mengecualikan usaha mikro dan kecil. Pengusaha yang tidak mampu dapat "
            "mengajukan penangguhan.",
            [general],
        )
    article = current(library, "uu-13-2003/pasal-90b", day)
    terms = article and lines(
        article, "dikecualikan", "berdasarkan kesepakatan", "rata-rata konsumsi masyarakat"
    )
    rule = current(library, "pp-36-2021/pasal-36", day)
    minimum = rule and paragraph(rule, 2)
    if not terms or not minimum or not all(x in minimum.quote for x in ("50%", "25%")):
        return None
    return RuleAnswer(
        "Usaha mikro dan kecil yang memenuhi syarat dikecualikan dari ketentuan upah "
        "minimum. Upah disepakati pengusaha dan pekerja dengan dua batas yang harus "
        "dipenuhi sekaligus, yaitu minimal 50% dari rata-rata konsumsi masyarakat provinsi "
        "dan minimal 25% di atas garis kemiskinan provinsi.",
        [terms, minimum],
    )


def sectoral_wage(library: Library, day: date) -> RuleAnswer | None:
    new = current(library, "uu-27-2026/pasal-137", day)
    distinction = (
        "Gubernur wajib menetapkan upah minimum sektoral provinsi. Untuk kabupaten/kota, "
        "gubernur dapat menetapkan upah minimum sektoral, tetapi tidak wajib."
    )
    if new:
        clause = lines(new, "Gubernur wajib menetapkan", "Gubernur dapat menetapkan")
        if clause and clause.quote.lower().count("upah minimum sektoral") == 2:
            return RuleAnswer(distinction, [clause])
        return None
    previous = current(library, "uu-13-2003/pasal-89", day)
    if previous:
        clause = lines(
            previous, "dapat terdiri atas", "berdasarkan sektor", "ditetapkan oleh Gubernur"
        )
        if not clause:
            return None
        return RuleAnswer(
            "Gubernur dapat menetapkan upah minimum sektoral di provinsi atau kabupaten/kota. "
            "Pasal 89 tidak mewajibkan penetapan untuk setiap sektor. Gubernur memperhatikan "
            "rekomendasi Dewan Pengupahan Provinsi dan/atau bupati atau wali kota.",
            [clause],
        )
    base = current(library, "uu-13-2003/pasal-88c", day)
    if not base:
        return None
    ruling = "mk-168-puu-xxi-2023/amar-12"
    if ruling in base.rulings:
        judgment = current(library, ruling, day)
        reading = judgment and lines(judgment, "dan dapat untuk kabupaten/kota")
        if not reading or "wajib menetapkan upah minimum sektoral" not in reading.quote.lower():
            return None
        province = current(library, "pp-36-2021/pasal-35a", day)
        district = current(library, "pp-36-2021/pasal-35f", day)
        must = province and lines(province, "wajib menetapkan Upah minimum sektoral provinsi")
        may = district and lines(district, "dapat menetapkan Upah minimum sektoral kabupaten/kota")
        evidence = [must, may, reading] if must and may else [reading]
        categories = current(library, "pp-36-2021/pasal-25", day)
        types = categories and paragraph(categories, 1)
        if types and "sektoral kabupaten/kota dengan syarat tertentu" in types.quote.lower():
            evidence.append(types)
            distinction += " Penetapan di kabupaten/kota harus memenuhi syarat tertentu."
        return RuleAnswer(distinction + " Ini mengikuti Putusan MK 168/PUU-XXI/2023.", evidence)
    levels = lines(base, "wajib menetapkan Upah minimum provinsi", "dapat menetapkan Upah minimum")
    regulation = current(library, "pp-36-2021/pasal-25", day)
    categories = regulation and paragraph(regulation, 1)
    versions = library.versions("uu-13-2003/pasal-89", day, history=False)
    removed = lines(versions[0], "Pasal 89 dihapus") if len(versions) == 1 else None
    if not removed or not levels or not categories or "sektoral" in categories.quote.lower():
        return None
    return RuleAnswer(
        "Pasal 89 tentang jenis upah minimum telah dihapus. Pada tanggal ini "
        "ketentuan yang berlaku tidak mengatur penetapan upah minimum "
        "sektoral oleh gubernur. Jenis yang tercantum hanya upah minimum provinsi dan "
        "upah minimum kabupaten/kota dengan syarat tertentu.",
        [categories, removed, levels],
    )


def annual_adjustment(library: Library, day: date) -> RuleAnswer | None:
    """PDF extraction lost fraction bars and α. Display the checked transcription
    only with its own version and the corresponding lines of the original article.
    JDIH Kemnaker, peraturan/baca_digital/1724, /2406, /2802 and /3126.
    """
    new = current(library, "uu-27-2026/pasal-139", day)
    if new:
        evidence = lines(new, "pertumbuhan ekonomi, inflasi", "nol koma lima", "nilai tertinggi")
        if not evidence or "(satu)" not in evidence.quote:
            return None
        return RuleAnswer(
            "Formula upah minimum mempertimbangkan pertumbuhan ekonomi, inflasi, "
            "dan indeks tertentu antara 0,5 dan 1. Penentuan upah minimum memakai "
            "nilai tertinggi antara hasil formula dan kebutuhan hidup layak yang "
            "disepakati dewan pengupahan daerah.",
            [evidence],
        )
    rule = current(library, "pp-36-2021/pasal-26", day)
    if not rule:
        return None
    if rule.source_id == "pp-36-2021/pasal-26":
        calculation = lines(
            rule, "batas atas UM(t)", "batas bawah UM(t)", "Max(PE", "tingkat provinsi"
        )
        province = current(library, "pp-36-2021/pasal-27", day)
        cap = province and lines(province, "lebih tinggi dari batas atas")
        if not calculation or not cap:
            return None
        return RuleAnswer(
            "Misalkan U adalah upah minimum saat ini, A batas atas dan B batas bawah "
            "(50% dari A). Upah minimum tahun berikutnya = U + maks(pertumbuhan ekonomi, "
            "inflasi) × (A − U) / (A − B) × U. Gunakan pertumbuhan ekonomi dan inflasi "
            "provinsi. Jika UMP saat ini melebihi batas atas, UMP tahun berikutnya tetap.",
            [calculation, cap],
        )
    bounds = {
        "pp-51-2023/pasal-i/angka-3": ("0,10", "0,30"),
        "pp-49-2025/pasal-i/angka-7": ("0,50", "0,90"),
    }
    if rule.source_id not in bounds:
        return None
    low, high = bounds[rule.source_id]
    general = lines(
        rule,
        "variabel pertumbuhan ekonomi, inflasi",
        "(4) Formula",
        "(5) Nilai penyesuaian",
        low,
        "ditentukan nilainya oleh dewan",
        "lebih kecil atau sama dengan",
    )
    if not general or high not in general.quote:
        return None
    text = (
        "Upah minimum tahun depan = upah minimum tahun ini + nilai penyesuaian. "
        "Penyesuaian = [inflasi + (pertumbuhan ekonomi × α)] × upah minimum tahun ini. "
        f"Dewan pengupahan menentukan indeks α antara {low} dan {high}. "
        "Jika penyesuaian nol atau negatif, upah minimum tetap."
    )
    evidence = [general]
    if rule.source_id == "pp-51-2023/pasal-i/angka-3":
        special = current(library, "pp-36-2021/pasal-26a", day)
        condition = special and lines(
            special, "melebihi rata-rata konsumsi rumah tangga", "pertumbuhan ekonomi sebagaimana"
        )
        if not condition:
            return None
        evidence.append(condition)
        text += (
            " Jika upah minimum sudah melebihi rata-rata konsumsi rumah tangga dibagi "
            "rata-rata jumlah anggota rumah tangga yang bekerja di daerah itu, penyesuaian "
            "hanya memakai pertumbuhan ekonomi × α × upah minimum tahun ini. "
            "Jika pertumbuhan negatif, upah minimum tetap."
        )
    return RuleAnswer(text, evidence)


def pay_answer(q: str, library: Library, day: date, *, status: bool) -> RuleAnswer | None:
    """Match the issue, not a question ID. Keep amounts, comparisons and procedures
    with the calculator or the general answer pipeline.
    """
    if re.search(
        r"\b(?:bandingkan|perbedaan|sebelum|sesudah|riwayat|sejarah|sanksi|prosedur|"
        r"dokumen|mengapa|kapan|pajak|pensiun|meninggal|pailit|resign|pesangon saya)\b"
        r"|\brp\s*\d|\d+\s*(?:juta|tahun kerja|bulan upah)\b"
        r"|\b(?:lembur|telat|terlambat|pembayaran gaji|menuntut|denda|terkena|menghukum)\b",
        q,
    ):
        return None
    if (
        re.search(r"\b(?:uph|uang penggantian hak)\b", q)
        and re.search(r"\b(?:perumahan|pengobatan|perawatan)\b", q)
        and re.search(r"\b(?:masih|termasuk|ada|mencakup|komponen)\b", q)
        and not re.search(r"\b(?:berapa|hitung|menghitung|mendapatkan|mengajukan)\b", q)
    ):
        return housing_allowance(library, day)
    if status:
        return None
    if "pesangon" in q:
        if (
            re.search(r"\b(?:minimal|minimum|paling sedikit|jumlah pasti|jumlah tetap)\b", q)
            and re.search(r"\b(?:tabel|besaran|angka|jumlah|batas)\b", q)
            and not re.search(
                r"\b(?:berapa|dihitung|upah minimum|usaha kecil|mikro|efisiensi)\b", q
            )
        ):
            return severance_table(library, day)
        return None
    if not re.search(r"\b(?:upah minimum|umr|ump|ums|umsp|umsk)\b", q):
        return None
    if (
        re.search(r"\busaha (?:mikro|kecil)\b", q)
        and re.search(r"\b(?:wajib|berlaku|harus)\b", q)
        and not re.search(r"\b(?:berapa|menengah|cara|sektoral|penangguhan|sanksi|menunda)\b", q)
    ):
        return small_business(library, day)
    if re.search(r"\b(?:sektoral|ums|umsp|umsk)\b", q):
        if (
            "gubernur" in q
            and re.search(r"\b(?:dapat|boleh|wajib|harus|kewajiban|pilihan)\b", q)
            and re.search(r"\b(?:menetapkan|ditetapkan|penetapan|menetapkannya)\b", q)
            and not re.search(r"\b(?:berapa|cara|bagaimana|rumus|besaran|menunda)\b", q)
        ):
            return sectoral_wage(library, day)
        return None
    if (
        re.search(r"\b(?:penangguhan|menangguhkan|ditangguhkan|menunda|ditunda)\b", q)
        and re.search(r"\b(?:tidak|belum|tak) (?:sanggup|mampu)\b", q)
        and not re.search(r"\b(?:cara|bagaimana|berapa|tunggakan|selisih|usaha kecil|mikro)\b", q)
    ):
        return wage_deferral(library, day)
    if (
        re.search(r"\b(?:rumus|formula)\b", q)
        and re.search(r"\b(?:kenaikan|penyesuaian|disesuaikan|tahunan|setiap tahun)\b", q)
        and not re.search(r"\b(?:hitungkan|wilayah baru|usaha kecil|mikro|contoh)\b", q)
    ):
        return annual_adjustment(library, day)
    return None
