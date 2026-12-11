"""Sample identifiers, chain of custody and QR labels.

The custody flow is stockpile -> sample -> lab -> result -> field batch. Every
step is one row in a table that can be exported as CSV.
"""

from __future__ import annotations

import datetime as _dt
import io
import re
from dataclasses import dataclass, field
from typing import Iterable, List, Optional

import pandas as pd

STAGES = ["stockpile", "sample", "lab", "result", "field batch"]
CUSTODY_COLUMNS = ["sample_id", "stage", "timestamp", "location", "handled_by", "received_by", "mass_kg", "reference", "notes"]


def _code(text: str, length: int) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", str(text)).upper()
    if not cleaned:
        raise ValueError("Site and stockpile codes need at least one letter or digit")
    return cleaned[:length]


def make_sample_id(site: str, stockpile: str, date: Optional[_dt.date] = None, sequence: int = 1) -> str:
    """Sample ID of the form SITE-STOCKPILE-YYYYMMDD-NNN."""
    if sequence < 1 or sequence > 999:
        raise ValueError("sequence must be between 1 and 999")
    date = date or _dt.date.today()
    return "%s-%s-%s-%03d" % (_code(site, 6), _code(stockpile, 6), date.strftime("%Y%m%d"), sequence)


def make_sample_ids(site: str, stockpile: str, count: int, date: Optional[_dt.date] = None, start: int = 1) -> List[str]:
    return [make_sample_id(site, stockpile, date, start + i) for i in range(count)]


def parse_sample_id(sample_id: str) -> dict:
    m = re.fullmatch(r"([A-Z0-9]{1,6})-([A-Z0-9]{1,6})-(\d{8})-(\d{3})", sample_id)
    if not m:
        raise ValueError("Not a RockCheck sample ID: %s" % sample_id)
    return {
        "site": m.group(1),
        "stockpile": m.group(2),
        "date": _dt.datetime.strptime(m.group(3), "%Y%m%d").date(),
        "sequence": int(m.group(4)),
    }


@dataclass
class ChainOfCustody:
    """A custody log. Stages must be entered in order for each sample."""

    events: List[dict] = field(default_factory=list)

    def last_stage(self, sample_id: str) -> Optional[str]:
        stages = [e["stage"] for e in self.events if e["sample_id"] == sample_id]
        return stages[-1] if stages else None

    def add_event(
        self,
        sample_id: str,
        stage: str,
        location: str = "",
        handled_by: str = "",
        received_by: str = "",
        mass_kg: Optional[float] = None,
        reference: str = "",
        notes: str = "",
        timestamp: Optional[_dt.datetime] = None,
    ) -> dict:
        parse_sample_id(sample_id)
        if stage not in STAGES:
            raise ValueError("Unknown stage '%s'. Use one of: %s" % (stage, ", ".join(STAGES)))
        last = self.last_stage(sample_id)
        expected = STAGES[0] if last is None else STAGES[min(STAGES.index(last) + 1, len(STAGES) - 1)]
        if last is None and stage != STAGES[0]:
            raise ValueError("The first event for %s must be '%s'" % (sample_id, STAGES[0]))
        if last is not None and STAGES.index(stage) not in (STAGES.index(last), STAGES.index(last) + 1):
            raise ValueError("Stage '%s' cannot follow '%s' for %s (expected '%s')" % (stage, last, sample_id, expected))
        event = {
            "sample_id": sample_id,
            "stage": stage,
            "timestamp": (timestamp or _dt.datetime.now()).replace(microsecond=0).isoformat(),
            "location": location,
            "handled_by": handled_by,
            "received_by": received_by,
            "mass_kg": mass_kg,
            "reference": reference,
            "notes": notes,
        }
        self.events.append(event)
        return event

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.events, columns=CUSTODY_COLUMNS)

    def to_csv(self, path: Optional[str] = None) -> str:
        text = self.to_frame().to_csv(index=False)
        if path:
            with open(path, "w", newline="") as f:
                f.write(text)
        return text

    def status_table(self) -> pd.DataFrame:
        """One row per sample: current stage and whether the chain is complete."""
        df = self.to_frame()
        rows = []
        for sid, grp in df.groupby("sample_id", sort=False):
            rows.append(
                {
                    "sample_id": sid,
                    "current_stage": grp["stage"].iloc[-1],
                    "steps_logged": len(grp),
                    "complete": grp["stage"].iloc[-1] == STAGES[-1],
                    "last_update": grp["timestamp"].iloc[-1],
                }
            )
        return pd.DataFrame(rows, columns=["sample_id", "current_stage", "steps_logged", "complete", "last_update"])

    @classmethod
    def from_frame(cls, df: pd.DataFrame) -> "ChainOfCustody":
        coc = cls()
        coc.events = df[CUSTODY_COLUMNS].to_dict("records")
        return coc


