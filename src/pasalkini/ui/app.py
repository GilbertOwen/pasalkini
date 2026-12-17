"""The four screens (Gradio), mounted at /ui by the API.

Tanya       a question and an optional date → the checked answer and its sources; a cited
            article opens in full, as it stood on that date
Perubahan   one article's timeline and versions, and the word-level changes between any two
Aturan      a law as it stood on a date
Pesangon    severance and PKWT compensation, by rule

Every screen calls pasalkini.service.Service in-process; nothing here reads data or talks to the
model itself. What is shown is built in pasalkini.ui.render.

Nothing is sent outside the machine: Gradio's usage analytics are off and the theme uses the
system's fonts instead of fonts fetched from Google.
"""

from datetime import date

import gradio as gr
from fastapi import FastAPI

from pasalkini.service import MAX_TURNS, Service, turn_of
from pasalkini.temporal.query import format_date
from pasalkini.tools.pesangon import CalculatorError
from pasalkini.ui.plain import OTHER_TITLES
from pasalkini.ui.render import (
    answer_html,
    calculation_html,
    conversation_html,
    diff_html,
    history_html,
    law_html,
    notice,
    provision_html,
    question_html,
    version_label,
    versions_html,
)

PATH = "/ui"
HEADER = """<header class="pk-head">
<h1>PasalKini</h1>
<p>Tanya soal hak dan kewajiban di tempat kerja, dengan kata-kata Anda sendiri. Jawabannya
menurut aturan ketenagakerjaan yang berlaku pada tanggal kejadian.</p>
</header>"""
BANNER = """<div class="pk-banner">
<p><strong>Ini informasi hukum, bukan nasihat hukum.</strong> Jawaban dibuat oleh AI yang berjalan
di komputer ini, dari teks peraturan resmi, dan bisa keliru: cocokkan dengan bunyi pasal yang
dikutip di bawah jawaban.</p>
<details><summary>Selengkapnya</summary>
<p>Aturan ketenagakerjaan sudah beberapa kali berubah. PasalKini mencari aturan yang berlaku pada
tanggal kejadian Anda, bukan sekadar aturan yang kalimatnya paling mirip dengan pertanyaan. Untuk
masalah dengan pemberi kerja atau tenggat waktu, hubungi dinas ketenagakerjaan setempat, serikat
pekerja, atau Lembaga Bantuan Hukum (LBH).</p>
<p>Pertanyaan dicatat di komputer ini tanpa data pribadi selama 30 hari, lalu dihapus. Jangan
menuliskan nama lengkap, NIK atau nomor telepon.</p>
</details>
</div>"""
# Everyday words, about today, no article numbers: what someone with no legal background asks.
# The last one shows that the answer depends on the date. Each was tried in the app.
EXAMPLES = [
    ["Saya karyawan kontrak. Berapa lama kontrak kerja boleh dibuat dan diperpanjang?", None],
    ["Berapa jam paling lama saya boleh disuruh lembur dalam sehari?", None],
    ["Bolehkah perusahaan menahan ijazah saya?", None],
    ["Perusahaan tempat saya bekerja pailit. Berapa kali uang pesangon yang harus dibayar?", None],
    [
        "Saya di-PHK karena perusahaan tutup permanen, setelah 5 tahun bekerja dengan gaji "
        "Rp6.000.000. Berapa pesangon saya?",
        None,
    ],
    ["Berapa jam maksimal lembur dalam sehari?", "2019-06-01"],
]

