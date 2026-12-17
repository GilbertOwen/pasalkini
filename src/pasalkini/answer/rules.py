"""Narrow, dated answers for distinctions the model loses even with the right quote.

Use the library's version boundaries, never the calendar year in the question. An
unrecognized wording or missing companion clause leaves the normal pipeline in charge.
"""

import re
from datetime import date

from pasalkini.answer.context import Library, as_ruled
from pasalkini.answer.evidence import RuleAnswer, current, lines
from pasalkini.answer.pay import pay_answer
from pasalkini.answer.understand import Understanding


def job_loss(library: Library, day: date, today: date) -> RuleAnswer | None:
    provision = "uu-40-2004/pasal-46a"
    right = current(library, provision, day)
    wording = "berhak mendapatkan jaminan kehilangan pekerjaan"
    if right is None:
        # A general social insurance provision cannot establish a specific program.
        versions = library.by_provision.get(provision)
        if versions and day < versions[0].valid_from <= today:
            later = lines(versions[0], wording)
            if later:
                return RuleAnswer("", [], [later])  # use the pipeline's later-law notice
        return None
    benefits = current(library, "uu-40-2004/pasal-46d", day)
    entitlement = lines(right, wording)
    condition = benefits and lines(benefits, "setelah mempunyai masa kepesertaan tertentu")
    if not entitlement or not condition:
        return None
    return RuleAnswer(
        "Pekerja yang mengalami PHK berhak atas Jaminan Kehilangan Pekerjaan (JKP). "
        "Untuk menerima manfaatnya, peserta harus memenuhi syarat masa kepesertaan. "
        "Informasi tentang PHK saja belum cukup untuk memastikan Anda memenuhi syarat itu.",
        [entitlement, condition],
    )


def contract_expiry(library: Library, day: date) -> RuleAnswer | None:
    expiry = current(library, "uu-13-2003/pasal-61", day)
    early = current(library, "uu-13-2003/pasal-62", day)
    if not expiry or expiry.source_id != "uu-13-2003/pasal-61" or not early:
        return None
    if current(library, "uu-13-2003/pasal-61a", day):
        return None
    end = lines(expiry, "Perjanjian kerja berakhir apabila", "berakhirnya jangka waktu")
    damages = lines(early, "sebelum berakhirnya jangka waktu")
    if not end or not damages or "diwajibkan membayar ganti rugi" not in damages.quote:
        return None
    return RuleAnswer(
        "Jika kontrak kerja (PKWT) habis sesuai jangka waktunya, ketentuan ini tidak "
        "mewajibkan perusahaan membayar uang kompensasi. Jika salah satu pihak mengakhiri "
        "kontrak lebih awal di luar alasan dalam Pasal 61 ayat (1), pihak itu wajib "
        "membayar ganti rugi kepada pihak lain sebesar upah sampai akhir masa kontrak.",
        [end, damages],
    )


def long_leave(library: Library, day: date) -> RuleAnswer | None:
    leave = current(library, "uu-13-2003/pasal-79", day)
    if not leave:
        return None
    if leave.source_id == "uu-13-2003/pasal-79":
        terms = lines(
            leave,
            "Pengusaha wajib memberi waktu istirahat",
            "istirahat panjang sekurang-kurangnya 2 (dua) bulan",
            "hanya berlaku bagi pekerja/buruh yang bekerja pada perusahaan tertentu",
        )
        if not terms:
            return None
        return RuleAnswer(
            "Hanya perusahaan tertentu yang wajib memberi istirahat panjang setelah "
            "pekerja bekerja 6 tahun terus-menerus di perusahaan yang sama. Lamanya "
            "sekurang-kurangnya 2 bulan, masing-masing 1 bulan pada tahun ketujuh dan "
            "kedelapan. Selama dua tahun itu pekerja tidak mendapat cuti tahunan. "
            "Ketentuan ini berlaku lagi setiap kelipatan 6 tahun masa kerja.",
            [terms],
        )
    clause = lines(leave, "perusahaan tertentu dapat memberikan istirahat panjang")
    if not clause:
        return None
    if "mk-168-puu-xxi-2023/amar-8" not in leave.rulings:
        if leave.source_id not in {
            "uu-11-2020/pasal-81/angka-23",
            "perppu-2-2022/pasal-81/angka-25",
        }:
            return None
        return RuleAnswer(
            "Masa kerja 6 tahun tidak otomatis mewajibkan perusahaan memberi istirahat "
            "panjang. Pada tanggal ini, perusahaan tertentu dapat memberikannya sesuai "
            "perjanjian kerja, peraturan perusahaan, atau perjanjian kerja bersama.",
            [clause],
        )
    if as_ruled(library, leave, clause.quote) == clause.quote:
        return None
    return RuleAnswer(
        "Perusahaan tertentu wajib memberikan istirahat panjang. Mahkamah Konstitusi "
        "menghapus kata “dapat” dari ketentuan ini. Masa kerja 6 tahun saja belum cukup "
        "untuk memastikan hak Anda. Periksa ketentuannya dalam perjanjian kerja, "
        "peraturan perusahaan, atau perjanjian kerja bersama.",
        [clause],
    )