def qr_image(text: str, box_size: int = 8):
    """A QR code for the text as a PIL image."""
    import qrcode

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=box_size, border=2)
    qr.add_data(text)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def label_sheet(sample_ids: Iterable[str], columns: int = 3, rows: int = 7, subtitle: str = "", dpi: int = 150):
    """Printable A4 label sheets (list of PIL images), one QR code and its ID per label."""
    from PIL import Image, ImageDraw, ImageFont

    ids = list(sample_ids)
    if not ids:
        raise ValueError("No sample IDs given")
    page_w, page_h = int(8.27 * dpi), int(11.69 * dpi)
    margin = int(0.4 * dpi)
    cell_w = (page_w - 2 * margin) // columns
    cell_h = (page_h - 2 * margin) // rows
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", int(dpi * 0.085))
        small = ImageFont.truetype("DejaVuSans.ttf", int(dpi * 0.06))
    except OSError:
        font = small = ImageFont.load_default()
    pages = []
    per_page = columns * rows
    for start in range(0, len(ids), per_page):
        page = Image.new("RGB", (page_w, page_h), "white")
        draw = ImageDraw.Draw(page)
        for i, sid in enumerate(ids[start : start + per_page]):
            cx = margin + (i % columns) * cell_w
            cy = margin + (i // columns) * cell_h
            draw.rectangle([cx + 4, cy + 4, cx + cell_w - 4, cy + cell_h - 4], outline=(150, 150, 150), width=1)
            side = min(cell_w, cell_h) - int(0.45 * dpi)
            qr = qr_image(sid).resize((side, side))
            page.paste(qr, (cx + (cell_w - side) // 2, cy + int(0.08 * dpi)))
            draw.text((cx + cell_w // 2, cy + side + int(0.14 * dpi)), sid, fill="black", font=font, anchor="ma")
            if subtitle:
                draw.text((cx + cell_w // 2, cy + side + int(0.27 * dpi)), subtitle, fill=(90, 90, 90), font=small, anchor="ma")
        pages.append(page)
    return pages


def label_sheet_pdf(sample_ids: Iterable[str], path: Optional[str] = None, **kwargs) -> bytes:
    """The label sheets as one PDF. Returns the bytes and optionally writes a file."""
    pages = label_sheet(sample_ids, **kwargs)
    buf = io.BytesIO()
    pages[0].save(buf, format="PDF", save_all=True, append_images=pages[1:], resolution=kwargs.get("dpi", 150))
    data = buf.getvalue()
    if path:
        with open(path, "wb") as f:
            f.write(data)
    return data


def label_sheet_png(sample_ids: Iterable[str], path: Optional[str] = None, **kwargs) -> bytes:
    """The first label sheet as a PNG."""
    page = label_sheet(sample_ids, **kwargs)[0]
    buf = io.BytesIO()
    page.save(buf, format="PNG")
    data = buf.getvalue()
    if path:
        with open(path, "wb") as f:
            f.write(data)
    return data