# Colours carry meaning: ink and paper; one blue for what can be acted on; green, amber and
# brick only for an article's status (in force, conditional, deleted). Fonts are the system's:
# nothing is fetched from the internet. Quoted law is set in a serif, so that the text of a
# regulation never looks like a sentence written by the model.
INK, INK_DARK = "#1E2A3A", "#E3E7ED"
MUTED, MUTED_DARK = "#5A6472", "#9BA4B1"
PAPER, PAPER_DARK = "#FFFFFF", "#1A2029"
PAGE, PAGE_DARK = "#F2F3F1", "#12161D"
LINE, LINE_DARK = "#D8DBD5", "#2D3542"
BLUE, BLUE_DARK = "#2B4C8C", "#93ACDD"
THEME = gr.themes.Base(
    font=["Segoe UI", "system-ui", "Roboto", "sans-serif"],
    font_mono=["Consolas", "ui-monospace", "monospace"],
).set(
    body_background_fill=PAGE,
    body_background_fill_dark=PAGE_DARK,
    body_text_color=INK,
    body_text_color_dark=INK_DARK,
    body_text_color_subdued=MUTED,
    body_text_color_subdued_dark=MUTED_DARK,
    background_fill_primary=PAPER,
    background_fill_primary_dark=PAPER_DARK,
    background_fill_secondary=PAGE,
    background_fill_secondary_dark=PAGE_DARK,
    block_background_fill=PAPER,
    block_background_fill_dark=PAPER_DARK,
    block_border_color=LINE,
    block_border_color_dark=LINE_DARK,
    border_color_primary=LINE,
    border_color_primary_dark=LINE_DARK,
    block_shadow="none",
    block_shadow_dark="none",
    block_radius="4px",
    input_radius="3px",
    button_large_radius="3px",
    button_medium_radius="3px",
    button_small_radius="3px",
    input_background_fill=PAPER,
    input_background_fill_dark=PAGE_DARK,
    input_border_color=LINE,
    input_border_color_dark=LINE_DARK,
    input_border_color_focus=BLUE,
    input_border_color_focus_dark=BLUE_DARK,
    color_accent=BLUE,
    color_accent_soft="#E5EBF5",
    color_accent_soft_dark="#243250",
    border_color_accent=BLUE,
    border_color_accent_dark=BLUE_DARK,
    link_text_color=BLUE,
    link_text_color_dark=BLUE_DARK,
    button_primary_background_fill=BLUE,
    button_primary_background_fill_dark=BLUE_DARK,
    button_primary_background_fill_hover="#213C70",
    button_primary_background_fill_hover_dark="#B0C3E8",
    button_primary_border_color=BLUE,
    button_primary_border_color_dark=BLUE_DARK,
    button_primary_text_color="#FFFFFF",
    button_primary_text_color_dark="#0F1726",
    button_secondary_background_fill=PAPER,
    button_secondary_background_fill_dark=PAPER_DARK,
    button_secondary_border_color=LINE,
    button_secondary_border_color_dark=LINE_DARK,
    checkbox_label_background_fill_selected="#E5EBF5",
    checkbox_label_background_fill_selected_dark="#243250",
    checkbox_background_color_selected=BLUE,
    checkbox_background_color_selected_dark=BLUE_DARK,
)
CSS = """
:root { --pk-blue: #2B4C8C; --pk-green: #2F6B3F; --pk-amber: #8A6100; --pk-brick: #8E2B2B;
  --pk-serif: Cambria, Georgia, "Times New Roman", serif; }
.dark { --color-accent: #93ACDD; --pk-blue: #93ACDD;
  --pk-green: #84C295; --pk-amber: #DDB45A; --pk-brick: #DE8E8E; }
.gradio-container { max-width: 880px !important; margin: 0 auto !important; }

.pk-head { padding: 18px 0 4px; }
.pk-head h1 { font-size: 1.9em; font-weight: 700; letter-spacing: -0.01em; margin: 0; }
.pk-head p { margin: 2px 0 0; color: var(--body-text-color-subdued); }
.pk-banner { border-left: 3px solid var(--pk-amber); padding: 2px 0 2px 14px;
  font-size: 0.92em; line-height: 1.5; }
.pk-banner p { margin: 4px 0; }
.pk-banner summary { cursor: pointer; color: var(--link-text-color); width: fit-content; }
.pk-banner summary:focus-visible { outline: 2px solid var(--pk-blue); outline-offset: 2px; }

.pk-when { align-items: flex-end !important; }
.pk-ask { flex-grow: 0 !important; min-height: 44px; margin-bottom: 1px; }
.pk-you { margin: 0 0 10px auto; width: fit-content; max-width: 80%; padding: 8px 14px;
  border-radius: 12px 12px 3px 12px; background: var(--color-accent-soft);
  white-space: pre-wrap; }
.pk-asked { font-size: 0.88em; color: var(--body-text-color-subdued); margin: -2px 0 8px; }
.pk-conversation { display: flex; flex-direction: column; gap: 14px; }
.pk-turn { border-bottom: 1px solid var(--border-color-primary); padding-bottom: 12px; }
.pk-turn-date { font-size: 0.85em; color: var(--body-text-color-subdued); margin: 0 0 2px; }
.pk-turn-said { white-space: pre-wrap; max-width: 68ch; }
.pk-hint { font-size: 0.86em; color: var(--body-text-color-subdued); margin: -4px 0 0; }
.pk-status { color: var(--body-text-color-subdued); min-height: 1.4em; }
.pk-examples { gap: 0 !important; }
.pk-examples-title { font-size: 0.92em; color: var(--body-text-color-subdued); margin: 6px 0 2px; }
.pk-example { justify-content: flex-start !important; text-align: left !important;
  border: none !important; background: none !important; box-shadow: none !important;
  color: var(--link-text-color) !important; font-weight: 400 !important;
  padding: 3px 10px !important; min-height: 0 !important; white-space: normal !important;
  font-size: 0.95em !important; }
.pk-example:hover { text-decoration: underline; }

.pk-answer, .pk-article { line-height: 1.6; }
.pk-asof { margin: 4px 0 10px; }
.pk-asof-lead { display: block; font-size: 0.9em; color: var(--body-text-color-subdued); }
.pk-date { font-size: 1.45em; font-weight: 700; letter-spacing: -0.01em; }
.pk-asof-source { font-size: 0.86em; color: var(--body-text-color-subdued); }
.pk-said { font-size: 1.1em; margin: 6px 0 18px; white-space: pre-wrap; max-width: 68ch; }
.pk-answer h4, .pk-article h4 { font-size: 0.98em; font-weight: 600; margin: 18px 0 6px; }
.pk-legal { white-space: pre-wrap; font-family: var(--pk-serif); font-size: 1.04em;
  font-weight: 400;
  border-left: 2px solid var(--border-color-primary); padding: 2px 0 2px 14px;
  margin: 6px 0 12px; max-width: 72ch; }
.pk-record { white-space: pre-wrap; font-size: 0.93em; padding: 2px 0 2px 14px;
  border-left: 2px solid var(--border-color-primary); margin: 6px 0 12px; }
.pk-passages { list-style: none; padding: 0; margin: 0; }
.pk-passages li { margin: 0 0 12px; }
.pk-passages blockquote { margin: 4px 0 0; padding: 2px 0 2px 14px; white-space: pre-wrap;
  font-family: var(--pk-serif); font-size: 1.04em; max-width: 72ch;
  font-weight: 400; font-style: normal; border-left: 3px solid var(--pk-blue); }
.pk-earlier blockquote { border-left: 3px dotted var(--body-text-color-subdued);
  color: var(--body-text-color-subdued); }
.pk-later blockquote { border-left: 3px dashed var(--pk-blue); }
.pk-nearest blockquote { border-left-color: var(--border-color-primary); }
/* Phones: all four tabs in one row instead of two behind "More tabs". */
/* Gradio measures the tabs on a hidden copy of the buttons, so both rows get the same padding. */
/* Gradio puts ".gradio-container .contain" before every rule here, so the page's own padding
   (outside .contain) cannot be changed from this sheet. */
@media (max-width: 520px) {
  .tab-wrapper .tab-container button { padding-left: 9px !important;
    padding-right: 9px !important; }
}
.pk-source { font-weight: 600; }
.pk-valid { display: block; font-size: 0.85em; color: var(--body-text-color-subdued); }
.pk-glossary { margin-top: 18px; border-left: 3px solid var(--pk-blue); padding: 0 0 0 14px; }
.pk-glossary h4 { margin-top: 0 !important; }
.pk-glossary dl { margin: 4px 0; }
.pk-glossary dt { font-weight: 600; margin-top: 6px; }
.pk-glossary dd { margin: 0; }
.pk-basis { font-size: 0.85em; color: var(--body-text-color-subdued); }
.pk-id { font-size: 0.8em; color: var(--body-text-color-subdued); background: none;
  padding: 0; margin-left: 4px; }
.pk-meta { font-size: 0.85em; color: var(--body-text-color-subdued); margin: 4px 0; }
.pk-referral { font-weight: 600; }
.pk-notice { border-left: 3px solid var(--pk-amber); padding: 6px 0 6px 14px; }
.pk-badge { font-size: 0.72em; font-weight: 600; padding: 1px 8px; border-radius: 10px;
  border: 1px solid var(--pk-amber); color: var(--pk-amber); vertical-align: middle; }
.pk-diff del { background: rgba(142, 43, 43, 0.16); text-decoration: line-through; }
.pk-diff ins { background: rgba(47, 107, 63, 0.18); text-decoration: underline; }
.pk-table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; }
.pk-table th, .pk-table td { border-bottom: 1px solid var(--border-color-primary);
  padding: 6px 10px; text-align: left; vertical-align: top; }
.pk-amount { text-align: right !important; white-space: nowrap; }
/* contain: the table's width never widens the page (on a phone it did, to 476 px); it wraps or
   scrolls inside its box instead. */
.pk-table-wrap { overflow-x: auto; max-width: 100%; contain: inline-size; }
.pk-table td { overflow-wrap: anywhere; }
.pk-answer { background: var(--background-fill-primary);
  border: 1px solid var(--border-color-primary);
  border-radius: 4px; padding: 18px 22px 12px; margin-top: 4px; }
.pk-answer > .pk-group, .pk-answer > .pk-changed { margin-top: 18px; }
.pk-changed { border-left: 3px solid var(--pk-amber); padding: 0 0 0 14px; }
.pk-changed h4 { margin-top: 0 !important; }
.pk-changed ul { margin: 4px 0; padding-left: 18px; }
.pk-fold { border-top: 1px solid var(--border-color-primary); margin-top: 14px; padding-top: 10px; }
.pk-fold summary { cursor: pointer; font-weight: 600; width: fit-content; }
.pk-fold summary:focus-visible { outline: 2px solid var(--pk-blue); outline-offset: 2px; }
.pk-fold[open] summary { margin-bottom: 8px; }
.pk-small { border-top: 1px solid var(--border-color-primary); margin-top: 16px; padding-top: 8px;
  font-size: 0.84em; color: var(--body-text-color-subdued); }
.pk-small p { margin: 2px 0; }
.pk-timeline { font-size: 0.94em; }
.pk-periods { list-style: none; padding: 0; margin: 4px 0 8px; }
.pk-periods li { display: grid; grid-template-columns: minmax(150px, 15em) 1fr; gap: 2px 16px;
  padding: 5px 0; border-bottom: 1px solid var(--border-color-primary); }
.pk-when { color: var(--body-text-color-subdued); }
.pk-now { font-weight: 600; margin: 8px 0 4px; }
.pk-subhead { font-size: 1em; font-weight: 600; margin: 18px 0 2px; }
.pk-bar { position: relative; height: 28px; margin: 14px 0 4px;
  background: var(--background-fill-secondary);
  border: 1px solid var(--border-color-primary); border-radius: 3px; overflow: hidden; }
.pk-stretch { position: absolute; top: 0; bottom: 0; display: flex; align-items: center;
  justify-content: center; font-size: 0.8em; font-weight: 600; color: #FFFFFF;
  border-right: 2px solid var(--background-fill-primary); box-sizing: border-box; }
.pk-in_force { background: var(--pk-green); }
.pk-conditional { background: var(--pk-amber); }
.pk-repealed { background: repeating-linear-gradient(135deg, var(--pk-brick) 0 4px,
  transparent 4px 8px); color: var(--pk-brick); }
.dark .pk-stretch { color: #10161F; }
.pk-axis { display: flex; justify-content: space-between; font-size: 0.82em;
  color: var(--body-text-color-subdued); }
.pk-legend { font-size: 0.82em; color: var(--body-text-color-subdued); margin: 6px 0 12px; }
.pk-key { display: inline-block; width: 10px; height: 10px; border-radius: 2px;
  margin: 0 4px 0 10px; vertical-align: -1px; }
.pk-key:first-child { margin-left: 0; }
.pk-version { border-top: 1px solid var(--border-color-primary); padding-top: 6px;
  margin-top: 10px; }
.pk-version h5 { font-size: 0.95em; font-weight: 600; margin: 4px 0; }
.pk-badge.pk-conditional { background: none; border-color: var(--pk-amber);
  color: var(--pk-amber); }
.pk-badge.pk-repealed { background: none; border-color: var(--pk-brick); color: var(--pk-brick); }
@media (max-width: 640px) { .pk-periods li { grid-template-columns: 1fr; }
  .pk-answer { padding: 14px 14px 10px; } }
/* Dropdowns: Gradio lays the arrow over the end of the text; keep the text clear of it and end
   a name that does not fit with "…" (on a phone, law names and version labels are long). */
input[role="combobox"] { padding-right: 26px !important; text-overflow: ellipsis; }
.pk-actions { justify-content: flex-end; }
.pk-actions > button { flex-grow: 0 !important; }
.pk-intro { color: var(--body-text-color-subdued); margin: 2px 0 4px; max-width: 68ch; }
.pk-calc-basis { margin: 2px 0 6px; }
.pk-table { font-variant-numeric: tabular-nums; }
.pk-table th { font-weight: 600; border-bottom: 2px solid var(--border-color-primary) !important; }
.pk-table th, .pk-table td { border-left: none !important; border-right: none !important;
  border-top: none !important; background: none !important; }
.pk-table, .pk-table tr { border: none !important; }
.pk-answer .pk-table { display: block; overflow-x: auto; }
/* Phones: four columns do not fit, so each row becomes a short list: what is received in bold,
   then each value under its heading (the td's data-label). */
@media (max-width: 640px) {
  .pk-answer .pk-table, .pk-table tbody, .pk-table tr, .pk-table td { display: block; }
  .pk-table thead { display: none; }
  .pk-table tr { padding: 8px 0; border-bottom: 1px solid var(--border-color-primary) !important; }
  .pk-table td { border-bottom: none !important; padding: 2px 0; overflow-wrap: break-word; }
  .pk-table td.pk-what { font-weight: 600; }
  .pk-table td[data-label]::before { content: attr(data-label); display: block;
    font-size: 0.82em; color: var(--body-text-color-subdued); }
  .pk-table .pk-amount { text-align: left !important; }
}
.pk-foot, .pk-foot p { font-size: 0.85em !important; color: var(--body-text-color-subdued);
  margin: 24px 0 8px; }
@media (max-width: 640px) { .pk-date { font-size: 1.25em; } .pk-head h1 { font-size: 1.6em; } }
"""