def contract_limit(library: Library, day: date, *, new_contract: bool) -> RuleAnswer | None:
    original = current(library, "uu-13-2003/pasal-59", day)
    if original and original.source_id == "uu-13-2003/pasal-59":
        term = lines(
            original,
            "paling lama 2 (dua) tahun dan hanya boleh diperpanjang 1 (satu) kali "
            "untuk jangka waktu paling lama 1 (satu) tahun",
            "setelah melebihi masa tenggang waktu 30 (tiga puluh) hari",
        )
        if not term:
            return None
        return RuleAnswer(
            "Untuk kontrak kerja berdasarkan jangka waktu, batas totalnya 3 tahun. "
            "Kontrak awal paling lama 2 tahun dan hanya boleh diperpanjang sekali "
            "paling lama 1 tahun. Pembaruan kontrak berbeda dari perpanjangan. "
            "Pembaruan hanya boleh sekali, paling lama 2 tahun, setelah lewat masa "
            "tenggang 30 hari sejak kontrak lama berakhir.",
            [term],
        )
    article = current(library, "uu-27-2026/pasal-82", day)
    if not article:
        previous = current(library, "pp-35-2021/pasal-8", day)
        if not previous or previous.source_id != "pp-35-2021/pasal-8":
            return None
        limit = lines(
            previous,
            "PKWT berdasarkan jangka waktu",
            "keseluruhan PKWT beserta perpanjangannya tidak lebih dari 5 (lima) tahun",
            "tetap dihitung sejak terjadinya Hubungan Kerja berdasarkan PKWT",
        )
        if not limit:
            return None
        evidence = [limit]
        basis = current(library, "uu-13-2003/pasal-56", day)
        if basis and "mk-168-puu-xxi-2023/amar-4" in basis.rulings:
            clause = lines(basis, "ditentukan berdasarkan Perjanjian Kerja")
            if clause:
                evidence.append(clause)  # finish() shows the court's reading of this clause
        return RuleAnswer(
            "Untuk kontrak kerja berdasarkan jangka waktu, total masa kontrak termasuk "
            "perpanjangannya paling lama 5 tahun. Jika pekerjaan belum selesai saat kontrak "
            "akan berakhir, pekerja dan pengusaha dapat menyepakati perpanjangan dalam "
            "batas tersebut. Masa kerja tetap dihitung sejak awal hubungan kerja.",
            evidence,
        )
    if not new_contract or article.source_id != "uu-27-2026/pasal-82":
        return None
    term = lines(
        article,
        "paling lama 2 (dua) tahun dan hanya dapat diperpanjang 2 (dua) kali "
        "dengan masing-masing perpanjangan paling lama 1 (satu) tahun",
    )
    if not term:
        return None
    return RuleAnswer(
        "Untuk kontrak kerja waktu tertentu yang baru, batas totalnya 4 tahun jika kedua "
        "perpanjangan dipakai penuh. Kontrak awal paling lama 2 tahun dan hanya dapat "
        "diperpanjang 2 kali, masing-masing paling lama 1 tahun.",
        [term],
    )


def dated_answer(
    question: str, u: Understanding, library: Library, today: date
) -> RuleAnswer | None:
    """Only direct, single-topic explanations. Leave calculations and comparisons alone."""
    if u.intent not in ("jelaskan", "status") or u.provisions or question.count("?") > 1:
        return None
    q = " ".join(question.lower().split())
    pay = pay_answer(q, library, u.as_of, status=u.intent == "status")
    if pay or u.intent == "status":
        return pay
    if re.search(
        r"\b(?:bagaimana|prosedur|bandingkan|perbedaan|sanksi|sekaligus|atau|"
        r"mengundurkan diri|pensiun|meninggal|menolak|melapor)\b",
        q,
    ):
        return None
    if (
        re.search(r"\b(?:jkp|jaminan kehilangan pekerjaan)\b", q)
        and re.search(r"\b(?:di-?)?phk\b|\bpemutusan hubungan kerja\b", q)
        and re.search(r"\b(?:berhak|mendapat|dapat|ada|mendapatkan)\b", q)
        and not re.search(r"\b(?:berapa|kapan|cara|lama|besaran|pesangon|klaim)\b", q)
    ):
        return job_loss(library, u.as_of, today)
    if (
        re.search(r"\b(?:cuti|istirahat) panjang\b", q)
        and re.search(r"\b(?:6|enam) tahun\b", q)
        and re.search(r"\b(?:berhak|wajib|harus|dapat)\b", q)
        and not re.search(r"\b(?:uang|diganti|phk|kapan|kompensasi|pesangon)\b", q)
    ):
        return long_leave(library, u.as_of)
    if not re.search(r"\b(?:pkwt|kontrak(?:nya)?|perjanjian kerja waktu tertentu)\b", q):
        return None
    if (
        "uang kompensasi" in q
        and re.search(r"\b(?:habis|berakhir|selesai)\b", q)
        and not re.search(r"\b(?:sebelum|lebih awal|diputus|phk|resign|berapa|kapan)\b", q)
    ):
        return contract_expiry(library, u.as_of)
    if (
        re.search(r"\b(?:perpanjangan(?:nya)?|diperpanjang)\b", q)
        and re.search(r"\b(?:maksimal|paling lama|batas|total)\b", q)
        and re.search(r"\b(?:tahun|lama|jangka waktu|durasi)\b", q)
        and not re.search(
            r"\b(?:kompensasi|pemberitahuan|tenggat|percobaan|lembur|cuti|visa|sewa|"
            r"selesai(?:nya)?|pelanggaran|pembaruan)\b",
            q,
        )
    ):
        return contract_limit(
            library, u.as_of, new_contract=bool(re.search(r"\b(?:baru|akan)\b", q))
        )
    return None