def day_of(value: object) -> date | None:
    """The date picker's value: 'YYYY-MM-DD', with or without a time after it, or nothing."""
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    try:
        return date.fromisoformat(text[:10]) if text else None
    except ValueError:
        return None


def chips(payload: dict) -> list[tuple[str, str]]:
    """One choice per cited article: its name, and what to open (article and date). A wording
    that had ended by the question's date, or began after it, is opened as it stood when it
    began."""
    found: dict[str, str] = {}
    groups = [
        (payload["citations"] + payload["nearest"], None, ""),
        (payload["earlier"], "valid_from", "bunyi sebelumnya, sejak"),
        (payload["later"], "valid_from", "berlaku sejak"),
    ]
    for passages, own_date, which in groups:
        for passage in passages:
            day = passage.get(own_date) if own_date else payload["as_of"]
            name = passage["title"].split(" (")[0]
            if which:  # the same article can be listed in two wordings: say which this is
                name += f" ({which} {format_date(date.fromisoformat(day))})"
            found.setdefault(f"{passage['provision_id']}@{day}", name)
    return [(name, value) for value, name in found.items()]


def build(service: Service) -> gr.Blocks:
    laws = service.instruments()

    def gone(law: dict) -> bool:
        """No article of the law is in force today."""
        found = service.law(law["id"], service.today())
        return found is not None and not found["articles"]

    # Laws in the manifest are held whole. The others (UU 18/2017, UU 24/2011, UU 40/2004) are
    # here only for the articles Cipta Kerja changed: those ending says nothing about the law.
    whole = {i.id for i in service.manifest.instruments}

    def law_choice(law: dict) -> str:
        """'UU 27/2026: Pelindungan Ketenagakerjaan', and for a law held whole with no article
        in force today, that it no longer applies: 'UU 13/2003: Ketenagakerjaan (sudah tidak
        berlaku)'. Short enough to stay readable in the dropdown on a phone."""
        title = law["title"] or OTHER_TITLES.get(law["id"])
        named = f"{law['name']}: {title}" if title else law["name"]
        return f"{named} (sudah tidak berlaku)" if law["id"] in whole and gone(law) else named

    law_choices = [(law_choice(law), law["id"]) for law in laws]
    # Opened first: the newest law (UU, not a regulation) held whole and still in force today,
    # which is the one most people mean; otherwise the first in the list.
    in_force = [
        law for law in laws if law["id"] in whole and law["id"].startswith("uu-") and not gone(law)
    ]
    newest = max(in_force, key=lambda law: law["in_force_on"] or "", default=None)
    first_law = newest["id"] if newest else laws[0]["id"] if laws else None

    def article_choices(instrument_id: str | None) -> list[tuple[str, str]]:
        if not instrument_id:
            return []
        return [(a["label"], a["provision_id"]) for a in service.articles(instrument_id)]

    # --- Tanya ---

    def ask(question: str, day: object, history: list[dict]):
        """One turn of the conversation. `history`: the earlier turns of this browser tab, each
        {'typed': …, 'payload': …}; nothing of it is kept anywhere else."""
        typed = (question or "").strip()
        closed = gr.update(choices=[], value=None, visible=False)
        earlier = conversation_html(history)
        asked = question_html(typed)
        turns = [turn_of(entry["typed"], entry["payload"]) for entry in history]
        yield "Memulai…", earlier, asked, closed, "", gr.skip(), gr.skip()
        for kind, data in service.ask_events(typed, day_of(day), turns):
            if kind == "stage":
                yield f"{data['label']}…", *[gr.skip()] * 6
            elif kind == "answer":
                found = chips(data)
                opened = gr.update(choices=found, value=None, visible=bool(found))
                kept = [*history, {"typed": typed, "payload": data}][-MAX_TURNS:]
                yield "", earlier, asked + answer_html(data), opened, "", "", kept
            else:
                yield "", earlier, asked + notice(data["detail"]), closed, "", gr.skip(), gr.skip()

    def new_conversation():
        closed = gr.update(choices=[], value=None, visible=False)
        return [], "", "", "", closed, "", ""

    def open_article(choice: str | None) -> str:
        if not choice:
            return ""
        provision_id, _, day = choice.rpartition("@")
        return provision_html(service.provision(provision_id, date.fromisoformat(day)))

    # --- Perubahan (article history) ---

    def show_history(provision_id: str | None):
        found = service.history(provision_id) if provision_id else None
        if found is None:
            empty = gr.update(choices=[], value=None)
            shown = "" if not provision_id else history_html(None)
            return shown, empty, empty, "", ""
        versions = found["versions"]
        choices = [(version_label(n, v), n - 1) for n, v in enumerate(versions, start=1)]
        # Compare the latest wording with the first one that reads differently, usually the
        # original: a re-enactment in between often differs only by scanning errors. A deletion
        # or revocation has no wording to compare with ("Pasal 59 dicabut."), so the latest
        # wording is the last one that is not removed.
        worded = [n for n, v in enumerate(versions) if v["status"] != "repealed"]
        last = worded[-1] if worded else len(versions) - 1
        earlier = [
            n
            for n in range(last)
            if versions[n]["text"] != versions[last]["text"] and versions[n]["status"] != "repealed"
        ]
        before = earlier[0] if earlier else 0
        return (
            history_html(found, service.today()),
            gr.update(choices=choices, value=before),
            gr.update(choices=choices, value=last),
            compare(provision_id, before, last),
            versions_html(found),
        )

    def compare(provision_id: str | None, old: int | None, new: int | None) -> str:
        found = service.history(provision_id) if provision_id else None
        if found is None or old is None or new is None:
            return ""
        versions = found["versions"]
        if old == new or versions[old]["text"] == versions[new]["text"]:
            return notice("Kedua versi berbunyi sama.")
        return diff_html(versions[old]["text"], versions[new]["text"])

    # --- Aturan (a law on a date) ---

    def show_law(instrument_id: str | None, day: object, only: str) -> str:
        if not instrument_id:
            return notice("Pilih peraturan lebih dulu.")
        numbers = [n for n in (only or "").replace(";", ",").split(",") if n.strip()]
        return law_html(service.law(instrument_id, day_of(day) or service.today(), numbers))

    # --- Pesangon (calculator) ---

    def reason_choices(day: object):
        reasons = service.reasons(day_of(day) or service.today())
        return gr.update(choices=[(text, code) for code, text in reasons.items()], value=None)

    def severance(end, start, wage, reason, leave, days, micro) -> str:
        end_day = day_of(end)
        if end_day is None:
            return notice("Isi tanggal PHK.")
        if not reason and service.reasons(end_day):
            return notice("Pilih alasan PHK: besaran pesangon bergantung padanya.")
        wage = int(wage) if wage else None
        try:
            result = service.severance(
                day_of(start),
                end_day,
                wage,
                reason or "",
                leave_days=int(leave or 0),
                days_per_week=int(days),
                micro_or_small=bool(micro),
            )
        except CalculatorError as error:
            return notice(f"Tidak dapat dihitung: {error}.")
        return calculation_html(result, wage)

    def compensation(start, end, wage, micro) -> str:
        start_day, end_day = day_of(start), day_of(end)
        if start_day is None or end_day is None:
            return notice("Isi tanggal mulai dan tanggal berakhirnya kontrak.")
        wage = int(wage) if wage else None
        try:
            result = service.pkwt_compensation(start_day, end_day, wage, micro_or_small=bool(micro))
        except CalculatorError as error:
            return notice(f"Tidak dapat dihitung: {error}.")
        return calculation_html(result, wage)

    today = service.today().isoformat()
    with gr.Blocks(title="PasalKini", analytics_enabled=False) as blocks:
        gr.HTML(HEADER)
        gr.HTML(BANNER)

        with gr.Tab("Tanya"):
            history = gr.State([])
            # The conversation reads top to bottom: earlier turns, then the newest answer in
            # full, then the box for the next question.
            earlier = gr.HTML()
            status = gr.Markdown(elem_classes="pk-status")
            answer = gr.HTML()
            cited = gr.Radio(
                label="Buka pasal yang dikutip, menurut bunyinya pada tanggal itu",
                choices=[],
                visible=False,
            )
            article = gr.HTML()
            question = gr.Textbox(
                label="Pertanyaan Anda",
                placeholder="Tulis dengan kata-kata sendiri. Misalnya: Saya karyawan kontrak, "
                "berapa lama kontrak boleh diperpanjang?",
                lines=3,
            )
            # The date is what the answer depends on, so it reads as the rest of the question.
            with gr.Row(elem_classes="pk-when"):
                asked_day = gr.DateTime(
                    label="Kapan kejadiannya? (kosongkan jika tentang hari ini)",
                    include_time=False,
                    type="string",
                    scale=3,
                )
                ask_button = gr.Button(
                    "Tanya", variant="primary", scale=1, min_width=120, elem_classes="pk-ask"
                )
            gap = service.pipeline.gap
            limit = (
                f" PasalKini baru dapat menjawab untuk tanggal sebelum {format_date(gap.starts)}, "
                f"saat {gap.law} mulai berlaku."
                if gap
                else ""
            )
            gr.HTML(
                '<p class="pk-hint">Aturan bisa berbeda menurut tanggal, jadi isi tanggal '
                f"kejadiannya, misalnya tanggal Anda di-PHK.{limit} Jika Anda menulis tanggal di "
                "dalam pertanyaan (misalnya “Maret 2019”), tanggal itu yang dipakai. Anda bisa "
                "bertanya lanjutan, misalnya “kalau tahun 2022?”; percakapan hanya disimpan di "
                "tab ini.</p>"
            )
            with gr.Row(elem_classes="pk-actions"):
                restart = gr.Button("Percakapan baru", size="sm", min_width=140)
            with gr.Column(elem_classes="pk-examples"):
                gr.HTML('<p class="pk-examples-title">Contoh pertanyaan (klik untuk memakai):</p>')
                for text, day in EXAMPLES:
                    shown = f"{text} ({format_date(date.fromisoformat(day))})" if day else text
                    example = gr.Button(shown, size="sm", elem_classes="pk-example")
                    example.click(lambda t=text, d=day: (t, d), None, [question, asked_day])
            outputs = [status, earlier, answer, cited, article, question, history]
            ask_button.click(ask, [question, asked_day, history], outputs)
            question.submit(ask, [question, asked_day, history], outputs)
            cited.change(open_article, cited, article)
            restart.click(
                new_conversation, None, [history, earlier, status, answer, cited, article, question]
            )

        # Short tab names: all four fit on a phone screen; each tab says what it is for.
        with gr.Tab("Perubahan"):
            gr.HTML(
                '<p class="pk-intro">Lihat bagaimana satu pasal berubah dari waktu ke waktu: '
                "kapan mulai berlaku, kapan diubah atau dicabut, dan kata apa saja yang berubah. "
                "Pilih peraturannya, lalu nomor pasalnya.</p>"
            )
            with gr.Row():
                history_law = gr.Dropdown(law_choices, value=first_law, label="Peraturan")
                history_article = gr.Dropdown(
                    article_choices(first_law),
                    value=None,
                    label="Nomor pasal",
                    info="Ketik nomornya untuk mencari, misalnya 59.",
                    filterable=True,
                )
            timeline = gr.HTML()
            gr.HTML('<h4 class="pk-subhead">Bandingkan bunyi lama dan bunyi baru</h4>')
            with gr.Row():
                old_version = gr.Dropdown([], label="Bunyi lama", type="value")
                new_version = gr.Dropdown([], label="Bunyi baru", type="value")
            changes = gr.HTML()
            all_versions = gr.HTML()
            history_law.change(
                lambda law: gr.update(choices=article_choices(law), value=None),
                history_law,
                history_article,
            )
            history_article.change(
                show_history,
                history_article,
                [timeline, old_version, new_version, changes, all_versions],
            )
            versions_picked = [history_article, old_version, new_version]
            old_version.input(compare, versions_picked, changes)
            new_version.input(compare, versions_picked, changes)

        with gr.Tab("Aturan"):
            gr.HTML(
                '<p class="pk-intro">Baca isi sebuah peraturan seperti yang berlaku pada tanggal '
                "tertentu, pasal demi pasal. Isi nomor pasal jika hanya ingin melihat pasal "
                "itu.</p>"
            )
            with gr.Row():
                law = gr.Dropdown(law_choices, value=first_law, label="Peraturan", scale=2)
                law_day = gr.DateTime(
                    value=today,
                    label="Menurut bunyinya pada tanggal",
                    include_time=False,
                    type="string",
                    scale=1,
                )
                only = gr.Textbox(
                    label="Nomor pasal (boleh dikosongkan)",
                    placeholder="Misalnya: 59, 61A",
                    scale=1,
                )
            with gr.Row(elem_classes="pk-actions"):
                law_button = gr.Button("Tampilkan", variant="primary", min_width=140)
            law_text = gr.HTML()
            law_button.click(show_law, [law, law_day, only], law_text)

        with gr.Tab("Pesangon"):
            gr.HTML(
                '<p class="pk-intro">Hitung uang pesangon saat di-PHK, atau uang kompensasi saat '
                "kontrak kerja berakhir. Dihitung oleh program dari aturan yang berlaku pada "
                "tanggalnya, bukan oleh AI. Jika upah atau tanggal mulai bekerja tidak Anda "
                "ketahui, kosongkan saja: hasilnya lalu berupa berapa kali upah sebulan.</p>"
            )
            wage_help = (
                "Gaji pokok ditambah tunjangan yang dibayar tetap setiap bulan (bukan lembur atau "
                "bonus)."
            )
            micro_help = (
                "Untuk usaha mikro dan usaha kecil, besarnya ditentukan lewat kesepakatan, jadi "
                "tidak dihitung di sini. Jika ragu, biarkan tidak dicentang."
            )
            with gr.Tab("Saat di-PHK"):
                with gr.Row():
                    end = gr.DateTime(
                        value=today, label="Tanggal PHK", include_time=False, type="string"
                    )
                    start = gr.DateTime(
                        label="Tanggal mulai bekerja", include_time=False, type="string"
                    )
                    wage = gr.Number(
                        label="Upah sebulan (Rp)", info=wage_help, precision=0, minimum=0
                    )
                initial = service.reasons(service.today())
                reason = gr.Dropdown(
                    [(text, code) for code, text in initial.items()],
                    value=None,
                    label="Alasan PHK",
                    info="Pilih yang paling sesuai dengan keadaan Anda. Pilihannya mengikuti "
                    "aturan yang berlaku pada tanggal PHK.",
                )
                with gr.Row():
                    leave = gr.Number(
                        value=0,
                        label="Sisa cuti tahunan yang belum diambil (hari)",
                        precision=0,
                        minimum=0,
                    )
                    days = gr.Radio([5, 6], value=5, label="Hari kerja dalam seminggu")
                    micro = gr.Checkbox(
                        label="Tempat kerja saya usaha mikro atau usaha kecil", info=micro_help
                    )
                with gr.Row(elem_classes="pk-actions"):
                    severance_button = gr.Button("Hitung", variant="primary", min_width=140)
                severance_result = gr.HTML()
                end.change(reason_choices, end, reason)
                severance_button.click(
                    severance, [end, start, wage, reason, leave, days, micro], severance_result
                )
            with gr.Tab("Saat kontrak kerja berakhir"):
                gr.HTML(
                    '<p class="pk-intro">Untuk karyawan kontrak (PKWT): uang kompensasi yang wajib '
                    "diberikan saat kontrak berakhir.</p>"
                )
                with gr.Row():
                    contract_start = gr.DateTime(
                        label="Tanggal mulai kontrak", include_time=False, type="string"
                    )
                    contract_end = gr.DateTime(
                        value=today,
                        label="Tanggal kontrak berakhir",
                        include_time=False,
                        type="string",
                    )
                    contract_wage = gr.Number(
                        label="Upah sebulan (Rp)", info=wage_help, precision=0, minimum=0
                    )
                    contract_micro = gr.Checkbox(
                        label="Tempat kerja saya usaha mikro atau usaha kecil", info=micro_help
                    )
                with gr.Row(elem_classes="pk-actions"):
                    compensation_button = gr.Button("Hitung", variant="primary", min_width=140)
                compensation_result = gr.HTML()
                compensation_button.click(
                    compensation,
                    [contract_start, contract_end, contract_wage, contract_micro],
                    compensation_result,
                )

        documents = sum(i.status == "active" for i in service.manifest.instruments)
        missing = (
            f"{gap.law}, yang berlaku sejak {format_date(gap.starts)}, belum termasuk: PasalKini "
            f"hanya menjawab untuk tanggal sebelum {format_date(gap.starts)}. "
            if gap
            else ""
        )
        gr.Markdown(
            elem_classes="pk-foot",
            value=f"Sumber: {documents} peraturan dan putusan Mahkamah Konstitusi dari situs resmi "
            f"pemerintah; perubahan terakhir yang tercatat berlaku sejak "
            f"{format_date(service.law_as_of(service.today()) or service.today())}. {missing}"
            "Teks diambil dari PDF resmi hasil pindaian dan bisa memuat salah baca: untuk "
            "keperluan resmi, pakai naskah resminya. API: [/docs](/docs).",
        )
    return blocks


def mount(app: FastAPI, service: Service) -> FastAPI:
    return gr.mount_gradio_app(
        app, build(service), path=PATH, theme=THEME, css=CSS, footer_links=["settings"]
    )
